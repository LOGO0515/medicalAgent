"""
配置管理模块
统一管理所有配置项，从环境变量读取
"""
import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

# 项目根目录
PROJECT_ROOT = Path(__file__).parent.parent.parent

# 加载环境变量（从项目根目录加载.env文件）
env_path = PROJECT_ROOT / ".env"
load_dotenv(dotenv_path=env_path)


class Settings:
    """应用配置类"""
    # 注意：PROJECT_ROOT在模块级别已定义，类中可直接使用
    
    # ========== API配置 ==========
    API_HOST: str = os.getenv("API_HOST", "0.0.0.0")
    API_PORT: int = int(os.getenv("API_PORT", "8000"))
    API_TITLE: str = os.getenv("API_TITLE", "医疗问答系统")
    API_DESCRIPTION: str = os.getenv("API_DESCRIPTION", "基于LangChain Agent和MCP的医疗问答系统")
    
    # ========== CORS配置 ==========
    # 默认允许所有来源（开发环境），生产环境建议指定具体域名
    _cors_origins = os.getenv("CORS_ORIGINS", "*")
    CORS_ORIGINS: list = ["*"] if _cors_origins == "*" else _cors_origins.split(",")
    
    # ========== Redis配置 ==========
    REDIS_HOST: str = os.getenv("REDIS_HOST", "127.0.0.1")
    REDIS_PORT: int = int(os.getenv("REDIS_PORT", "6379"))
    REDIS_DB: int = int(os.getenv("REDIS_DB", "0"))
    REDIS_CACHE_TTL: int = int(os.getenv("REDIS_CACHE_TTL", "60"))  # 缓存过期时间（秒）
    
    # 密码哈希 PBKDF2 迭代次数：越大越安全但注册/登录越慢，默认 100000 平衡速度与安全
    PASSWORD_PBKDF2_ITERATIONS: int = int(os.getenv("PASSWORD_PBKDF2_ITERATIONS", "100000"))
    
    # ========== 模型配置 ==========
    MODEL_NAME: str = os.getenv("MODEL_NAME", "qwen-max")
    MODEL_API_BASE: str = os.getenv("OPENAI_API_BASE", "")
    MODEL_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    MODEL_TEMPERATURE: float = float(os.getenv("MODEL_TEMPERATURE", "0.1"))
    MODEL_TIMEOUT: int = int(os.getenv("MODEL_TIMEOUT", "180"))  # 3分钟超时，因为RAG检索和模型生成需要较长时间
    
    # ========== 嵌入模型配置 ==========
    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "")
    USE_GPU: bool = os.getenv("USE_GPU", "0") == "1"
    
    # ========== 向量数据库配置 (Milvus) ==========
    MILVUS_HOST: str = os.getenv("MILVUS_HOST", "127.0.0.1")
    MILVUS_PORT: int = int(os.getenv("MILVUS_PORT", "19530"))
    MILVUS_COLLECTION: str = os.getenv("MILVUS_COLLECTION", "huatuo_rag")
    MILVUS_USER: Optional[str] = os.getenv("MILVUS_USER")
    MILVUS_PASSWORD: Optional[str] = os.getenv("MILVUS_PASSWORD")
    MILVUS_URI: Optional[str] = os.getenv("MILVUS_URI")  # Milvus Cloud URI (可选)
    
    # ========== 数据库配置 ==========
    # MySQL配置
    MYSQL_HOST: str = os.getenv("MYSQL_HOST", "127.0.0.1")
    MYSQL_PORT: int = int(os.getenv("MYSQL_PORT", "3306"))
    MYSQL_USER: str = os.getenv("MYSQL_USER", "root")
    MYSQL_PASSWORD: str = os.getenv("MYSQL_PASSWORD", "")
    MYSQL_DATABASE: str = os.getenv("MYSQL_DATABASE", "medical_db")
    
    # Neo4j配置
    NEO4J_URI: str = os.getenv("NEO4J_URI", "bolt://127.0.0.1:7687")
    NEO4J_USER: str = os.getenv("NEO4J_USER", "neo4j")
    NEO4J_PASSWORD: str = os.getenv("NEO4J_PASSWORD", "")
    NEO4J_DATABASE: str = os.getenv("NEO4J_DATABASE", "qamedicalgraph")
    
    # ========== MCP服务配置 ==========
    # 注意：MCP_HOST 用于服务端绑定，MCP_CLIENT_HOST 用于客户端连接
    MCP_HOST: str = os.getenv("MCP_HOST", "0.0.0.0")  # 服务端绑定地址
    MCP_CLIENT_HOST: str = os.getenv("MCP_CLIENT_HOST", "127.0.0.1")  # 客户端连接地址
    MCP_PORT: int = int(os.getenv("MCP_PORT", "9000"))
    MCP_TRANSPORT: str = os.getenv("MCP_TRANSPORT", "sse")
    MCP_URL: str = f"http://{MCP_CLIENT_HOST}:{MCP_PORT}/sse"
    
    # ========== RAG配置 ==========
    RAG_DOC_DIR: str = os.getenv("RAG_DOC_DIR", str(PROJECT_ROOT / "data" / "raw" / "medical_docs"))
    RAG_TOP_K: int = int(os.getenv("RAG_TOP_K", "3"))  # 返回前3条最相关的记录
    RAG_CHUNK_SIZE: int = int(os.getenv("RAG_CHUNK_SIZE", "1000"))
    RAG_CHUNK_OVERLAP: int = int(os.getenv("RAG_CHUNK_OVERLAP", "200"))
    
    # ========== Agent配置 ==========
    AGENT_MAX_ITERATIONS: int = int(os.getenv("AGENT_MAX_ITERATIONS", "30"))
    AGENT_MAX_EXECUTION_TIME: int = int(os.getenv("AGENT_MAX_EXECUTION_TIME", "120"))
    AGENT_VERBOSE: bool = os.getenv("AGENT_VERBOSE", "True").lower() == "true"
    
    # ========== 语音识别配置 ==========
    VOSK_MODEL_PATH: Optional[str] = os.getenv("VOSK_MODEL_PATH")
    VOSK_SAMPLE_RATE: int = int(os.getenv("VOSK_SAMPLE_RATE", "16000"))
    
    # ========== 外部服务配置 ==========
    # 高德地图API
    AMAP_API_KEY: Optional[str] = os.getenv("AMAP_API_KEY") or os.getenv("AMAP_KEY")
    # 报告图片识别：优先使用阿里云百炼（DashScope）视觉模型
    ALIYUN_API_KEY: Optional[str] = os.getenv("ALIYUN_API_KEY") or os.getenv("DASHSCOPE_API_KEY")
    REPORT_VISION_MODEL: str = os.getenv("REPORT_VISION_MODEL", "qwen-vl-plus")  # 视觉模型，如 qwen-vl-plus
    REPORT_VISION_BASE_URL: str = os.getenv("REPORT_VISION_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
    
    # 邮件服务配置（支持 .env 中小写 email_host / email_user / email_password）
    EMAIL_HOST: Optional[str] = os.getenv("EMAIL_HOST") or os.getenv("email_host")
    EMAIL_PORT: int = int(os.getenv("EMAIL_PORT", "465"))
    EMAIL_USER: Optional[str] = os.getenv("EMAIL_USER") or os.getenv("email_user")
    EMAIL_PASSWORD: Optional[str] = os.getenv("EMAIL_PASSWORD") or os.getenv("email_password")
    
    # ========== 华佗数据集配置 ==========
    HUATUO_DATA_DIR: str = os.getenv("HUATUO_DATA_DIR", str(PROJECT_ROOT / "data" / "raw"))
    HUATUO_PROCESSED_DIR: str = os.getenv("HUATUO_PROCESSED_DIR", str(PROJECT_ROOT / "data" / "processed"))
    
    @classmethod
    def get_mysql_url(cls) -> str:
        """获取MySQL连接URL"""
        return f"mysql+pymysql://{cls.MYSQL_USER}:{cls.MYSQL_PASSWORD}@{cls.MYSQL_HOST}:{cls.MYSQL_PORT}/{cls.MYSQL_DATABASE}"
    
    @classmethod
    def validate(cls) -> bool:
        """验证必要的配置项"""
        required_configs = [
            ("MODEL_API_KEY", cls.MODEL_API_KEY),
            ("EMBEDDING_MODEL", cls.EMBEDDING_MODEL),
        ]
        
        missing = [name for name, value in required_configs if not value]
        if missing:
            raise ValueError(f"缺少必要的配置项: {', '.join(missing)}")
        
        return True


# 创建全局配置实例
settings = Settings()
