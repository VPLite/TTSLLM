import asyncio
from typing import Dict, List, Callable, Any
from utils.logger import setup_logger

logger = setup_logger("EventBus")

class EventBus:
    def __init__(self):
        self._listeners: Dict[str, List[Callable]] = {}

    def subscribe(self, event_type: str, callback: Callable):
        if event_type not in self._listeners:
            self._listeners[event_type] = []
        self._listeners[event_type].append(callback)
        logger.debug(f"Subscribed to {event_type}")

    async def emit(self, event_type: str, data: Any = None):
        if event_type in self._listeners:
            tasks = [
                asyncio.create_task(callback(data)) if asyncio.iscoroutinefunction(callback)
                else asyncio.to_thread(callback, data)
                for callback in self._listeners[event_type]
            ]
            if tasks:
                await asyncio.gather(*tasks)
        logger.debug(f"Emitted {event_type}")

event_bus = EventBus()
