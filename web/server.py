from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from utils.logger import setup_logger
import json
import asyncio
import sounddevice as sd
import os

logger = setup_logger("WebServer")

app = FastAPI()
if not os.path.exists("web/static"):
    os.makedirs("web/static", exist_ok=True)

app.mount("/static", StaticFiles(directory="web/static"), name="static")
templates = Jinja2Templates(directory="web/templates")

SETTINGS_FILE = "config/web_settings.json"

class WebState:
    def __init__(self):
        self.mode = "push-to-talk"
        self.is_recording = False
        self.device_id = None
        self.threshold = 0.005
        self.pipeline = None
        self.memory = None 
        self.active_connections = []
        
        self.tts_enabled = True
        self.ollama_url = "http://localhost:11434"
        self.ollama_history = []
        self._load_settings()

    def _load_settings(self):
        if os.path.exists(SETTINGS_FILE):
            try:
                with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.ollama_url = data.get("ollama_url", "http://localhost:11434")
                    self.ollama_history = data.get("ollama_history", [])
                    self.tts_enabled = data.get("tts_enabled", True)
            except Exception as e:
                logger.error(f"Error loading web settings: {e}")

    def _save_settings(self):
        try:
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump({
                    "ollama_url": self.ollama_url,
                    "ollama_history": self.ollama_history,
                    "tts_enabled": self.tts_enabled
                }, f)
        except Exception as e:
            logger.error(f"Error saving web settings: {e}")

    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try: await connection.send_text(json.dumps(message))
            except: continue

state = WebState()

@app.get("/")
async def get(request: Request):
    devices = []
    try:
        for i, dev in enumerate(sd.query_devices()):
            if dev['max_input_channels'] > 0:
                devices.append({"id": i, "name": dev['name']})
    except: pass
    
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "devices": devices, 
            "ollama_url": state.ollama_url,
            "ollama_history": state.ollama_history,
            "tts_enabled": state.tts_enabled
        }
    )

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    state.active_connections.append(websocket)
    logger.info("New WebSocket connection")
    try:
        while True:
            data = await websocket.receive_text()
            msg = json.loads(data)
            
            if msg["type"] == "set_mode":
                state.mode = msg["value"]
            elif msg["type"] == "set_device":
                state.device_id = int(msg["value"]) if msg["value"] != "default" else None
                logger.info(f"Input device set to: {state.device_id}")
            elif msg["type"] == "set_threshold":
                state.threshold = float(msg["value"])
            elif msg["type"] == "start_record":
                state.is_recording = True
            elif msg["type"] == "stop_record":
                state.is_recording = False
            elif msg["type"] == "set_tts":
                state.tts_enabled = bool(msg["value"])
                state._save_settings()
            elif msg["type"] == "set_url":
                url = msg["value"].strip()
                if url:
                    state.ollama_url = url
                    if url not in state.ollama_history: state.ollama_history.append(url)
                    state._save_settings()
                    if state.pipeline: state.pipeline.llm_processor.client.update_url(url)
            elif msg["type"] == "delete_url":
                url = msg["value"]
                if url in state.ollama_history:
                    state.ollama_history.remove(url)
                    state._save_settings()
            elif msg["type"] == "text_message":
                if state.pipeline:
                    async def process_text():
                        await state.pipeline.run(msg["value"])
                        h = state.memory.get_history()
                        if h and h[-1]["role"] == "assistant":
                            await state.broadcast({"type": "message", "role": "assistant", "content": h[-1]["content"]})
                    asyncio.create_task(process_text())

    except WebSocketDisconnect:
        if websocket in state.active_connections:
            state.active_connections.remove(websocket)
    except Exception as e:
        logger.error(f"WebSocket Error: {e}")
        if websocket in state.active_connections:
            state.active_connections.remove(websocket)
