"""
对话历史服务：基于 MySQL 的会话与消息存储
"""
from typing import List, Dict, Any, Optional
import json
from .sql_service import SQLService


def _escape(s: str) -> str:
    return (s or "").replace("\\", "\\\\").replace("'", "''")


class ChatHistoryService:
    """对话历史服务"""

    @staticmethod
    def list_sessions(user_id: str) -> List[Dict[str, Any]]:
        """获取用户的会话列表，按更新时间倒序"""
        uid = _escape(str(user_id))
        sql = (
            f"SELECT id, user_id, title, created_at, updated_at "
            f"FROM chat_sessions WHERE user_id = {uid} ORDER BY updated_at DESC"
        )
        rows = SQLService.execute_query_list(sql)
        return [
            {
                "id": str(r["id"]),
                "userId": str(r["user_id"]),
                "title": r["title"] or "新对话",
                "createdAt": r["created_at"],
                "updatedAt": r["updated_at"],
            }
            for r in rows
        ]

    @staticmethod
    def create_session(user_id: str, title: str = "新对话") -> Optional[Dict[str, Any]]:
        """创建新会话，返回 { id, title, createdAt }"""
        uid = _escape(str(user_id))
        t = _escape(title)[:200]
        sql = f"INSERT INTO chat_sessions (user_id, title) VALUES ({uid}, '{t}')"
        res = SQLService.execute_update(sql)
        if "错误" in res:
            return None
        # 取刚插入的 id
        get_sql = f"SELECT id, title, created_at FROM chat_sessions WHERE user_id = {uid} ORDER BY id DESC LIMIT 1"
        rows = SQLService.execute_query_list(get_sql)
        if not rows:
            return None
        r = rows[0]
        return {"id": str(r["id"]), "title": r["title"] or "新对话", "createdAt": r["created_at"]}

    @staticmethod
    def get_session(session_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        """获取会话详情（校验归属）"""
        sid = _escape(str(session_id))
        uid = _escape(str(user_id))
        sql = f"SELECT id, user_id, title, created_at, updated_at FROM chat_sessions WHERE id = {sid} AND user_id = {uid} LIMIT 1"
        rows = SQLService.execute_query_list(sql)
        if not rows:
            return None
        r = rows[0]
        return {"id": str(r["id"]), "userId": str(r["user_id"]), "title": r["title"], "createdAt": r["created_at"], "updatedAt": r["updated_at"]}

    @staticmethod
    def get_messages(session_id: str, user_id: str) -> List[Dict[str, Any]]:
        """获取会话消息列表（校验会话归属用户）"""
        session = ChatHistoryService.get_session(session_id, user_id)
        if not session:
            return []
        sid = _escape(str(session_id))
        sql = f"SELECT id, session_id, role, content, thinking_steps, created_at FROM chat_messages WHERE session_id = {sid} ORDER BY id ASC"
        rows = SQLService.execute_query_list(sql)
        out = []
        for r in rows:
            steps = None
            if r.get("thinking_steps"):
                try:
                    steps = json.loads(r["thinking_steps"]) if isinstance(r["thinking_steps"], str) else r["thinking_steps"]
                except Exception:
                    pass
            out.append({
                "id": str(r["id"]),
                "sessionId": str(r["session_id"]),
                "type": r["role"],
                "content": r["content"] or "",
                "thinkingSteps": steps or [],
                "time": r["created_at"],
            })
        return out

    @staticmethod
    def save_message(session_id: str, user_id: str, role: str, content: str, thinking_steps: Optional[List[Dict]] = None) -> bool:
        """写入一条消息（校验会话归属）"""
        session = ChatHistoryService.get_session(session_id, user_id)
        if not session:
            return False
        sid = _escape(str(session_id))
        r = _escape(role)[:20]
        c = _escape(content)
        steps_json = "NULL"
        if thinking_steps is not None:
            try:
                steps_json = "'" + _escape(json.dumps(thinking_steps, ensure_ascii=False)) + "'"
            except Exception:
                pass
        sql = f"INSERT INTO chat_messages (session_id, role, content, thinking_steps) VALUES ({sid}, '{r}', '{c}', {steps_json})"
        res = SQLService.execute_update(sql)
        return "错误" not in res

    @staticmethod
    def update_session_title(session_id: str, user_id: str, title: str) -> bool:
        """更新会话标题"""
        session = ChatHistoryService.get_session(session_id, user_id)
        if not session:
            return False
        sid = _escape(str(session_id))
        t = _escape(title)[:200]
        sql = f"UPDATE chat_sessions SET title = '{t}' WHERE id = {sid}"
        res = SQLService.execute_update(sql)
        return "错误" not in res

    @staticmethod
    def delete_session(session_id: str, user_id: str) -> bool:
        """删除会话（消息因 ON DELETE CASCADE 会一并删除），校验归属"""
        session = ChatHistoryService.get_session(session_id, user_id)
        if not session:
            return False
        sid = _escape(str(session_id))
        sql = f"DELETE FROM chat_sessions WHERE id = {sid}"
        res = SQLService.execute_update(sql)
        return "错误" not in res
