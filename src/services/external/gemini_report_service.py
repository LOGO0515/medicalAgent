"""
使用阿里云百炼（DashScope）视觉模型识别检验报告图片中的文字与指标，供后续用文本模型分析。
当主模型不支持多模态时，先由视觉模型做“识图+结构化提取”，再把结果交给主模型解读。

调用方式：OpenAI 兼容接口，base_url 为 DashScope，模型如 qwen-vl-plus。
"""
import base64
import logging
import time
from typing import Optional

logger = logging.getLogger(__name__)

REPORT_EXTRACT_PROMPT = """请识别这张检验/检查报告图片中的全部文字内容，并按以下要求输出：

1. 提取所有可见的：项目名称、检测结果数值、单位、参考范围、异常标记（如↑↓或“偏高”“偏低”）；
2. 若有多张报告或多项检查，请分块列出；
3. 保持原有单位与数字格式，不要改写或推测；
4. 只输出识别到的内容，不要做医学解读或建议。

请直接输出结构化的报告内容（可分段、列表），便于后续分析。"""

QUOTA_OR_ERROR_MSG = (
    "报告识图服务暂时不可用（配额或网络问题），请稍后重试；"
    "您也可以直接输入报告中的关键指标（项目名、数值、参考范围），由我为您解读。"
)
NETWORK_ERROR_MSG = (
    "无法连接识图服务（网络异常）。请检查网络或稍后重试；"
    "您也可以直接输入报告中的关键指标（项目名、数值、参考范围），由我为您解读。"
)


def extract_report_text_from_image(
    image_base64: str,
    api_key: Optional[str] = None,
    model: Optional[str] = None,
    base_url: Optional[str] = None,
) -> str:
    """
    使用阿里云百炼（DashScope）视觉模型识别报告图片，返回提取的文本。
    通过 OpenAI 兼容接口调用，模型如 qwen-vl-plus。

    :param image_base64: 图片的 base64 编码（不含 data:image/...;base64, 前缀）
    :param api_key: API Key，不传则从 settings 读取 ALIYUN_API_KEY / DASHSCOPE_API_KEY
    :param model: 模型名，不传则从 settings.REPORT_VISION_MODEL 读取（默认 qwen-vl-plus）
    :param base_url: 接口地址，不传则从 settings.REPORT_VISION_BASE_URL 读取
    :return: 提取出的报告文本；失败时返回简短错误说明
    """
    try:
        from openai import OpenAI
    except ImportError:
        logger.warning("未安装 openai，无法使用报告识图。请执行: pip install openai")
        return ""

    try:
        from ...config.settings import settings
        key = api_key or getattr(settings, "ALIYUN_API_KEY", None) or ""
        model_name = model or getattr(settings, "REPORT_VISION_MODEL", "qwen-vl-plus") or "qwen-vl-plus"
        url = base_url or getattr(settings, "REPORT_VISION_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1") or "https://dashscope.aliyuncs.com/compatible-mode/v1"
    except Exception:
        key = api_key or ""
        model_name = model or "qwen-vl-plus"
        url = base_url or "https://dashscope.aliyuncs.com/compatible-mode/v1"

    if not key:
        logger.warning("未配置 ALIYUN_API_KEY 或 DASHSCOPE_API_KEY，无法调用报告识图")
        return ""

    raw_b64 = (image_base64 or "").strip()
    if raw_b64.startswith("data:"):
        raw_b64 = raw_b64.split(",", 1)[-1].strip()
    if not raw_b64:
        logger.warning("报告图片 base64 为空")
        return ""

    try:
        base64.b64decode(raw_b64)
    except Exception as e:
        logger.warning(f"报告图片 base64 解码失败: {e}")
        return ""

    image_url = f"data:image/jpeg;base64,{raw_b64}"

    def _call() -> str:
        client = OpenAI(api_key=key, base_url=url)
        completion = client.chat.completions.create(
            model=model_name,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "image_url", "image_url": {"url": image_url}},
                        {"type": "text", "text": REPORT_EXTRACT_PROMPT},
                    ],
                }
            ],
        )
        choice = completion.choices[0] if completion.choices else None
        text = (choice.message.content if choice and choice.message else "" or "").strip()
        return text if text else "未能从图片中识别到有效文字，请确保图片清晰且为检验报告。"

    try:
        return _call()
    except Exception as e:
        err_str = str(e).strip()
        is_429 = "429" in err_str or "quota" in err_str.lower() or "rate" in err_str.lower()
        is_connect = "SSL" in err_str or "EOF" in err_str or "Connect" in err_str or "connection" in err_str.lower()
        if is_429:
            logger.warning(f"报告识图 429/配额限制: {e}")
            try:
                time.sleep(3)
                return _call()
            except Exception as retry_e:
                logger.warning(f"报告识图重试仍失败: {retry_e}")
                return f"[识图失败: {QUOTA_OR_ERROR_MSG}]"
        if is_connect:
            logger.warning(f"报告识图 网络异常: {e}")
            try:
                time.sleep(2)
                return _call()
            except Exception as retry_e:
                logger.warning(f"报告识图网络重试仍失败: {retry_e}")
                return f"[识图失败: {NETWORK_ERROR_MSG}]"
        logger.exception(f"报告识图失败: {e}")
        return f"[识图失败: {err_str[:200]}]，请尝试重新上传或稍后重试。"


async def extract_report_text_from_image_async(
    image_base64: str, api_key: Optional[str] = None
) -> str:
    """异步封装：在线程池中调用同步识图接口，避免阻塞事件循环。"""
    import asyncio
    return await asyncio.to_thread(extract_report_text_from_image, image_base64, api_key)
