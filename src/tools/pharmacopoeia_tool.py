"""
中国药典（2020版）工具
通过 MCP 调用药典搜索，返回结构化列表供前端展示。
"""
from pydantic import BaseModel, Field
from langchain.tools import tool
from fastmcp import Client
from ..config.settings import settings


class PharmacopoeiaSearchInput(BaseModel):
    """药典搜索输入参数"""
    keyword: str = Field(..., description="药品关键词，如：胃康灵、布洛芬")


@tool("pharmacopoeia_search", args_schema=PharmacopoeiaSearchInput)
def pharmacopoeia_search(keyword: str) -> str:
    """
    《中国药典》2020版药品搜索。根据药名模糊搜索，返回结构化列表（含 id、title、sourceUrl 等），
    供前端展示列表并由用户点击某一项查看详情。
    """
    async def call_remote(k: str):
        try:
            async with Client(settings.MCP_URL) as client:
                response = await client.call_tool("pharmacopoeia_search", {"keyword": k})
                return response.data
        except Exception as e:
            return f'{{"displayText":"药典查询失败：{str(e)}","list":[]}}'

    from .async_utils import run_async
    return run_async(call_remote(keyword))
