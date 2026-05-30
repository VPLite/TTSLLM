from abc import ABC, abstractmethod
from typing import AsyncGenerator, Optional
import numpy as np

class TTSEngine(ABC):
    @abstractmethod
    async def synthesize(self, text: str) -> np.ndarray:
        """Synthesize text to audio (complete)"""
        pass

    @abstractmethod
    async def synthesize_stream(self, text: str) -> AsyncGenerator[np.ndarray, None]:
        """Synthesize text to audio stream (chunks)"""
        pass

    @abstractmethod
    def stop(self):
        """Stop current synthesis"""
        pass

    @abstractmethod
    async def health_check(self) -> bool:
        """Check if engine is ready"""
        pass
