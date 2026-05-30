import asyncio
import numpy as np
import sounddevice as sd
from audio.queue_manager import AudioQueueManager
from config.settings import settings
from utils.logger import setup_logger

logger = setup_logger("AudioPlayer")

class AudioPlayer:
    def __init__(self, queue_manager: AudioQueueManager):
        self.queue_manager = queue_manager
        self.sample_rate = settings.audio.sample_rate
        self.channels = settings.audio.channels
        self._is_running = False
        self._stream = None
        self._current_chunk = None
        self._chunk_pos = 0

    def _audio_callback(self, outdata, frames, time, status):
        """Колбек для плавного відтворення TTS"""
        if status:
            logger.warning(f"Audio status: {status}")
        
        outdata.fill(0)
        
        filled = 0
        while filled < frames:
            if self._current_chunk is None or self._chunk_pos >= len(self._current_chunk):
                try:
                    self._current_chunk = self.queue_manager.queue.get_nowait()
                    self._chunk_pos = 0
                    if self._current_chunk.dtype == np.int16:
                        self._current_chunk = self._current_chunk.astype(np.float32) / 32768.0
                except:
                    self._current_chunk = None
                    break
            
            remaining = len(self._current_chunk) - self._chunk_pos
            take = min(remaining, frames - filled)
            
            for c in range(self.channels):
                outdata[filled : filled + take, c] = self._current_chunk[self._chunk_pos : self._chunk_pos + take]
            
            self._chunk_pos += take
            filled += take

    async def start(self):
        if self._is_running: return
        self._is_running = True
        logger.info("Audio player started.")
        try:
            self._stream = sd.OutputStream(
                samplerate=self.sample_rate,
                channels=self.channels,
                dtype='float32',
                callback=self._audio_callback,
                blocksize=1024
            )
            with self._stream:
                while self._is_running:
                    await asyncio.sleep(0.1)
        except Exception as e:
            logger.error(f"Audio player error: {e}")
        finally:
            self._is_running = False
            if self._stream:
                try: self._stream.close()
                except: pass
            logger.info("Audio player stopped.")

    def stop(self):
        self._is_running = False
