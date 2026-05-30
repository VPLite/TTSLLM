import json
import aiohttp
import re
from typing import AsyncGenerator, List, Dict
from config.settings import settings
from utils.logger import setup_logger
from metrics.performance_monitor import monitor

logger = setup_logger("LLMClient")

class OllamaClient:
    def __init__(self, base_url: str = settings.llm.base_url, model: str = settings.llm.model_name):
        self.base_url = base_url
        self.model = model
        self._update_urls()
        # Регулярний вираз для виявлення китайських/японських/корейських ієрогліфів
        self.cjk_pattern = re.compile(r'[\u4e00-\u9fff\u3040-\u309f\uac00-\ud7af]')

    def update_url(self, new_url: str):
        """Динамічне оновлення адреси сервера"""
        self.base_url = new_url
        self._update_urls()
        logger.info(f"Ollama base URL updated to: {self.base_url}")

    def _update_urls(self):
        self.generate_url = f"{self.base_url}/api/chat"

    async def generate_chat_stream(self, messages: List[Dict[str, str]]) -> AsyncGenerator[str, None]:
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": True,
            "options": {
                "temperature": 0.1,
                "num_predict": 128,
                "top_p": 0.9,
                "repeat_penalty": 1.2
            }
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(self.generate_url, json=payload) as response:
                    if response.status != 200:
                        logger.error(f"Ollama error {response.status}")
                        return

                    first_token = True
                    async for line in response.content:
                        if line:
                            chunk = json.loads(line.decode("utf-8"))
                            if "message" in chunk and "content" in chunk["message"]:
                                content = chunk["message"]["content"]
                                
                                # ФІЛЬТР КИТАЙСЬКОЇ МОВИ
                                if self.cjk_pattern.search(content):
                                    continue
                                    
                                if first_token:
                                    monitor.mark_first_token()
                                    first_token = False
                                yield content
                            if chunk.get("done"): break
        except Exception as e:
            logger.error(f"Ollama connection error at {self.generate_url}: {e}")

    async def health_check(self) -> bool:
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f"{self.base_url}/api/tags") as response:
                    return response.status == 200
        except: return False
