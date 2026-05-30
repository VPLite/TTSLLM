import asyncio
import uvicorn
import os
import sys
import numpy as np

# ДОДАЄМО ШЛЯХ ДО DLL
project_root = r"D:\minebotgit\TTSLLM"
dll_path = os.path.join(project_root, "libs")
if sys.platform == 'win32':
    if hasattr(os, "add_dll_directory"):
        try: os.add_dll_directory(dll_path)
        except Exception: pass
    os.environ["PATH"] = dll_path + os.pathsep + os.environ["PATH"]

from web.server import app, state
from stt.engine import STTEngine
from audio.recorder import AudioRecorder
from llm.client import OllamaClient
from llm.stream_processor import StreamProcessor
from tts.piper_engine import PiperEngine
from audio.queue_manager import AudioQueueManager
from audio.player import AudioPlayer
from memory.conversation_memory import ConversationMemory
from pipeline.speech_pipeline import SpeechPipeline
from utils.logger import setup_logger

logger = setup_logger("Main")

async def run_pipeline():
    try:
        stt_engine = STTEngine(model_size="small")
        recorder = AudioRecorder()
        
        llm_client = OllamaClient(base_url=state.ollama_url)
        llm_processor = StreamProcessor(llm_client)
        tts_engine = PiperEngine()
        audio_queue = AudioQueueManager()
        audio_player = AudioPlayer(audio_queue)
        memory = ConversationMemory()
        
        pipeline = SpeechPipeline(llm_processor, tts_engine, audio_queue, memory)
        state.pipeline = pipeline
        state.memory = memory
        
        async def on_voice_start():
            if pipeline._is_processing or audio_player._is_running:
                logger.info("Barge-in: Interrupting assistant...")
                pipeline.cancel()
                audio_queue.clear()

        recorder.on_voice_start = on_voice_start
        
        async def volume_callback(value):
            await state.broadcast({"type": "volume", "value": value})
        recorder.on_volume_callback = volume_callback
        
        async def player_task():
            await audio_player.start()
        asyncio.create_task(player_task())
        
        logger.info("All components initialized. System READY.")

        while True:
            try:
                if state.mode == "push-to-talk":
                    if state.is_recording:
                        audio_queue.clear()
                        recorder.start_recording(device_id=state.device_id)
                        while state.is_recording: await asyncio.sleep(0.05)
                        audio_data = recorder.stop_recording()
                        if audio_data is not None and len(audio_data) > 4800:
                            text = await stt_engine.transcribe(audio_data)
                            if text:
                                await state.broadcast({"type": "transcription", "text": text})
                                await state.broadcast({"type": "message", "role": "user", "content": text})
                                await pipeline.run(text)
                                h = memory.get_history()
                                if h and h[-1]["role"] == "assistant":
                                    await state.broadcast({"type": "message", "role": "assistant", "content": h[-1]["content"]})
                    else: await asyncio.sleep(0.1)

                elif state.mode == "voice-activation":
                    audio_data = await recorder.listen_for_voice(threshold=state.threshold, device_id=state.device_id)
                    if audio_data is not None and len(audio_data) > 4800:
                        text = await stt_engine.transcribe(audio_data)
                        if text:
                            await state.broadcast({"type": "message", "role": "user", "content": text})
                            await pipeline.run(text)
                            h = memory.get_history()
                            if h and h[-1]["role"] == "assistant":
                                await state.broadcast({"type": "message", "role": "assistant", "content": h[-1]["content"]})
                    await asyncio.sleep(0.1)
            except Exception as e:
                logger.error(f"Loop error: {e}")
                await asyncio.sleep(1)
    except Exception as e:
        logger.critical(f"FATAL: {e}")

async def main():
    asyncio.create_task(run_pipeline())
    config = uvicorn.Config(app, host="0.0.0.0", port=8000, log_level="warning")
    server = uvicorn.Server(config)
    await server.serve()

if __name__ == "__main__":
    try: asyncio.run(main())
    except KeyboardInterrupt: pass
