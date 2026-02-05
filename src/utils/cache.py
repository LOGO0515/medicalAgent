"""
缓存管理模块
使用Redis进行缓存管理，如果Redis不可用则使用内存缓存
"""
import hashlib
import redis
from typing import Optional, Dict
from ..config.settings import settings


class CacheManager:
    """缓存管理器"""
    
    def __init__(self):
        self._redis_client = None
        self._memory_cache: Dict[str, tuple] = {}  # {key: (value, expire_time)}
        self.ttl = settings.REDIS_CACHE_TTL
        
        # 尝试连接Redis，如果失败则使用内存缓存
        try:
            self._redis_client = redis.StrictRedis(
                host=settings.REDIS_HOST,
                port=settings.REDIS_PORT,
                db=settings.REDIS_DB,
                decode_responses=True,
                socket_connect_timeout=2,  # 2秒超时
                socket_timeout=2
            )
            # 测试连接
            self._redis_client.ping()
            print("✅ Redis 连接成功，使用 Redis 缓存")
        except Exception as e:
            print(f"⚠️  Redis 连接失败 ({e})，使用内存缓存")
            self._redis_client = None
    
    def _generate_key(self, content: str) -> str:
        """生成缓存key"""
        return hashlib.sha256(content.encode()).hexdigest()
    
    def get(self, key: str) -> Optional[str]:
        """获取缓存"""
        if self._redis_client:
            try:
                return self._redis_client.get(key)
            except Exception:
                # Redis 连接失败，回退到内存缓存
                pass
        
        # 使用内存缓存
        if key in self._memory_cache:
            value, expire_time = self._memory_cache[key]
            import time
            if expire_time is None or time.time() < expire_time:
                return value
            else:
                # 已过期，删除
                del self._memory_cache[key]
        return None
    
    def set(self, key: str, value: str, ttl: Optional[int] = None) -> bool:
        """设置缓存"""
        ttl = ttl or self.ttl
        
        if self._redis_client:
            try:
                return self._redis_client.set(key, value, ex=ttl)
            except Exception:
                # Redis 连接失败，回退到内存缓存
                pass
        
        # 使用内存缓存
        import time
        expire_time = time.time() + ttl if ttl else None
        self._memory_cache[key] = (value, expire_time)
        return True
    
    def delete(self, key: str) -> bool:
        """删除缓存"""
        if self._redis_client:
            try:
                return bool(self._redis_client.delete(key))
            except Exception:
                pass
        
        # 使用内存缓存
        if key in self._memory_cache:
            del self._memory_cache[key]
            return True
        return False
    
    def get_or_set(self, content: str, get_value_func) -> str:
        """获取或设置缓存（带回调函数）"""
        key = self._generate_key(content)
        cached = self.get(key)
        
        if cached is not None:
            return cached
        
        value = get_value_func()
        self.set(key, value)
        return value


# 创建全局缓存管理器实例
cache_manager = CacheManager()
