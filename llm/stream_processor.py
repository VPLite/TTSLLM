from typing import AsyncGenerator, List, Dict
from llm.client import OllamaClient
from utils.logger import setup_logger

logger = setup_logger("StreamProcessor")

class StreamProcessor:
    def __init__(self, client: OllamaClient):
        self.client = client
        self._is_cancelled = False

    async def process_stream(self, messages: List[Dict[str, str]]) -> AsyncGenerator[str, None]:
        self._is_cancelled = False
        logger.debug("Starting stream processing...")
        
        async for token in self.client.generate_chat_stream(messages):
            if self._is_cancelled:
                logger.info("Stream processing cancelled by user.")
                break
            yield token

    def cancel(self):
        self._is_cancelled = True
        logger.debug("Cancellation flag set.")
