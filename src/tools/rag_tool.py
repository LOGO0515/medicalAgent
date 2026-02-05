"""
RAG工具
通过MCP服务调用RAG检索
"""
import logging
import asyncio
from pydantic import BaseModel, Field
from langchain.tools import tool
from fastmcp import Client
from ..config.settings import settings

logger = logging.getLogger(__name__)


class RAGInput(BaseModel):
    """RAG工具输入参数"""
    query: str = Field(..., description='医疗相关问题，如"高血压的症状有哪些？"')


from .async_utils import run_async


@tool("rag_tool", args_schema=RAGInput)
def rag_tool(query: str) -> str:
    """
    医疗知识检索工具，通过MCP服务调用RAG检索
    
    Args:
        query: 医疗相关问题
        
    Returns:
        检索到的医疗知识
    """
    async def call_rag_remote(query: str):
        try:
            logger.info(f"[RAG工具] 尝试连接MCP服务: {settings.MCP_URL}")
            print(f"[RAG工具] 尝试连接MCP服务: {settings.MCP_URL}")
            async with Client(settings.MCP_URL, timeout=180) as client:  # 3分钟超时，RAG检索可能需要较长时间
                logger.info(f"[RAG工具] MCP连接成功，调用rag_tool，查询: {query}")
                print(f"[RAG工具] MCP连接成功，调用rag_tool，查询: {query}")
                response = await client.call_tool("rag_tool", {"query": query})
                logger.info(f"[RAG工具] 调用成功，返回数据长度: {len(response.data) if response.data else 0}")
                print(f"[RAG工具] 调用成功")
                return response.data
        except Exception as e:
            error_msg = f"远程调用失败：{str(e)}"
            logger.error(f"[RAG工具] {error_msg}")
            print(f"[RAG工具] ❌ {error_msg}")
            return error_msg
    
    return run_async(call_rag_remote(query))
