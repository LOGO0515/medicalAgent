"""
聊天路由
处理用户问答请求
"""
import logging
import traceback
import json
from typing import Optional
from fastapi import APIRouter, HTTPException, Request, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from langchain_core.messages import HumanMessage
from ...core.agent.medical_agent import MedicalAgent, batch_chat
from ...models.model_manager import ModelManager
from ...services.database.chat_history_service import ChatHistoryService
from ...services.external.pharmacopoeia_service import pharmacopoeia_service
from ...services.external.gemini_report_service import extract_report_text_from_image_async
from ...config.settings import settings
from ...utils.request_context import set_current_user_location

router = APIRouter()
logger = logging.getLogger(__name__)

# 对话标题最大长度（与 DB title 字段一致）
TITLE_MAX_LEN = 30


async def generate_chat_title(question: str) -> str:
    """用大模型根据用户首条问题生成简短对话标题，失败则返回截断的问题。"""
    prompt = (
        "请用不超过15个字概括以下用户问题作为对话标题，只输出标题文字，不要引号、不要解释、不要换行。\n"
        f"用户问题：{question}"
    )
    try:
        llm = ModelManager.get_llm(streaming=False)
        msg = await llm.ainvoke([HumanMessage(content=prompt)])
        title = (msg.content or "").strip().strip('"\'').strip()
        if title:
            return title[:TITLE_MAX_LEN]
    except Exception as e:
        logger.warning(f"大模型生成对话标题失败，使用问题截断: {e}")
    return question[: TITLE_MAX_LEN - 3].strip() + ("..." if len(question) > TITLE_MAX_LEN - 3 else "")


class ChatRequest(BaseModel):
    """聊天请求模型"""
    question: str = Field(..., description="用户问题")
    userId: str = Field(..., description="用户ID")
    chatSessionId: Optional[str] = Field(None, description="对话会话ID，用于持久化到MySQL")
    userLng: Optional[float] = Field(None, description="前端定位经度，供附近医院等使用（本地测试 IP 为 127.0.0.1 时必传）")
    userLat: Optional[float] = Field(None, description="前端定位纬度")
    imageBase64: Optional[str] = Field(None, description="报告分析时上传的图片 base64（可选）")


def safe_json_dumps(obj):
    """
    最强力的JSON序列化防御：
    1. 尝试默认序列化
    2. 失败后使用递归的基础类型转换
    """
    def make_serializable(o):
        if isinstance(o, (str, int, float, bool, type(None))):
            return o
        if isinstance(o, dict):
            return {str(k): make_serializable(v) for k, v in o.items()}
        if isinstance(o, (list, tuple, set)):
            return [make_serializable(v) for v in o]
        # 对于所有其他对象（如AIMessage, Chunk等），强制转为字符串
        if hasattr(o, "content"):
            return str(o.content)
        return str(o)

    try:
        # 先处理一层，确保是纯净的基础类型
        pure_obj = make_serializable(obj)
        return json.dumps(pure_obj, ensure_ascii=False)
    except Exception as e:
        logger.error(f"JSON序列化最终失败: {e}")
        return json.dumps({"type": "error", "message": "数据序列化失败"}, ensure_ascii=False)


def get_client_ip(request: Request):
    """获取客户端真实IP"""
    x_forwarded_for = request.headers.get("X-Forwarded-For")
    if x_forwarded_for:
        return x_forwarded_for.split(",")[0].strip()
    return request.client.host


@router.post("/chat")
async def chat(chat_request: ChatRequest, request: Request):
    """
    聊天接口
    """
    try:
        set_current_user_location(chat_request.userLng, chat_request.userLat)
        user_ip = get_client_ip(request)
        logger.info(f"收到聊天请求: question={chat_request.question}, userId={chat_request.userId}, ip={user_ip}")
        agent = MedicalAgent()
        answer = agent.chat_with_cache(chat_request.question, chat_request.userId, user_ip=user_ip)
        
        logger.info(f"聊天请求处理成功: userId={chat_request.userId}")
        return {
            "code": 200,
            "message": "成功",
            "data": str(answer)
        }
    except Exception as e:
        error_traceback = traceback.format_exc()
        logger.error(f"❌ /api/chat 发生异常: {e}\n{error_traceback}")
        raise HTTPException(
            status_code=500,
            detail=f"处理失败: {str(e)}"
        )


