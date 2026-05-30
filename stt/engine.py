import os
from faster_whisper import WhisperModel
from utils.logger import setup_logger
import asyncio
import numpy as np

logger = setup_logger("STTEngine")

class STTEngine:
    def __init__(self, model_size: str = "small"):
        self.model_size = model_size
        self.model = None
        
    def load_model(self):
        if self.model is None:
            try:
                self.model = WhisperModel(self.model_size, device="cuda", compute_type="float16", download_root="./models/whisper")
                logger.info(f"Whisper model '{self.model_size}' loaded on CUDA.")
            except Exception as e:
                logger.warning(f"CUDA failed: {e}. Using CPU.")
                self.model = WhisperModel(self.model_size, device="cpu", compute_type="int8", download_root="./models/whisper")

    async def transcribe(self, audio_data: np.ndarray) -> str:
        if self.model is None:
            await asyncio.to_thread(self.load_model)
            
        try:
            # ТРИМОВНИЙ ПРОМПТ (UA/RU/EN)
            prompt = (
                "Українська мова, русский язык, English. Суржик. "
                "Привіт, как дела? Hello, how are you? "
                "Я говорю змішаною мовою, зрозумій мене. "
                "Квалком, Леново, Гугл, Майкрософт, Оллама."
            )
            
            segments, info = await asyncio.to_thread(
                self.model.transcribe, 
                audio_data, 
                beam_size=7,
                initial_prompt=prompt,
                language="uk", # Лишаємо 'uk' як базу, але промпт додає підтримку RU/EN
                vad_filter=True,
                vad_parameters=dict(min_silence_duration_ms=400)
            )
            
            text = "".join([segment.text for segment in segments]).strip()
            if len(text) < 2: return ""
            logger.info(f"STT Result: {text}")
            return text
        except Exception as e:
            logger.error(f"Transcription error: {e}")
            return ""
