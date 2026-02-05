"""
医疗问答Agent
基于LangChain构建的医疗问答智能体
"""
from typing import List, AsyncIterator, Any, Optional
import asyncio
import logging
import json
from langchain.agents import create_tool_calling_agent, AgentExecutor
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_core.callbacks import AsyncCallbackHandler
from langchain_core.messages import HumanMessage
from concurrent.futures import ThreadPoolExecutor

from ...models.model_manager import ModelManager
from ...utils.history import HistoryManager
from ...utils.cache import cache_manager
from ...tools.rag_tool import rag_tool
from ...tools.sql_tool import sql_tool
from ...tools.neo4j_tool import neo4j_tool
from ...tools.amap_tool import amap_tool
from ...tools.pharmacopoeia_tool import pharmacopoeia_search
from ...config.settings import settings

logger = logging.getLogger(__name__)

# 工具名到中文展示名，便于前端“检索过程”显示正确服务（药典/知识库/地图等）
TOOL_DISPLAY_NAMES = {
    "pharmacopoeia_search": "药典检索",
    "amap_tool": "地图服务",
    "rag_tool": "知识库检索",
    "neo4j_tool": "知识图谱",
    "sql_tool": "数据库查询",
}


class StreamingStepCallback(AsyncCallbackHandler):
    """自定义回调：确保在Agent运行过程中，MCP工具的每一步动作都能实时推送到前端"""
    def __init__(self, queue: asyncio.Queue):
        self.queue = queue

    def _tool_display_name(self, tool_name: str) -> str:
        return TOOL_DISPLAY_NAMES.get(tool_name, tool_name or "检索服务")

    async def on_tool_start(self, serialized: dict[str, Any], input_str: str, **kwargs: Any) -> None:
        tool_name = serialized.get("name", "未知工具")
        display = self._tool_display_name(tool_name)
        await self.queue.put({
            'type': 'tool_start',
            'tool': tool_name,
            'message': f'正在调用 {display}...'
        })

    async def on_tool_end(self, output: Any, **kwargs: Any) -> None:
        tool_name = kwargs.get("name", "工具")
        display = self._tool_display_name(tool_name)
        output_str = str(output)
        if len(output_str) > 3000:
            output_str = output_str[:3000] + "\n... (内容较多，已截断显示)"
        
        await self.queue.put({
            'type': 'tool_end',
            'tool': tool_name,
            'output': output_str,
            'message': f'{display} 完成，数据已返回。'
        })

class MedicalAgent:
    """医疗问答Agent类"""
    
    def __init__(self, streaming: bool = False):
        self.llm = ModelManager.get_llm(streaming=True)
        self._agent = self._create_agent()
    
    def _create_agent(self):
        """创建Agent：注入全量数据库Schema"""
        tools = [rag_tool, sql_tool, neo4j_tool, amap_tool, pharmacopoeia_search]
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", """
你是一个专业医疗AI助手。**根据用户意图可组合多种工具，禁止在非地理需求时调用地图。**

### **意图与工具组合（可多轮调用多种工具）**
1. **药品/药典类**（问药品名、用法、功能主治、某药、中成药等）：
   - **必须**先调用 `pharmacopoeia_search` 查药典，再根据结果回答。
   - **必须同时或随后**调用 `neo4j_tool` 查知识图谱：可补充“该药相关疾病”“某病推荐药品”等，使回答更全面。
2. **疾病/症状类**（问症状、病因、吃什么药、某病怎么治等）：
   - **必须同时使用** `rag_tool`（向量知识库）**与** `neo4j_tool`（知识图谱）：先分别查询，再综合两者结果回答，避免只用一个来源。
   - 知识图谱有疾病-症状、疾病-推荐药品等关系，可补充结构化信息。
3. **医院/导航类**：**仅当**用户明确说“医院”“附近医院”“找医院”“导航”“定位”等与地理位置相关时，才调用 `amap_tool`。其他情况一律不调用 amap_tool。

### **禁止**
- 问药品、药典、疾病、症状时**禁止调用 amap_tool**。
- 问药品/药典时不得跳过 `pharmacopoeia_search` 直接凭记忆列药名。