@router.post("/chat/stream")
async def chat_stream(chat_request: ChatRequest, request: Request):
    """
    流式聊天接口（SSE）
    实时返回检索过程和最终答案；若传 chatSessionId 则流结束后将消息写入 MySQL。
    """
    question = chat_request.question
    user_id = chat_request.userId
    chat_session_id = chat_request.chatSessionId
    user_lng, user_lat = chat_request.userLng, chat_request.userLat
    image_base64 = getattr(chat_request, "imageBase64", None) or None

    async def generate_stream():
        full_answer = ""
        thinking_steps = []
        effective_question = question
        effective_image_base64 = image_base64
        try:
            # 若有报告图片：先用阿里云百炼视觉模型识图提取文字，再以纯文本交给主模型（DeepSeek 等不支持识图）
            if image_base64:
                if not settings.ALIYUN_API_KEY:
                    yield f"data: {safe_json_dumps({'type': 'error', 'message': '未配置 ALIYUN_API_KEY（或 DASHSCOPE_API_KEY），无法识别报告图片。请在 .env 中设置后重试。'})}\n\n"
                    return
                yield f"data: {safe_json_dumps({'type': 'thinking', 'message': '正在识别报告图片中的内容...'})}\n\n"
                try:
                    extracted = await extract_report_text_from_image_async(
                        image_base64, api_key=settings.ALIYUN_API_KEY
                    )
                    if extracted.strip().startswith("[识图失败"):
                        # 识图失败时只给主模型一句简短说明，便于统一回复“请直接输入指标”
                        effective_question = (
                            "用户上传了报告图片，但识图服务暂时不可用（网络或配额问题）。"
                            "请用一句话提示用户：可以直接把报告中的关键指标（项目名称、数值、参考范围、异常标记）发给你，你会为其解读。"
                        )
                    else:
                        effective_question = f"请根据以下检验报告内容进行分析解读：\n\n{extracted}"
                    effective_image_base64 = None
                except Exception as e:
                    logger.exception(f"报告识图失败: {e}")
                    effective_question = (
                        "用户上传了报告图片，但识图服务暂时不可用。"
                        "请用一句话提示用户：可以直接把报告中的关键指标（项目名称、数值、参考范围）发给你，你会为其解读。"
                    )
                    effective_image_base64 = None

            # 设置当前请求的用户经纬度，供 amap_tool 优先于 IP 使用（本地测试 IP 为 127.0.0.1）
            set_current_user_location(user_lng, user_lat)
            user_ip = get_client_ip(request)
            logger.info(f"收到流式聊天请求: question={effective_question[:80]}..., userId={user_id}, chatSessionId={chat_session_id}, ip={user_ip}, hasImage={bool(effective_image_base64)}")
            agent = MedicalAgent(streaming=True)

            yield f"data: {safe_json_dumps({'type': 'status', 'message': '开始处理问题...'})}\n\n"

            async for event in agent.chat_stream(effective_question, user_id, user_ip=user_ip, image_base64=effective_image_base64):
                if isinstance(event, dict):
                    if event.get("type") == "answer_chunk":
                        full_answer += event.get("content", "") or ""
                    elif event.get("type") == "tool_start":
                        thinking_steps.append({
                            "type": "tool_start",
                            "tool": event.get("tool"),
                            "message": event.get("message"),
                        })
                    elif event.get("type") == "tool_end":
                        thinking_steps.append({
                            "type": "tool_end",
                            "tool": event.get("tool"),
                            "message": event.get("message"),
                            "output": event.get("output"),
                        })
                        # 药典搜索：向前端推送列表，供 Human-in-the-loop 展示
                        if event.get("tool") == "pharmacopoeia_search":
                            try:
                                raw = event.get("output") or ""
                                if isinstance(raw, str) and ("list" in raw or "displayText" in raw):
                                    parsed = json.loads(raw)
                                    lst = parsed.get("list")
                                    if isinstance(lst, list) and lst:
                                        yield f"data: {safe_json_dumps({'type': 'pharmacopoeia_list', 'data': lst})}\n\n"
                            except (json.JSONDecodeError, TypeError):
                                pass
                payload = safe_json_dumps(event)
                yield f"data: {payload}\n\n"

            # 若提供了会话ID，将用户消息与助手回复写入 MySQL，并生成对话标题
            new_title = None
            if chat_session_id and chat_session_id.isdigit():
                try:
                    ChatHistoryService.save_message(chat_session_id, user_id, "user", effective_question)
                    ChatHistoryService.save_message(
                        chat_session_id, user_id, "assistant", full_answer or "(无文本回复)", thinking_steps
                    )
                    session = ChatHistoryService.get_session(chat_session_id, user_id)
                    if session and (session.get("title") == "新对话" or not session.get("title")):
                        new_title = await generate_chat_title(effective_question)
                        ChatHistoryService.update_session_title(chat_session_id, user_id, new_title)
                except Exception as save_err:
                    logger.warning(f"写入对话历史失败: {save_err}")

            if new_title:
                yield f"data: {safe_json_dumps({'type': 'session_title', 'title': new_title})}\n\n"
            yield f"data: {safe_json_dumps({'type': 'done'})}\n\n"

        except Exception as e:
            error_traceback = traceback.format_exc()
            logger.error(f"❌ /api/chat/stream 发生异常: {e}\n{error_traceback}")
            error_event = {"type": "error", "message": str(e)}
            yield f"data: {safe_json_dumps(error_event)}\n\n"

    return StreamingResponse(
        generate_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


@router.post("/chat/batch")
async def batch_chat_endpoint(questions: list[str], session_ids: list[str]):
    """
    批量聊天接口
    """
    try:
        if len(questions) != len(session_ids):
            raise HTTPException(
                status_code=400,
                detail="问题列表和会话ID列表长度不匹配"
            )
        
        answers = batch_chat(questions, session_ids)
        
        return {
            "code": 200,
            "message": "成功",
            "data": answers
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"处理失败: {str(e)}"
        )


# ---------- 对话历史（MySQL） ----------

@router.get("/chat/sessions")
async def list_chat_sessions(userId: str):
    """获取当前用户的对话会话列表（按更新时间倒序）"""
    try:
        sessions = ChatHistoryService.list_sessions(userId)
        return {"code": 200, "message": "成功", "data": sessions}
    except Exception as e:
        logger.exception("list_chat_sessions 异常")
        raise HTTPException(status_code=500, detail=str(e))


class CreateSessionRequest(BaseModel):
    """创建会话请求"""
    userId: str = Field(..., description="用户ID")
    title: Optional[str] = Field("新对话", description="会话标题")


@router.post("/chat/sessions")
async def create_chat_session(body: CreateSessionRequest):
    """创建新对话会话"""
    try:
        session = ChatHistoryService.create_session(body.userId, body.title or "新对话")
        if not session:
            raise HTTPException(status_code=500, detail="创建会话失败")
        return {"code": 200, "message": "成功", "data": session}
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("create_chat_session 异常")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/chat/sessions/{session_id}/messages")
async def get_chat_messages(session_id: str, userId: str):
    """获取指定会话的消息列表（校验归属）"""
    try:
        messages = ChatHistoryService.get_messages(session_id, userId)
        return {"code": 200, "message": "成功", "data": messages}
    except Exception as e:
        logger.exception("get_chat_messages 异常")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/chat/sessions/{session_id}")
async def delete_chat_session(
    session_id: str,
    userId: str = Query(..., description="用户ID"),
):
    """删除指定会话（校验归属，消息会随 CASCADE 一并删除）"""
    try:
        logger.info(f"删除会话请求: session_id={session_id}, userId={userId}")
        ok = ChatHistoryService.delete_session(session_id, userId)
        if not ok:
            logger.warning(f"删除会话失败: session_id={session_id}, userId={userId} 会话不存在或无权删除")
            raise HTTPException(status_code=404, detail="会话不存在或无权删除")
        return {"code": 200, "message": "已删除"}
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("delete_chat_session 异常")
        raise HTTPException(status_code=500, detail=str(e))


# ---------- 中国药典（2020版） ----------

class PharmacopoeiaDetailRequest(BaseModel):
    """药典详情请求"""
    entryId: int = Field(..., description="药典条目ID")


@router.post("/pharmacopoeia/detail")
async def pharmacopoeia_detail(body: PharmacopoeiaDetailRequest):
    """
    获取药典条目详情并用 LLM 总结【功能主治】【用法用量】【禁忌】等，返回总结与官方来源链接。
    """
    try:
        detail = pharmacopoeia_service.get_detail(body.entryId)
        title = detail.get("title") or "药典条目"
        cleaned = detail.get("cleaned") or ""
        source_url = detail.get("sourceUrl") or ""
        prompt = (
            "你是一个专业的药师助手。请根据以下《中国药典》的原始数据，为用户总结该药品的【功能与主治】、【用法用量】和【禁忌/注意事项】。\n\n"
            f"药品名：{title}\n\n原始内容：\n{cleaned[:8000]}\n\n"
            "要求：回答必须严谨，不得编造；若原文无某项可写“原文未载”。"
        )
        llm = ModelManager.get_llm(streaming=False)
        msg = await llm.ainvoke([HumanMessage(content=prompt)])
        summary = (msg.content or "").strip()
        return {
            "code": 200,
            "message": "成功",
            "data": {"summary": summary, "sourceUrl": source_url, "title": title}
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("pharmacopoeia_detail 异常")
        raise HTTPException(status_code=500, detail=str(e))
