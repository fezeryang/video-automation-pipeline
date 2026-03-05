"""
API 配置管理

支持：
  - DeepSeek API（LLM，OpenAI 兼容接口）
  - ElevenLabs API（高质量 TTS）
  - OpenAI API（备用 LLM + TTS）
"""
from __future__ import annotations
import os
from dataclasses import dataclass, field
from typing import Optional


# ─────────────────────────────────────────────
# API Keys（从环境变量或直接配置）
# ─────────────────────────────────────────────
DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY", "sk-6e78d52fb0da4d7c99d40b2e02008e7a")
DEEPSEEK_BASE_URL = "https://api.deepseek.com/v1"
DEEPSEEK_MODEL = "deepseek-chat"

ELEVENLABS_API_KEY = os.environ.get("ELEVENLABS_API_KEY", "sk_a18b547ab251af0e961db248ac314cd7d8c410b4316d74e3")

# ElevenLabs 推荐声音 ID（中文友好）
ELEVENLABS_VOICES = {
    "rachel": "21m00Tcm4TlvDq8ikWAM",       # 女声，清晰
    "adam": "pNInz6obpgDQGcFmaJgB",          # 男声，专业
    "bella": "EXAVITQu4vr4xnSDxMaL",         # 女声，温柔
    "elli": "MF3mGyEYCl7XYWbV9V6O",          # 女声，活泼
    "josh": "TxGEqnHWrfWFTfGW9XjX",          # 男声，深沉
    "arnold": "VR6AewLTigWG4xSOukaG",        # 男声，有力
    "default": "21m00Tcm4TlvDq8ikWAM",       # 默认使用 rachel
}


@dataclass
class APIConfig:
    """API 配置"""
    # LLM
    llm_provider: str = "deepseek"           # deepseek / openai
    llm_model: str = DEEPSEEK_MODEL
    llm_api_key: str = DEEPSEEK_API_KEY
    llm_base_url: str = DEEPSEEK_BASE_URL

    # TTS
    tts_provider: str = "elevenlabs"         # elevenlabs / openai
    elevenlabs_api_key: str = ELEVENLABS_API_KEY
    elevenlabs_voice_id: str = ELEVENLABS_VOICES["rachel"]
    elevenlabs_model: str = "eleven_multilingual_v2"  # 支持中文

    # OpenAI 备用
    openai_api_key: str = os.environ.get("OPENAI_API_KEY", "")
    openai_tts_voice: str = "alloy"

    def get_llm_client(self):
        """获取 LLM 客户端（OpenAI 兼容）"""
        from openai import OpenAI
        return OpenAI(
            api_key=self.llm_api_key,
            base_url=self.llm_base_url,
        )

    def get_elevenlabs_client(self):
        """获取 ElevenLabs 客户端"""
        from elevenlabs import ElevenLabs
        return ElevenLabs(api_key=self.elevenlabs_api_key)


# 全局默认配置实例
DEFAULT_CONFIG = APIConfig()
