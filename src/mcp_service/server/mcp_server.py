"""
MCP服务器
提供工具服务接口
"""
import warnings
from fastmcp import FastMCP
from ...config.settings import settings
from ...services.rag.rag_service import rag_service
from ...services.database.sql_service import sql_service
from ...services.database.neo4j_service import neo4j_service
from ...services.external.amap_service import amap_service
from ...services.external.pharmacopoeia_service import pharmacopoeia_service
import json

warnings.filterwarnings("ignore")


def create_mcp_app() -> FastMCP:
    """创建MCP应用"""
    mcp = FastMCP(name="医疗问答MCP服务", version="1.0.0")
    
    # 定义RAG工具
    @mcp.tool(
        name="rag_tool",
        description="医疗知识检索工具，用于回答关于疾病、症状、治疗、护理等专业问题"
    )
    def rag_tool(query: str) -> str:
        """调用RAG服务进行医疗知识检索"""
        return rag_service.retrieve(query)
    
    # 定义SQL工具
    @mcp.tool(
        name="sql_tool",
        description="SQL工具，执行SQL查询语句"
    )
    def sql_tool(sql_query: str) -> str:
        """执行SQL查询"""
        return sql_service.execute_query(sql_query)
    
    # 定义Neo4j工具
    @mcp.tool(
        name="neo4j_tool",
        description="Neo4j工具，执行Cypher查询语句"
    )
    def neo4j_tool(query: str) -> str:
        """执行Cypher查询"""
        return neo4j_service.execute_query(query)
    
    # 定义高德地图工具
    @mcp.tool(
        name="amap_tool",
        description="高德地图工具，用于查询附近医院。支持 address='当前位置' 配合 user_ip 或 user_location(经度,纬度) 定位。"
    )
    def amap_tool(address: str, radius: int = 5000, user_ip: str = "", user_location: str = "") -> str:
        """查询附近医院。user_location 为前端经纬度时优先于 user_ip（本地测试时 IP 为 127.0.0.1）。"""
        return amap_service.search_nearby_hospitals(
            address=address, radius=radius, user_ip=user_ip, user_location=user_location
        )

    # 中国药典（2020版）搜索：返回 JSON 字符串，含 displayText 与 list，供前端展示列表
    @mcp.tool(
        name="pharmacopoeia_search",
        description="《中国药典》2020版药品搜索。当用户查询药品名称、药典、中成药、成方制剂等时调用。输入为药品关键词（如：胃康灵、布洛芬）。"
    )
    def pharmacopoeia_search(keyword: str) -> str:
        """根据药名模糊搜索药典，返回结构化列表。"""
        try:
            result = pharmacopoeia_service.search(keyword)
            total = result.get("total", 0)
            lst = result.get("list", [])
            display_text = f"已找到 {total} 条药典结果，请告知用户点击列表中某一项查看详情。" if lst else "未找到匹配的药典条目，请换关键词重试。"
            return json.dumps({"displayText": display_text, "list": lst}, ensure_ascii=False)
        except ValueError as e:
            return json.dumps({"displayText": str(e), "list": []}, ensure_ascii=False)
        except Exception as e:
            return json.dumps({"displayText": f"药典查询失败：{e}", "list": []}, ensure_ascii=False)
    
    return mcp


def run_mcp_server():
    """运行MCP服务器"""
    mcp = create_mcp_app()
    mcp.run(
        host=settings.MCP_HOST,
        port=settings.MCP_PORT,
        transport=settings.MCP_TRANSPORT
    )


if __name__ == "__main__":
    run_mcp_server()
