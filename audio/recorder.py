import asyncio
import numpy as np
import sounddevice as sd
from utils.logger import setup_logger
from typing import Callable, Optional
import time

logger = setup_logger("AudioRecorder")

class AudioRecorder:
    def __init__(self, sample_rate: int = 16000, chunk_size: int = 1024):
        self.sample_rate = sample_rate
        self.chunk_size = chunk_size
        self.recording = False
        self._audio_buffer = []
        self._stream = None
        self._last_rms = 0.0
        self.on_volume_callback: Optional[Callable] = None
        self.on_voice_start: Optional[Callable] = None
        self._loop = None
        self._voice_detected_in_session = False

    def start_recording(self, device_id: Optional[int] = None):
        if self.recording:
            return
        
        try:
            self._loop = asyncio.get_running_loop()
        except RuntimeError:
            self._loop = asyncio.get_event_loop()

        self.recording = True
        self._audio_buffer = []
        self._voice_detected_in_session = False
        
        try:
            self._stream = sd.InputStream(
                samplerate=self.sample_rate,
                channels=1,
                dtype='float32',
                callback=self._audio_callback,
                blocksize=self.chunk_size,
                device=device_id
            )
            self._stream.start()
            logger.info(f"Microphone opened: ID {device_id if device_id is not None else 'default'}")
        except Exception as e:
            logger.warning(f"Failed to open device {device_id}: {e}. Trying system default...")
            try:
                self._stream = sd.InputStream(
                    samplerate=self.sample_rate,
                    channels=1,
                    dtype='float32',
                    callback=self._audio_callback,
                    blocksize=self.chunk_size
                )
                self._stream.start()
                logger.info("Opened system default input device.")
            except Exception as e2:
                logger.error(f"Could not open ANY input device: {e2}")
                self.recording = False

    def stop_recording(self):
        if not self.recording:
            return None
        self.recording = False
        if self._stream:
            try:
                self._stream.stop()
                self._stream.close()
            except: pass
            self._stream = None
        
        if self._audio_buffer:
            full_audio = np.concatenate(self._audio_buffer).flatten()
            full_audio = full_audio - np.mean(full_audio)
            max_val = np.max(np.abs(full_audio))
            if max_val > 0.001:
                full_audio = full_audio / max_val * 0.9
            return full_audio
        return None

    def _audio_callback(self, indata, frames, time_info, status):
        if self.recording:
            data_copy = indata.copy().flatten()
            self._audio_buffer.append(data_copy)
            
            rms = float(np.sqrt(np.mean(data_copy**2)))
            self._last_rms = rms
            
            if self._loop:
                # Переривання
                if rms > 0.02 and not self._voice_detected_in_session:
                    self._voice_detected_in_session = True
                    if self.on_voice_start:
                        self._loop.call_soon_threadsafe(
                            lambda: asyncio.create_task(self.on_voice_start())
                        )

                # Рівень гучності
                if self.on_volume_callback:
                    self._loop.call_soon_threadsafe(
                        lambda: asyncio.create_task(self.on_volume_callback(rms))
                    )

    async def listen_for_voice(self, threshold: float = 0.005, silence_duration: float = 0.6, device_id: Optional[int] = None):
        self.start_recording(device_id=device_id)
        if not self.recording: return None
        
        silence_start = None
        voice_detected = False
        
        while self.recording:
            await asyncio.sleep(0.05)
            if self._last_rms > threshold:
                voice_detected = True
                silence_start = None
            else:
                if voice_detected:
                    if silence_start is None:
                        silence_start = time.time()
                    elif time.time() - silence_start > silence_duration:
                        break
        
        return self.stop_recording()
