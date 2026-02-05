"""
MCP服务入口文件
启动MCP服务器
"""
import sys
import signal
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from src.mcp_service.server.mcp_server import run_mcp_server

if __name__ == "__main__":
    try:
        run_mcp_server()
    except KeyboardInterrupt:
        print("\n服务器已停止")
    except Exception as e:
        print(f"服务器运行出错: {e}")
        sys.exit(1)
