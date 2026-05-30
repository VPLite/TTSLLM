import asyncio
from typing import List, Dict
from llm.stream_processor import StreamProcessor
from pipeline.sentence_splitter import SentenceSplitter
from tts.engine import TTSEngine
from audio.queue_manager import AudioQueueManager
from memory.conversation_memory import ConversationMemory
from metrics.performance_monitor import monitor
from utils.logger import setup_logger
from web.server import state

logger = setup_logger("SpeechPipeline")

class SpeechPipeline:
    def __init__(
        self,
        llm_processor: StreamProcessor,
        tts_engine: TTSEngine,
        audio_queue: AudioQueueManager,
        memory: ConversationMemory
    ):
        self.llm_processor = llm_processor
        self.tts_engine = tts_engine
        self.audio_queue = audio_queue
        self.memory = memory
        self.sentence_splitter = SentenceSplitter()
        self._is_processing = False

    async def run(self, user_input: str):
        if self._is_processing:
            logger.warning("Pipeline is already processing a request.")
            return

        self._is_processing = True
        monitor.start_request()
        
        self.memory.add_message("user", user_input)
        history = self.memory.get_history()
        
        full_response = []
        
        try:
            token_stream = self.llm_processor.process_stream(history)
            sentence_stream = self.sentence_splitter.split_stream(token_stream)
            
            async for sentence in sentence_stream:
                if not self._is_processing: break
                logger.info(f"Processing sentence: {sentence}")
                full_response.append(sentence)
                
                # ВРАХОВУЄМО ПЕРЕМИКАЧ TTS
                if state.tts_enabled:
                    audio_chunk = await self.tts_engine.synthesize(sentence)
                    if len(audio_chunk) > 0 and self._is_processing:
                        await self.audio_queue.put(audio_chunk)
            
            assistant_content = " ".join(full_response)
            self.memory.add_message("assistant", assistant_content)
            
        except Exception as e:
            logger.error(f"Error in speech pipeline: {e}")
        finally:
            self._is_processing = False

    def cancel(self):
        self.llm_processor.cancel()
        self.audio_queue.clear()
        self.tts_engine.stop()
        self._is_processing = False
        logger.info("Pipeline cancelled.")
