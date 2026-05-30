import os
from dataclasses import dataclass, field

@dataclass(frozen=True)
class LLMSettings:
    base_url: str = os.getenv("LLM_BASE_URL", "http://localhost:11434")
    # Повертаємо РОЗУМНУ 7B модель
    model_name: str = os.getenv("LLM_MODEL", "qwen2.5:7b-instruct-q4_K_M")
    timeout: int = int(os.getenv("LLM_TIMEOUT", "30"))

@dataclass(frozen=True)
class TTSSettings:
    engine: str = os.getenv("TTS_ENGINE", "piper")
    # Оновлені шляхи до папки models/piper
    model_path: str = os.getenv("TTS_MODEL_PATH", r"D:\minebotgit\TTSLLM\models\piper\uk_UA-ukrainian_tts-medium.onnx")
    config_path: str = os.getenv("TTS_CONFIG_PATH", r"D:\minebotgit\TTSLLM\models\piper\uk_UA-ukrainian_tts-medium.onnx.json")
    voice: str = os.getenv("TTS_VOICE", "ukrainian_tts")

@dataclass(frozen=True)
class AudioSettings:
    sample_rate: int = int(os.getenv("AUDIO_SAMPLE_RATE", "22050"))
    channels: int = int(os.getenv("AUDIO_CHANNELS", "1"))

@dataclass(frozen=True)
class MemorySettings:
    # ЗМЕНШУЄМО ПАМ'ЯТЬ для економії VRAM на RTX 4050
    max_messages: int = int(os.getenv("MEMORY_MAX_MESSAGES", "10"))

@dataclass(frozen=True)
class Settings:
    llm: LLMSettings = field(default_factory=LLMSettings)
    tts: TTSSettings = field(default_factory=TTSSettings)
    audio: AudioSettings = field(default_factory=AudioSettings)
    memory: MemorySettings = field(default_factory=MemorySettings)
    debug: bool = os.getenv("DEBUG", "true").lower() == "true"

settings = Settings()
