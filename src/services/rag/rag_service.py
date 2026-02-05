"""
RAG（检索增强生成）服务
从Milvus向量数据库中检索医疗知识
使用余弦相似度计算，返回最相关的前3条记录
"""
import warnings
from langchain_milvus import Milvus
from ...config.settings import settings
from ...models.model_manager import ModelManager

warnings.filterwarnings("ignore")


class RAGService:
    """RAG服务类 - 仅做检索，不生成答案"""
    
    _vector_db = None
    
    @classmethod
    def _get_embeddings(cls):
        """获取嵌入模型"""
        return ModelManager.get_embedding()
    
    @classmethod
    def _init_vector_db(cls):
        """初始化Milvus向量数据库连接（懒加载）"""
        if cls._vector_db is not None:
            return cls._vector_db
        
        embeddings = cls._get_embeddings()
        
        # 构建Milvus连接参数
        connection_args = {
            "host": settings.MILVUS_HOST,
            "port": settings.MILVUS_PORT,
        }
        
        # 如果提供了用户名和密码，添加到连接参数
        if settings.MILVUS_USER and settings.MILVUS_PASSWORD:
            connection_args["user"] = settings.MILVUS_USER
            connection_args["password"] = settings.MILVUS_PASSWORD
        
        # 如果提供了URI（Milvus Cloud），使用URI连接
        if settings.MILVUS_URI:
            connection_args = {"uri": settings.MILVUS_URI}
            if settings.MILVUS_USER and settings.MILVUS_PASSWORD:
                connection_args["token"] = f"{settings.MILVUS_USER}:{settings.MILVUS_PASSWORD}"
        
        # 检查集合是否存在
        from pymilvus import connections, utility, Collection
        try:
            # 连接到Milvus
            if settings.MILVUS_URI:
                if settings.MILVUS_USER and settings.MILVUS_PASSWORD:
                    connections.connect(uri=settings.MILVUS_URI, token=f"{settings.MILVUS_USER}:{settings.MILVUS_PASSWORD}")
                else:
                    connections.connect(uri=settings.MILVUS_URI)
            else:
                connections.connect(
                    host=settings.MILVUS_HOST,
                    port=settings.MILVUS_PORT,
                    user=settings.MILVUS_USER or "",
                    password=settings.MILVUS_PASSWORD or ""
                )
            
            # 检查集合是否存在并获取信息（兼容新旧版本API）
            num_entities = None
            try:
                # 方法1：尝试使用 utility.has_collection（新版本）
                if hasattr(utility, 'has_collection'):
                    if not utility.has_collection(settings.MILVUS_COLLECTION):
                        raise ValueError(f"Milvus集合 '{settings.MILVUS_COLLECTION}' 不存在，请先导入数据")
                    # 使用 Collection 构造函数获取集合信息
                    collection = Collection(settings.MILVUS_COLLECTION)
                    num_entities = collection.num_entities
                else:
                    # 方法2：直接使用 Collection 构造函数（如果 utility.has_collection 不存在）
                    collection = Collection(settings.MILVUS_COLLECTION)
                    num_entities = collection.num_entities
            except Exception as e:
                # 如果 Collection 构造函数也失败，可能是集合不存在
                error_msg = str(e)
                if "doesn't exist" in error_msg or "不存在" in error_msg or "not found" in error_msg.lower():
                    raise ValueError(f"Milvus集合 '{settings.MILVUS_COLLECTION}' 不存在，请先导入数据")
                # 其他错误，继续尝试创建 Milvus 实例
                print(f"⚠️  检查集合信息时出现警告: {error_msg}，将尝试直接连接")
            
            if num_entities is not None:
                if num_entities == 0:
                    raise ValueError(f"Milvus集合 '{settings.MILVUS_COLLECTION}' 为空，请先导入数据")
                print(f"✅ 成功连接Milvus集合: {settings.MILVUS_COLLECTION}，包含 {num_entities} 条向量")
            else:
                print(f"✅ 成功连接Milvus集合: {settings.MILVUS_COLLECTION}")
            
            # 创建Milvus向量数据库实例
            # 注意：metric_type在创建集合时已定义，这里只需要连接即可
            cls._vector_db = Milvus(
                embedding_function=embeddings,
                collection_name=settings.MILVUS_COLLECTION,
                connection_args=connection_args
            )
            
            connections.disconnect("default")
            return cls._vector_db
            
        except Exception as e:
            try:
                connections.disconnect("default")
            except:
                pass
            raise RuntimeError(f"连接Milvus失败: {str(e)}")
    
    @classmethod
    def retrieve(cls, query: str) -> str:
        """
        检索医疗知识，返回前3条最相关的记录
        
        Args:
            query: 用户查询问题
            
        Returns:
            检索到的前3条最相关的文档内容（格式化的字符串）
        """
        try:
            vector_db = cls._init_vector_db()
            
            # 使用检索器获取前TOP_K条最相关的文档
            retriever = vector_db.as_retriever(
                search_kwargs={"k": settings.RAG_TOP_K}
            )
            
            # 检索文档
            docs = retriever.get_relevant_documents(query)
            
            if not docs:
                return "未找到相关医疗知识"
            
            # 格式化返回结果：将前3条文档内容组合
            results = []
            for i, doc in enumerate(docs, 1):
                content = doc.page_content.strip()
                # 提取元数据信息（如果有）
                metadata = doc.metadata
                source = metadata.get("source", "未知来源")
                
                results.append(f"【知识片段 {i}】\n{content}\n")
            
            # 返回所有检索到的文档内容
            return "\n".join(results)
            
        except Exception as e:
            return f"RAG检索失败：{str(e)}"
    


# 创建全局服务实例
rag_service = RAGService()
