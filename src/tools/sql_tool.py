"""
SQL工具
通过MCP服务调用SQL查询
"""
import logging
from pydantic import BaseModel, Field
from langchain.tools import tool
from fastmcp import Client
import asyncio
from ..config.settings import settings

logger = logging.getLogger(__name__)


class SqlToolInput(BaseModel):
    """SQL工具输入参数"""
    sql_query: str = Field(..., description="SQL查询语句")


@tool("sql_tool", args_schema=SqlToolInput)
def sql_tool(sql_query: str) -> str:
    """
    执行SQL查询工具，通过MCP服务调用
    
    Args:
        sql_query: SQL查询语句
        
    Returns:
        查询结果
    """
    async def run_sql_query(sql_query: str):
        try:
            logger.info(f"[SQL工具] 尝试连接MCP服务: {settings.MCP_URL}")
            print(f"[SQL工具] 尝试连接MCP服务: {settings.MCP_URL}")
            async with Client(settings.MCP_URL) as client:
                logger.info(f"[SQL工具] MCP连接成功，执行SQL: {sql_query[:100]}...")
                print(f"[SQL工具] MCP连接成功，执行SQL")
                rs = await client.call_tool("sql_tool", {"sql_query": sql_query})
                logger.info(f"[SQL工具] 执行成功")
                print(f"[SQL工具] 执行成功")
                return rs.data
        except Exception as e:
            error_msg = f"远程调用失败：{str(e)}"
            logger.error(f"[SQL工具] {error_msg}")
            print(f"[SQL工具] ❌ {error_msg}")
            return error_msg
    
    # 使用异步工具函数
    from .async_utils import run_async
    return run_async(run_sql_query(sql_query))
