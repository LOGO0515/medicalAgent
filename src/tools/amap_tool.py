"""
高德地图工具
通过MCP服务调用高德地图API。优先使用请求上下文中前端传来的经纬度（本地测试 IP 为 127.0.0.1 时必用）。
"""
from pydantic import BaseModel, Field
from langchain.tools import tool
from fastmcp import Client
from ..config.settings import settings
from ..utils.request_context import get_current_user_location


class AmapToolInput(BaseModel):
    """高德地图工具输入参数"""
    user_address: str = Field(..., description="用户的当前地址，如果是自动定位请填'当前位置'")
    radius: int = Field(5000, description="搜索半径（米），默认5000米")
    user_ip: str = Field("", description="用户的IP地址，用于自动定位，由系统自动填充；有前端经纬度时优先用经纬度")


@tool("amap_tool", args_schema=AmapToolInput)
def amap_tool(user_address: str, radius: int = 5000, user_ip: str = "") -> str:
    """
    高德地图工具：查询指定地址附近的医院及路线。
    若系统已提供用户经纬度（前端定位），将优先使用；否则使用 user_ip 进行定位。
    """
    async def call_amap_remote(address: str, radius: int, ip: str, user_location: str = ""):
        try:
            async with Client(settings.MCP_URL) as client:
                payload = {"address": address, "radius": radius, "user_ip": ip}
                if user_location:
                    payload["user_location"] = user_location
                response = await client.call_tool("amap_tool", payload)
                return response.data
        except Exception as e:
            return f"地图服务调用失败：{str(e)}"

    from .async_utils import run_async
    user_location = get_current_user_location() or ""
    return run_async(call_amap_remote(user_address, radius, user_ip, user_location))
