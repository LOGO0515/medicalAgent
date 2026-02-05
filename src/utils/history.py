"""
对话历史管理模块
使用Redis存储对话历史，如果Redis不可用则使用内存存储
"""
from typing import List, Dict
import json
import redis
from langchain_core.chat_history import BaseChatMessageHistory
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from ..config.settings import settings


class RedisChatHistory(BaseChatMessageHistory):
    """基于Redis的聊天历史存储（如果Redis不可用则使用内存）"""
    
    # 类级别的内存存储（当Redis不可用时使用）
    _memory_storage: Dict[str, List[Dict]] = {}
    
    def __init__(self, session_id: str):
        self.session_id = session_id
        self._redis_client = None
        
        # 尝试连接Redis
        try:
            self._redis_client = redis.StrictRedis(
                host=settings.REDIS_HOST,
                port=settings.REDIS_PORT,
                db=settings.REDIS_DB,
                decode_responses=False,  # 需要存储JSON，不使用decode_responses
                socket_connect_timeout=2,
                socket_timeout=2
            )
            self._redis_client.ping()
        except Exception as e:
            print(f"⚠️  Redis 连接失败 ({e})，使用内存存储对话历史")
            self._redis_client = None
    
    @property
    def messages(self) -> List[BaseMessage]:
        """获取历史消息"""
        if self._redis_client:
            try:
                history_json = self._redis_client.get(self.session_id)
                if history_json:
                    message_dict = json.loads(history_json)
                    return [self._deserialize_message(msg) for msg in message_dict]
            except Exception:
                # Redis 连接失败，回退到内存存储
                pass
        
        # 使用内存存储
        if self.session_id in self._memory_storage:
            message_dict = self._memory_storage[self.session_id]
            return [self._deserialize_message(msg) for msg in message_dict]
        return []
    
    def add_messages(self, messages: List[BaseMessage]) -> None:
        """添加消息到历史"""
        current_history = self.messages
        current_history.extend(messages)
        serialized = [self._serialize_message(msg) for msg in current_history]
        
        if self._redis_client:
            try:
                self._redis_client.set(self.session_id, json.dumps(serialized, ensure_ascii=False))
                return
            except Exception:
                # Redis 连接失败，回退到内存存储
                pass
        
        # 使用内存存储
        self._memory_storage[self.session_id] = serialized
    
    def clear(self) -> None:
        """清空历史"""
        if self._redis_client:
            try:
                self._redis_client.delete(self.session_id)
                return
            except Exception:
                pass
        
        # 使用内存存储
        if self.session_id in self._memory_storage:
            del self._memory_storage[self.session_id]
    
    def _deserialize_message(self, msg_dict: dict) -> BaseMessage:
        """反序列化消息"""
        message_type = msg_dict["type"]
        content = msg_dict["content"]
        metadata = msg_dict.get("metadata")
        
        if message_type == "HumanMessage":
            return HumanMessage(content=content, metadata=metadata)
        elif message_type == "AIMessage":
            return AIMessage(content=content, metadata=metadata)
        else:
            raise ValueError(f"不支持的消息类型: {message_type}")
    
    def _serialize_message(self, message: BaseMessage) -> dict:
        """序列化消息"""
        return {
            "type": message.__class__.__name__,
            "content": message.content,
            "metadata": message.metadata if hasattr(message, "metadata") else None,
        }


class HistoryManager:
    """历史管理器"""
    
    @staticmethod
    def get_session_history(session_id: str) -> RedisChatHistory:
        """获取会话历史"""
        return RedisChatHistory(session_id)
