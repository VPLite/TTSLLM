import time
from dataclasses import dataclass, field
from typing import Dict, Optional
from utils.logger import setup_logger

logger = setup_logger("Metrics")

@dataclass
class LatencyMetrics:
    request_start_time: float = 0.0
    first_token_time: Optional[float] = None
    first_sentence_time: Optional[float] = None
    first_audio_time: Optional[float] = None
    playback_start_time: Optional[float] = None

    def reset(self):
        self.request_start_time = time.perf_counter()
        self.first_token_time = None
        self.first_sentence_time = None
        self.first_audio_time = None
        self.playback_start_time = None

    @property
    def first_token_latency(self) -> float:
        return (self.first_token_time - self.request_start_time) if self.first_token_time else 0.0

    @property
    def first_sentence_latency(self) -> float:
        return (self.first_sentence_time - self.request_start_time) if self.first_sentence_time else 0.0

    @property
    def first_audio_latency(self) -> float:
        return (self.first_audio_time - self.request_start_time) if self.first_audio_time else 0.0

    @property
    def playback_start_latency(self) -> float:
        return (self.playback_start_time - self.request_start_time) if self.playback_start_time else 0.0

class PerformanceMonitor:
    def __init__(self):
        self.current_metrics = LatencyMetrics()
        self.history: Dict[str, float] = {}

    def start_request(self):
        self.current_metrics.reset()
        logger.debug("Request started, timer reset.")

    def mark_first_token(self):
        if self.current_metrics.first_token_time is None:
            self.current_metrics.first_token_time = time.perf_counter()
            logger.info(f"First token latency: {self.current_metrics.first_token_latency:.3f}s")

    def mark_first_sentence(self):
        if self.current_metrics.first_sentence_time is None:
            self.current_metrics.first_sentence_time = time.perf_counter()
            logger.info(f"First sentence latency: {self.current_metrics.first_sentence_latency:.3f}s")

    def mark_first_audio(self):
        if self.current_metrics.first_audio_time is None:
            self.current_metrics.first_audio_time = time.perf_counter()
            logger.info(f"First audio latency: {self.current_metrics.first_audio_latency:.3f}s")

    def mark_playback_start(self):
        if self.current_metrics.playback_start_time is None:
            self.current_metrics.playback_start_time = time.perf_counter()
            logger.info(f"Playback start latency: {self.current_metrics.playback_start_latency:.3f}s")

monitor = PerformanceMonitor()
