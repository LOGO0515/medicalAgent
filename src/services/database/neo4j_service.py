"""
Neo4j图数据库服务
使用连接池管理Neo4j连接
"""
import json
import os
from typing import Optional
from neo4j import GraphDatabase
from ...config.settings import settings


class Neo4jPool:
    """Neo4j连接池类"""
    
    _driver = None
    
    def __init__(self, uri: str, user: str, password: str, database: str, pool_size: int = 20):
        self.uri = uri
        self.user = user
        self.password = password
        self.database = database
        self.pool_size = pool_size
    
    def create_driver(self):
        """创建Neo4j驱动器（懒加载）"""
        if self._driver is None:
            self._driver = GraphDatabase.driver(
                self.uri,
                auth=(self.user, self.password),
                max_connection_pool_size=self.pool_size
            )
        return self._driver
    
    def close(self):
        """关闭驱动器"""
        if self._driver is not None:
            self._driver.close()
            self._driver = None


class Neo4jService:
    """Neo4j服务类"""
    
    _pool: Optional[Neo4jPool] = None
    
    @classmethod
    def _get_pool(cls) -> Neo4jPool:
        """获取连接池（懒加载）"""
        if cls._pool is None:
            database = settings.NEO4J_DATABASE
            pool_size = int(os.getenv("NEO4J_POOL_SIZE", "20"))
            cls._pool = Neo4jPool(
                uri=settings.NEO4J_URI,
                user=settings.NEO4J_USER,
                password=settings.NEO4J_PASSWORD,
                database=database,
                pool_size=pool_size
            )
        return cls._pool
    
    @classmethod
    def execute_query(cls, cypher_query: str) -> str:
        """
        执行Cypher查询
        
        Args:
            cypher_query: Cypher查询语句
            
        Returns:
            查询结果（JSON字符串格式）
        """
        pool = cls._get_pool()
        driver = pool.create_driver()
        
        try:
            with driver.session(database=pool.database) as session:
                result = session.run(cypher_query)
                records = result.data()
                
                if not records:
                    return "查询未返回任何结果"
                
                # 转换为易读的JSON字符串
                return json.dumps(records, ensure_ascii=False, indent=2)
                
        except Exception as e:
            return f"Cypher执行错误: {str(e)}"
    
    @classmethod
    def close(cls):
        """关闭连接池"""
        if cls._pool:
            cls._pool.close()
            cls._pool = None


# 创建全局服务实例
neo4j_service = Neo4jService()
