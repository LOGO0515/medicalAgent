"""
高德地图服务模块
提供定位、搜索附近医院、路线规划等功能
"""
import requests
import logging
from typing import List, Dict, Optional
from ...config.settings import settings

logger = logging.getLogger(__name__)

class AmapService:
    """高德地图服务类"""
    
    BASE_URL = "https://restapi.amap.com/v3"
    
    @classmethod
    def get_location_by_ip(cls, ip: str = "") -> Optional[Dict]:
        """
        通过IP获取定位
        如果ip为空，高德API会自动根据请求来源IP进行定位
        """
        if not settings.AMAP_API_KEY:
            return None
            
        url = f"{cls.BASE_URL}/ip"
        params = {
            "key": settings.AMAP_API_KEY
        }
        if ip:
            params["ip"] = ip
        
        try:
            response = requests.get(url, params=params, timeout=5)
            data = response.json()
            if data.get("status") == "1":
                return {
                    "city": data.get("city"),
                    "adcode": data.get("adcode"),
                    "rectangle": data.get("rectangle"), # 格式: "116.01,39.66;116.78,40.21"
                    "info": "OK"
                }
        except Exception as e:
            logger.error(f"IP定位异常: {e}")
        return None

    @classmethod
    def search_nearby_hospitals(
        cls,
        location: str = None,
        address: str = None,
        radius: int = 5000,
        user_ip: str = "",
        user_location: str = "",
    ) -> str:
        """
        搜索附近医院。
        user_location: 前端传来的经纬度，格式 "经度,纬度"，优先于 user_ip 使用（本地测试 IP 为 127.0.0.1 时必传）。
        """
        if not settings.AMAP_API_KEY:
            return "未配置高德地图API Key，无法开启导航。"

        # 0. 若调用方传入用户经纬度（前端定位），直接使用，优先于 IP（本地测试 IP 为 127.0.0.1 时依赖此参数）
        is_auto_location = False
        if user_location and user_location.strip():
            parts = user_location.strip().split(",")
            if len(parts) >= 2:
                try:
                    lng, lat = float(parts[0].strip()), float(parts[1].strip())
                    location = f"{lng},{lat}"
                    address = "您当前定位"
                    is_auto_location = True
                except (ValueError, IndexError):
                    pass

        # 1. 未得到 location 时，按自动定位意图处理（IP 或地址）
        if not location:
            if address in ["当前位置", "我现在的位置", "这里", "附近", None] or not address:
                is_auto_location = True
                ip_loc = cls.get_location_by_ip(user_ip)
                if ip_loc and ip_loc.get("rectangle"):
                    rect = ip_loc["rectangle"].split(";")[0]
                    location = rect
                    address = f"您所在的城市 ({ip_loc.get('city', '未知')})"
                else:
                    return "抱歉，由于无法获取您的地理位置，请直接告诉我您的具体地址（如：成都市双流区XX路）。"
            else:
                is_auto_location = False

        # 2. 如果是具体地址而非自动定位词，进行地理编码
        if not is_auto_location and address and not location:
            geo_url = f"{cls.BASE_URL}/geocode/geo"
            geo_params = {"key": settings.AMAP_API_KEY, "address": address}
            try:
                res = requests.get(geo_url, params=geo_params, timeout=5).json()
                if res.get("status") == "1" and res.get("geocodes"):
                    location = res["geocodes"][0]["location"]
            except Exception as e:
                logger.error(f"地理编码失败: {e}")

        if not location:
            return "位置获取失败，请手动输入详细地址。"

        # 3. 搜索附近 POI
        search_url = f"{cls.BASE_URL}/place/around"
        search_params = {
            "key": settings.AMAP_API_KEY,
            "location": location,
            "keywords": "医院",
            "types": "090100|090101|090102",
            "radius": radius,
            "sortrule": "distance",
            "offset": 5,
            "page": 1
        }

        try:
            res = requests.get(search_url, params=search_params, timeout=5).json()
            if res.get("status") == "1" and res.get("pois"):
                hospitals = res["pois"]
                header = "### 📍 自动定位成功\n" if is_auto_location else f"### 📍 地址【{address}】附近的医院：\n"
                result = [header]
                for i, poi in enumerate(hospitals):
                    dist = poi.get('distance', '未知')
                    result.append(f"{i+1}. **{poi['name']}**")
                    result.append(f"   - 距离：{dist}米")
                    result.append(f"   - 地址：{poi['address']}")
                    nav_url = f"https://uri.amap.com/marker?position={poi['location']}&name={poi['name']}&src=medical_qa&coordinate=gaode&callnative=0"
                    result.append(f"   - [🗺️ 点击开启地图导航]({nav_url})")
                
                return "\n".join(result)
            else:
                return f"在您的位置 ({address}) 附近未找到相关医院，请尝试扩大范围或输入更精确的地址。"
        except Exception as e:
            return f"查询出错：{str(e)}"

amap_service = AmapService()
