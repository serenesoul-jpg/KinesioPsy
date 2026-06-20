"""
数据安全与脱敏工具（占位实现）。

心理健康数据属高度敏感信息，所有涉及用户特征、视频路径、
量表原始作答的处理 MUST 经过加密存储与脱敏展示。
生产环境需替换为 AES-GCM / Fernet 等成熟方案。
"""

from app.core.config import get_settings


def encrypt_sensitive(value: str) -> str:
    """
    加密敏感字段占位函数。

    TODO: 接入 AES-GCM 或 cryptography.fernet，使用 settings.encryption_key。
    当前仅作标识，禁止在生产环境直接使用明文存储。
    """
    if not value:
        return value
    # 占位：生产环境必须替换为真实加密逻辑
    return f"ENC::{value}"


def decrypt_sensitive(encrypted: str) -> str:
    """
    解密敏感字段占位函数。

    TODO: 与 encrypt_sensitive 配对实现。
    """
    if encrypted.startswith("ENC::"):
        return encrypted[5:]
    return encrypted


def desensitize_phone(phone: str) -> str:
    """手机号脱敏展示，如 138****5678。"""
    if len(phone) < 7:
        return "***"
    return f"{phone[:3]}****{phone[-4:]}"


def desensitize_name(name: str) -> str:
    """姓名脱敏展示，如 张*三。"""
    if len(name) <= 1:
        return "*"
    if len(name) == 2:
        return f"{name[0]}*"
    return f"{name[0]}{'*' * (len(name) - 2)}{name[-1]}"


def hash_video_reference(oss_key: str) -> str:
    """
    视频 OSS 路径哈希占位。

    数据库中可仅存哈希引用，真实路径加密存储，
    原始视频在骨骼点提取后按策略销毁。
    """
    settings = get_settings()
    # TODO: 使用 HMAC-SHA256(settings.encryption_key, oss_key)
    return f"VIDREF::{hash(oss_key) & 0xFFFFFFFF:08x}"
