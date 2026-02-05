"""
Neo4j工具
通过MCP服务调用Cypher查询
"""
from pydantic import BaseModel, Field
from langchain.tools import tool
from fastmcp import Client
import asyncio
from ..config.settings import settings


class Neo4jInput(BaseModel):
    """Neo4j工具输入参数"""
    query: str = Field(..., description="Cypher查询语句")


@tool("neo4j_tool", args_schema=Neo4jInput)
def neo4j_tool(query: str) -> str:
    """
    执行Cypher查询工具，通过MCP服务调用
    
    Args:
        query: Cypher查询语句
        
    Returns:
        查询结果
    """
    async def run_query(query: str):
        try:
            async with Client(settings.MCP_URL) as client:
                rs = await client.call_tool("neo4j_tool", {"query": query})
                return rs.data
        except Exception as e:
            return f"远程调用失败：{str(e)}"
    
    # 使用异步工具函数
    from .async_utils import run_async
    return run_async(run_query(query))
