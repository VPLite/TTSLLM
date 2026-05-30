import asyncio
import numpy as np
from typing import Optional
from utils.logger import setup_logger

logger = setup_logger("AudioQueue")

class AudioQueueManager:
    def __init__(self):
        self.queue: asyncio.Queue[np.ndarray] = asyncio.Queue()
        self._is_playing = False

    async def put(self, audio_chunk: np.ndarray):
        await self.queue.put(audio_chunk)
        logger.debug(f"Added chunk to audio queue. Size: {self.queue.qsize()}")

    async def get(self) -> np.ndarray:
        return await self.queue.get()

    def clear(self):
        while not self.queue.empty():
            try:
                self.queue.get_nowait()
            except asyncio.QueueEmpty:
                break
        logger.info("Audio queue cleared.")

    @property
    def size(self) -> int:
        return self.queue.qsize()
