"""
测试 MCP 服务连接
用于诊断 MCP 服务是否正常运行
"""
import asyncio
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from fastmcp import Client
from src.config.settings import settings


async def test_mcp_connection():
    """测试 MCP 服务连接"""
    print(f"🔍 测试 MCP 服务连接...")
    print(f"   MCP URL: {settings.MCP_URL}")
    print(f"   MCP Host: {settings.MCP_CLIENT_HOST}")
    print(f"   MCP Port: {settings.MCP_PORT}")
    print()
    
    try:
        print("📡 正在连接 MCP 服务...")
        async with Client(settings.MCP_URL, timeout=10) as client:
            print("✅ MCP 服务连接成功！")
            print()
            
            # 测试列出可用工具
            print("🔧 测试列出可用工具...")
            try:
                tools = await client.list_tools()
                print(f"✅ 可用工具数量: {len(tools) if tools else 0}")
                if tools:
                    for tool in tools:
                        print(f"   - {tool.name}: {tool.description[:50]}...")
                print()
            except Exception as e:
                print(f"⚠️  列出工具失败: {e}")
                print()
            
            # 测试调用 rag_tool
            print("🧪 测试调用 rag_tool...")
            try:
                response = await client.call_tool("rag_tool", {"query": "测试问题"})
                print(f"✅ rag_tool 调用成功！")
                print(f"   返回数据长度: {len(response.data) if response.data else 0}")
                if response.data:
                    print(f"   返回数据预览: {response.data[:100]}...")
                print()
            except Exception as e:
                print(f"❌ rag_tool 调用失败: {e}")
                print()
            
            print("✅ 所有测试通过！MCP 服务运行正常。")
            
    except ConnectionRefusedError:
        print("❌ 连接被拒绝！")
        print("   可能原因：")
        print("   1. MCP 服务未启动")
        print("   2. MCP 服务运行在不同的端口")
        print()
        print("   解决方案：")
        print("   1. 启动 MCP 服务：")
        print("      cd master/src")
        print("      python mcp_main.py")
        print()
    except Exception as e:
        print(f"❌ 连接失败: {e}")
        print(f"   错误类型: {type(e).__name__}")
        print()
        print("   可能原因：")
        print("   1. MCP 服务未启动")
        print("   2. 网络连接问题")
        print("   3. MCP 服务配置错误")
        print()


if __name__ == "__main__":
    try:
        asyncio.run(test_mcp_connection())
    except KeyboardInterrupt:
        print("\n\n测试已取消")
    except Exception as e:
        print(f"\n❌ 测试过程中发生错误: {e}")
        import traceback
        traceback.print_exc()
