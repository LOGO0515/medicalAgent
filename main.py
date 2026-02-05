"""
主入口文件
启动FastAPI服务
"""
import os
import sys
from pathlib import Path
import uvicorn

# 若 SSL_CERT_FILE 指向不存在的文件，会导致 httpx/OpenAI 客户端报 FileNotFoundError，此处修复
cert_file = os.environ.get("SSL_CERT_FILE")
if cert_file and not os.path.isfile(cert_file):
    del os.environ["SSL_CERT_FILE"]

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from src.api.app import app
from src.config.settings import settings

if __name__ == "__main__":
    uvicorn.run(
        app,
        host=settings.API_HOST,
        port=settings.API_PORT,
        timeout_keep_alive=300,  # 保持连接超时时间（5分钟）
        timeout_graceful_shutdown=30  # 优雅关闭超时时间
    )
