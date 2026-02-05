"""
SQL数据库服务
使用连接池管理MySQL连接
"""
import os
from typing import List, Dict, Any, Optional
from mysql.connector import pooling
from mysql.connector import Error
from ...config.settings import settings


class SQLService:
    """SQL数据库服务类"""
    
    _pool: Optional[pooling.MySQLConnectionPool] = None
    
    @classmethod
    def _get_pool(cls) -> pooling.MySQLConnectionPool:
        """获取连接池（懒加载）"""
        if cls._pool is None:
            pool_size = int(os.getenv("POOL_SIZE", "10"))
            cls._pool = pooling.MySQLConnectionPool(
                pool_name="medical_pool",
                pool_size=pool_size,
                host=settings.MYSQL_HOST,
                port=settings.MYSQL_PORT,
                user=settings.MYSQL_USER,
                password=settings.MYSQL_PASSWORD,
                database=settings.MYSQL_DATABASE
            )
        return cls._pool
    
    @classmethod
    def execute_query(cls, sql_query: str) -> str:
        """
        执行SQL查询
        
        Args:
            sql_query: SQL查询语句
            
        Returns:
            查询结果（字符串格式）
        """
        conn = None
        cursor = None
        try:
            pool = cls._get_pool()
            conn = pool.get_connection()
            cursor = conn.cursor(dictionary=True)  # 返回字典格式
            
            cursor.execute(sql_query)
            result = cursor.fetchall()
            
            if not result:
                return "查询未返回任何结果"
            
            # 转换为易读的字符串格式
            return str(result)
            
        except Error as e:
            return f"SQL执行错误: {str(e)}"
        except Exception as e:
            return f"未知错误: {str(e)}"
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    @classmethod
    def execute_query_list(cls, sql_query: str) -> List[Dict[str, Any]]:
        """
        执行SQL查询并返回字典列表（用于业务层解析）
        
        Args:
            sql_query: SQL查询语句
            
        Returns:
            查询结果列表，每行一个字典；失败或无结果返回空列表
        """
        conn = None
        cursor = None
        try:
            pool = cls._get_pool()
            conn = pool.get_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute(sql_query)
            result = cursor.fetchall()
            if not result:
                return []
            # 将 datetime 等转为字符串，便于 JSON 序列化
            out = []
            for row in result:
                d = {}
                for k, v in row.items():
                    if hasattr(v, "isoformat"):
                        d[k] = v.isoformat() if v else None
                    else:
                        d[k] = v
                out.append(d)
            return out
        except Error as e:
            return []
        except Exception as e:
            return []
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()
    
    @classmethod
    def execute_update(cls, sql_query: str) -> str:
        """
        执行SQL更新（INSERT/UPDATE/DELETE）
        
        Args:
            sql_query: SQL更新语句
            
        Returns:
            执行结果
        """
        conn = None
        cursor = None
        try:
            pool = cls._get_pool()
            conn = pool.get_connection()
            cursor = conn.cursor()
            
            cursor.execute(sql_query)
            conn.commit()
            
            affected_rows = cursor.rowcount
            return f"执行成功，影响行数: {affected_rows}"
            
        except Error as e:
            if conn:
                conn.rollback()
            return f"SQL执行错误: {str(e)}"
        except Exception as e:
            if conn:
                conn.rollback()
            return f"未知错误: {str(e)}"
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()


# 创建全局服务实例
sql_service = SQLService()
