"""
请求级上下文：用于在同一请求内传递用户经纬度等，供 amap_tool 等使用（本地测试时 IP 为 127.0.0.1，需用前端传来的经纬度）
"""
from contextvars import ContextVar
from typing import Optional

# 当前请求的用户经纬度，格式 "经度,纬度"（如 "104.06,30.63"），由聊天接口在收到前端 userLng/userLat 时设置
current_user_location: ContextVar[Optional[str]] = ContextVar("current_user_location", default=None)


def set_current_user_location(lng: Optional[float], lat: Optional[float]) -> None:
    """设置当前请求的用户经纬度，供 amap_tool 优先于 IP 使用。"""
    if lng is not None and lat is not None:
        try:
            current_user_location.set(f"{float(lng)},{float(lat)}")
        except (TypeError, ValueError):
            current_user_location.set(None)
    else:
        current_user_location.set(None)


def get_current_user_location() -> Optional[str]:
    """获取当前请求的用户经纬度，格式 '经度,纬度'；无则返回 None。"""
    return current_user_location.get()