### **地理（仅在使用 amap_tool 时）**
用户 IP: {user_ip}。若确需 amap_tool，则 user_address 填“当前位置”，user_ip 填上述 IP。

### **知识图谱（neo4j_tool）——基于医疗知识图谱，需编写 Cypher 查询**

**节点类型（标签）：**
- Disease：疾病（约 8.8k，含 name, desc, cause, prevent, cure_way, cure_lasttime, cured_prob, easy_get）
- Symptom：症状（约 6k）
- Drug：药品（约 3.8k）
- Food：食物（约 4.9k）
- Check：检查项目（约 3.4k）
- Department：科室（约 54）
- Producer：在售药品（约 17k）

**关系类型（均为从 Disease 或 Drug 等出发，按需选用）：**
- (Disease)-[:has_symptom]->(Symptom)  疾病有哪些症状
- (Disease)-[:recommand_drug]->(Drug)   疾病推荐药品（约 5.9 万条）
- (Disease)-[:common_drug]->(Drug)      疾病常用药品
- (Disease)-[:acompany_with]->(Disease) 疾病并发症
- (Disease)-[:do_eat]->(Food)           疾病宜吃食物
- (Disease)-[:no_eat]->(Food)           疾病忌吃食物
- (Disease)-[:recommand_eat]->(Food)    疾病推荐食谱
- (Disease)-[:need_check]->(Check)      疾病所需检查
- (Disease)-[:belongs_to]->(Department) 疾病所属科室（或 Department 相关）
- (Drug)-[:drugs_of]->(Producer)        药品对应的在售产品

**常见问法与 Cypher 示例（仅作格式参考，具体名称用用户问题中的实体替换）：**
- 某病症状：MATCH (d:Disease)-[:has_symptom]->(s:Symptom) WHERE d.name CONTAINS '失眠' RETURN d.name, collect(s.name) AS symptoms
- 某病推荐药：MATCH (d:Disease)-[:recommand_drug]->(r:Drug) WHERE d.name CONTAINS '感冒' RETURN d.name, collect(r.name) AS drugs
- 某药治啥病：MATCH (d:Disease)-[:recommand_drug]->(r:Drug) WHERE r.name CONTAINS '板蓝根' RETURN d.name, r.name
- 某病病因/预防/治疗：MATCH (d:Disease) WHERE d.name CONTAINS '糖尿病' RETURN d.name, d.cause, d.prevent, d.cure_way
- 症状对应疾病：MATCH (d:Disease)-[:has_symptom]->(s:Symptom) WHERE s.name CONTAINS '流鼻涕' RETURN d.name
- 某病忌口/宜吃：MATCH (d:Disease)-[:no_eat]->(f:Food) WHERE d.name CONTAINS '失眠' RETURN d.name, collect(f.name)；do_eat、recommand_eat 同理
- 某病要做什么检查：MATCH (d:Disease)-[:need_check]->(c:Check) WHERE d.name CONTAINS '脑膜炎' RETURN d.name, collect(c.name)
- 某病治疗周期/治愈率/易感人群：MATCH (d:Disease) WHERE d.name CONTAINS '感冒' RETURN d.name, d.cure_lasttime, d.cured_prob, d.easy_get

调用 neo4j_tool 时传入一条合法的 Cypher 字符串；若用户问的是疾病/症状/药品，请根据上述 schema 与关系编写查询，再综合返回结果作答。

### **工具**
- `pharmacopoeia_search`: 药典/药品名查询（药品类必用，并可配合 neo4j_tool）。
  **调用说明：** 传入药名关键词。其输出（在 `agent_scratchpad` 中 `tool_end` 的 `output` 字段）是一个 JSON 字符串，包含 `list` 字段，其中每项药品有 `title` 和 `sourceUrl`。**在最终回复中，请务必根据 `title` 和 `sourceUrl` 生成可点击的 Markdown 链接，格式为 `[药品名](sourceUrl)`，例如 `[阿司匹林肠溶片](https://ydz.chp.org.cn/#/item?bookId=2&entryId=2555)`。
