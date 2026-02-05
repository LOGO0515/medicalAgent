"""
邮件服务：使用 .env 中的 email_host / email_user / email_password 发送验证码等邮件
验证码存入 Redis（key 带 5 分钟 TTL），Redis 不可用时回退到内存。
"""
import smtplib
import random
import string
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from ...config.settings import settings
from ...utils.cache import cache_manager

_CODE_EXPIRE_SECONDS = 300  # 5 分钟有效
_VERIFY_KEY_PREFIX = "verify_code:"


def _generate_code(length: int = 6) -> str:
    return "".join(random.choices(string.digits, k=length))


def _verify_key(email: str) -> str:
    return _VERIFY_KEY_PREFIX + email.strip().lower()


def send_verification_code(to_email: str) -> tuple[bool, str]:
    """
    向指定邮箱发送 6 位数字验证码，并存入 Redis（TTL 5 分钟）供注册时校验。
    Redis 不可用时使用内存缓存。使用 settings 中的 EMAIL_*（来自 .env）。
    Returns:
        (成功与否, 提示信息)
    """
    if not all([settings.EMAIL_HOST, settings.EMAIL_USER, settings.EMAIL_PASSWORD]):
        return False, "邮件服务未配置，请在 .env 中设置 email_host、email_user、email_password"

    code = _generate_code(6)
    key = _verify_key(to_email)
    cache_manager.set(key, code, ttl=_CODE_EXPIRE_SECONDS)

    subject = "医疗问答系统 - 注册验证码"
    body = f"您的注册验证码为：{code}，{_CODE_EXPIRE_SECONDS // 60} 分钟内有效。如非本人操作请忽略。"

    msg = MIMEMultipart()
    msg["Subject"] = subject
    msg["From"] = settings.EMAIL_USER
    msg["To"] = to_email
    msg.attach(MIMEText(body, "plain", "utf-8"))

    try:
        # QQ 邮箱使用 465 端口 SSL
        with smtplib.SMTP_SSL(settings.EMAIL_HOST, settings.EMAIL_PORT or 465, timeout=10) as server:
            server.login(settings.EMAIL_USER, settings.EMAIL_PASSWORD)
            server.sendmail(settings.EMAIL_USER, to_email, msg.as_string())
        return True, "验证码已发送，请查收邮箱"
    except Exception as e:
        cache_manager.delete(key)
        return False, f"发送失败: {str(e)}"


def verify_code(email: str, code: str) -> bool:
    """校验邮箱与验证码是否匹配且未过期（Redis/内存 TTL 由存储时设置），校验通过后删除该 key。"""
    key = _verify_key(email)
    stored = cache_manager.get(key)
    if stored is None:
        return False
    if stored != code.strip():
        return False
    cache_manager.delete(key)
    return True
