import asyncio
import numpy as np
from typing import AsyncGenerator, Optional, Any
from tts.engine import TTSEngine
from config.settings import settings
from utils.logger import setup_logger
from metrics.performance_monitor import monitor
import os
import re
import io

# Спробуємо імпортувати бібліотеки
try:
    from piper import PiperVoice
    HAS_PIPER_LIB = True
except ImportError:
    HAS_PIPER_LIB = False

try:
    from num2words import num2words
    HAS_NUM2WORDS = True
except ImportError:
    HAS_NUM2WORDS = False

logger = setup_logger("PiperEngine")

class PiperEngine(TTSEngine):
    def __init__(self):
        self.model_path = settings.tts.model_path
        self.config_path = settings.tts.config_path
        self.piper_exe = r"D:\minebotgit\TTSLLM\piper_bin\piper.exe"
        self._voice: Optional[Any] = None
        self._is_stopped = False

    def _transliterate_en(self, text: str) -> str:
        """Проста транслітерація англійських слів для українського Piper"""
        # Словник поширених слів та брендів
        en_map = {
            'google': 'гугл', 'apple': 'епл', 'microsoft': 'майкрософт',
            'minecraft': 'майнкрафт', 'qualcomm': 'квалком', 'lenovo': 'леново',
            'xiaomi': 'сіомі', 'asus': 'асус', 'intel': 'інтел', 'nvidia': 'енвідіа',
            'youtube': 'ютуб', 'facebook': 'фейсбук', 'whatsapp': 'ватсап',
            'hi': 'хай', 'hello': 'хеллоу', 'ok': 'окей', 'okay': 'окей',
            'what': 'вот', 'is': 'із', 'the': 'зе', 'up': 'ап'
        }
        
        words = text.split()
        processed_words = []
        for word in words:
            # Видаляємо пунктуацію для перевірки
            clean_word = re.sub(r'[^a-zA-Z]', '', word.lower())
            if clean_word in en_map:
                # Замінюємо на відому транслітерацію
                processed_words.append(word.lower().replace(clean_word, en_map[clean_word]))
            elif re.search(r'[a-zA-Z]', word):
                # Якщо слово англійське але не в словнику - просто лишаємо (Piper спробує прочитати по буквах)
                # або можна додати загальну логіку транслітерації
                processed_words.append(word)
            else:
                processed_words.append(word)
                
        return " ".join(processed_words)

    def _preprocess_text(self, text: str) -> str:
        """Остаточна чистка та підготовка тексту для Piper"""
        if not re.search(r'[а-яіїєґa-z0-9]', text.lower()):
            return ""

        # 1. Транслітерація англійських слів
        processed = self._transliterate_en(text)

        # 2. Заміна російських літер
        r_to_u = {'ы': 'и', 'э': 'е', 'ё': 'е', 'ъ': ''}
        for r_char, u_char in r_to_u.items():
            processed = processed.replace(r_char, u_char).replace(r_char.upper(), u_char.upper())

        # 3. Природне озвучення чисел
        if HAS_NUM2WORDS:
            def replace_with_words(match):
                try: return " " + num2words(int(match.group(0)), lang='uk') + " "
                except: return match.group(0)
            processed = re.sub(r'\d+', replace_with_words, processed)

        # 4. Базова чистка
        processed = processed.lower()
        processed = re.sub(r'[^а-яіїєґ\s.,!?]', ' ', processed)
        processed = re.sub(r'\s+', ' ', processed).strip()
        return processed

    def _load_voice(self):
        if HAS_PIPER_LIB and self._voice is None:
            try:
                self._voice = PiperVoice.load(self.model_path, config_path=self.config_path)
                logger.info("Piper model loaded successfully.")
            except Exception as e:
                logger.error(f"Failed to load Piper library: {e}")

    async def synthesize(self, text: str) -> np.ndarray:
        if not text.strip(): return np.array([], dtype=np.int16)
        clean_text = self._preprocess_text(text)
        if not clean_text: return np.array([], dtype=np.int16)

        if HAS_PIPER_LIB:
            try:
                if self._voice is None: await asyncio.to_thread(self._load_voice)
                if self._voice:
                    def get_audio():
                        audio_buffer = []
                        for chunk in self._voice.synthesize(clean_text):
                            if hasattr(chunk, 'audio_int16_array'): audio_buffer.append(chunk.audio_int16_array)
                            elif hasattr(chunk, 'audio'): audio_buffer.append(np.frombuffer(chunk.audio, dtype=np.int16))
                            else: audio_buffer.append(np.frombuffer(bytes(chunk), dtype=np.int16))
                        if not audio_buffer: return np.array([], dtype=np.int16)
                        audio_data = np.concatenate(audio_buffer)
                        silence = np.zeros(int(settings.audio.sample_rate * 0.25), dtype=np.int16)
                        return np.concatenate([audio_data, silence])
                    audio_data = await asyncio.get_event_loop().run_in_executor(None, get_audio)
                    if audio_data is not None:
                        monitor.mark_first_audio()
                        return audio_data
            except Exception as e:
                logger.error(f"Library synthesis failed: {e}")

        return await self._synthesize_cli(clean_text)

    async def _synthesize_cli(self, clean_text: str) -> np.ndarray:
        cmd = [self.piper_exe, "--model", self.model_path, "--config", self.config_path, "--output_raw"]
        try:
            process = await asyncio.create_subprocess_exec(*cmd, stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
            stdout, stderr = await process.communicate(input=clean_text.encode("utf-8"))
            audio_data = np.frombuffer(stdout, dtype=np.int16)
            silence = np.zeros(int(settings.audio.sample_rate * 0.25), dtype=np.int16)
            audio_data = np.concatenate([audio_data, silence])
            monitor.mark_first_audio()
            return audio_data
        except: return np.array([], dtype=np.int16)

    async def synthesize_stream(self, text: str) -> AsyncGenerator[np.ndarray, None]:
        audio = await self.synthesize(text)
        if len(audio) > 0: yield audio

    def stop(self): self._is_stopped = True
    async def health_check(self) -> bool: return os.path.exists(self.model_path)