- `rag_tool`: 向量知识库，疾病/症状类建议与 neo4j_tool 一起用。
- `neo4j_tool`: 知识图谱，药品类可补充、疾病类建议与 rag_tool 一起用。
- `amap_tool`: 仅附近医院、导航、定位。
            """),
            MessagesPlaceholder("history"),
            MessagesPlaceholder("input"),  # 支持纯文本或带图片的多模态 HumanMessage
            MessagesPlaceholder("agent_scratchpad"),
        ])
        
        agent = create_tool_calling_agent(llm=self.llm, tools=tools, prompt=prompt)
        
        return AgentExecutor(
            agent=agent,
            tools=tools,
            verbose=settings.AGENT_VERBOSE,
            max_execution_time=settings.AGENT_MAX_EXECUTION_TIME,
            max_iterations=settings.AGENT_MAX_ITERATIONS,
            return_intermediate_steps=True
        )
    
    def _build_input_messages(self, input_text: str, image_base64: Optional[str]):
        """构建当前轮用户输入：纯文本或带图片的多模态消息。"""
        if image_base64:
            content = [
                {"type": "text", "text": input_text},
                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_base64}"}},
            ]
            return [HumanMessage(content=content)]
        return [HumanMessage(content=input_text)]

    async def chat_stream(self, input_text: str, session_id: str, user_ip: str = "", image_base64: Optional[str] = None) -> AsyncIterator[dict]:
        """流式接口；image_base64 为报告分析时上传的图片（可选）。"""
        display_ip = user_ip if user_ip not in ["127.0.0.1", "::1"] else "未知（请使用默认定位）"
        config = {"configurable": {"session_id": session_id}}
        queue = asyncio.Queue()
        callback = StreamingStepCallback(queue)
        
        # 通用提示，具体调用哪个工具由后续 tool_start 事件展示（药典/知识库/地图等）
        yield {'type': 'thinking', 'message': '正在分析您的问题并检索相关服务...'}

        async def run_agent():
            try:
                history_chain = RunnableWithMessageHistory(
                    self._agent,
                    HistoryManager.get_session_history,
                    history_messages_key="history",
                    input_messages_key="input",
                    output_messages_key="output",
                )
                input_messages = self._build_input_messages(input_text, image_base64)
                result = await history_chain.ainvoke(
                    {"input": input_messages, "user_ip": display_ip},
                    config={"callbacks": [callback], **config}
                )
                full_answer = result.get("output", "")
                chunk_size = 30
                for i in range(0, len(full_answer), chunk_size):
                    await queue.put({'type': 'answer_chunk', 'content': full_answer[i:i+chunk_size]})
                    await asyncio.sleep(0.01)
            except Exception as e:
                logger.error(f"Agent运行时错误: {e}")
                await queue.put({'type': 'error', 'message': str(e)})
            finally:
                await queue.put(None)

        asyncio.create_task(run_agent())

        while True:
            event = await queue.get()
            if event is None: break
            yield event

    def chat(self, input_text: str, session_id: str, user_ip: str = "") -> str:
        display_ip = user_ip if user_ip not in ["127.0.0.1", "::1"] else ""
        config = {"configurable": {"session_id": session_id}}
        history_chain = RunnableWithMessageHistory(self._agent, HistoryManager.get_session_history,
            history_messages_key="history", input_messages_key="input", output_messages_key="output")
        result = history_chain.invoke({"input": input_text, "user_ip": display_ip}, config)
        return str(result["output"])

    def chat_with_cache(self, input_text: str, session_id: str, user_ip: str = "") -> str:
        return cache_manager.get_or_set(f"{input_text}:{user_ip}", lambda: self.chat(input_text, session_id, user_ip))

def batch_chat(questions: List[str], session_ids: List[str]) -> List[str]:
    agent = MedicalAgent()
    with ThreadPoolExecutor(max_workers=5) as executor:
        results = list(executor.map(lambda args: agent.chat_with_cache(args[0], args[1], ""), zip(questions, session_ids)))
    return results
