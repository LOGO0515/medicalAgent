"""
密码工具：PBKDF2-SHA256 哈希与校验（纯 Python，无额外依赖）

存储格式（类似 Django）：
  pbkdf2_sha256$<iterations>$<salt_b64>$<hash_b64>

说明：
- 数据库只存 password_hash，不存明文 password。
- 迭代次数越大越安全但注册/登录越慢，默认 100_000 平衡速度与安全；可通过环境变量 PASSWORD_PBKDF2_ITERATIONS 调整。
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import os

from ..config.settings import settings

_ALGO = "pbkdf2_sha256"
_HASH_NAME = "sha256"
_ITERATIONS = settings.PASSWORD_PBKDF2_ITERATIONS
_SALT_BYTES = 16
_DKLEN = 32


def _b64e(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode("ascii")


def _b64d(s: str) -> bytes:
    pad = "=" * (-len(s) % 4)
    return base64.urlsafe_b64decode((s + pad).encode("ascii"))


def hash_password(password: str) -> str:
    """对明文密码进行 PBKDF2-SHA256 哈希，返回可存库的 hash 字符串。"""
    if password is None:
        raise ValueError("password is required")
    password = password.strip()
    if not password:
        raise ValueError("password is empty")

    salt = os.urandom(_SALT_BYTES)
    dk = hashlib.pbkdf2_hmac(_HASH_NAME, password.encode("utf-8"), salt, _ITERATIONS, dklen=_DKLEN)
    return f"{_ALGO}${_ITERATIONS}${_b64e(salt)}${_b64e(dk)}"


def verify_password(password_hash: str, password: str) -> bool:
    """校验明文密码是否匹配 hash。"""
    if not password_hash or password is None:
        return False
    try:
        algo, iters_s, salt_b64, hash_b64 = password_hash.split("$", 3)
        if algo != _ALGO:
            return False
        iterations = int(iters_s)
        salt = _b64d(salt_b64)
        expected = _b64d(hash_b64)
        dk = hashlib.pbkdf2_hmac(_HASH_NAME, password.encode("utf-8"), salt, iterations, dklen=len(expected))
        return hmac.compare_digest(dk, expected)
    except Exception:
        return False
