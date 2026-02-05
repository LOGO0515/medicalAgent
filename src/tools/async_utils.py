"""
异步工具函数
用于在同步上下文中运行异步函数
"""
import asyncio
import concurrent.futures


def run_async(coro):
    """
    在同步上下文中运行异步函数
    兼容 FastAPI 的异步事件循环
    """
    try:
        # 尝试获取当前事件循环
        loop = asyncio.get_event_loop()
        if loop.is_running():
            # 如果事件循环正在运行，在新线程中创建新的事件循环
            def run_in_thread():
                new_loop = asyncio.new_event_loop()
                asyncio.set_event_loop(new_loop)
                try:
                    return new_loop.run_until_complete(coro)
                finally:
                    new_loop.close()
            
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(run_in_thread)
                return future.result()
        else:
            # 事件循环存在但未运行，可以直接使用
            return loop.run_until_complete(coro)
    except RuntimeError:
        # 没有事件循环，创建新的
        return asyncio.run(coro)
