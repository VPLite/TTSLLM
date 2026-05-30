from dataclasses import dataclass
from typing import List, Dict
from config.settings import settings
from utils.logger import setup_logger
from datetime import datetime

logger = setup_logger("Memory")

@dataclass
class Message:
    role: str
    content: str

class ConversationMemory:
    def __init__(self, max_messages: int = 10):
        self.messages: List[Message] = []
        self.max_messages = max_messages

    def add_message(self, role: str, content: str):
        self.messages.append(Message(role=role, content=content))
        self._trim()

    def get_history(self) -> List[Dict[str, str]]:
        now = datetime.now()
        current_time = now.strftime("%H:%M")
        
        # ЖОРСТКА ЗАБОРОНА КИТАЙСЬКОЇ МОВИ
        dynamic_system_prompt = (
            f"Ти — розумний локальний асистент. Зараз {current_time}.\n"
            f"ПРАВИЛА:\n"
            f"1. Відповідай ВИКЛЮЧНО українською мовою. \n"
            f"2. КАТЕГОРИЧНО ЗАБОРОНЕНО використовувати китайські ієрогліфи (CJK characters).\n"
            f"3. Будь лаконічним (1-2 речення). \n"
            f"4. Користувач може говорити суржиком — просто розумій його і відповідай по суті.\n"
            f"5. Якщо не знаєш відповіді — так і скажи."
        )

        history = [{"role": "system", "content": dynamic_system_prompt}]
        for m in self.messages:
            history.append({"role": m.role, "content": m.content})
        return history

    def _trim(self):
        if len(self.messages) > self.max_messages:
            self.messages = self.messages[-self.max_messages:]

    def clear(self):
        self.messages = []
