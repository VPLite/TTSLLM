import re
from typing import AsyncGenerator, List
from utils.logger import setup_logger
from metrics.performance_monitor import monitor

logger = setup_logger("SentenceSplitter")

class SentenceSplitter:
    def __init__(self):
        # Regex to match sentence endings: . ! ? or newline
        # We use a positive lookbehind to keep the delimiter with the sentence
        self.split_pattern = re.compile(r'(?<=[.!?\n])\s+')
        self.buffer = ""

    async def split_stream(self, token_stream: AsyncGenerator[str, None]) -> AsyncGenerator[str, None]:
        self.buffer = ""
        first_sentence = True
        
        async for token in token_stream:
            self.buffer += token
            
            # Check if we have a complete sentence in the buffer
            # We look for . ! ? followed by space or end of string, or a newline
            sentences = self._extract_sentences()
            
            for sentence in sentences:
                clean_sentence = sentence.strip()
                if clean_sentence:
                    if first_sentence:
                        monitor.mark_first_sentence()
                        first_sentence = False
                    yield clean_sentence

        # Yield any remaining text in the buffer
        remaining = self.buffer.strip()
        if remaining:
            yield remaining
        self.buffer = ""

    def _extract_sentences(self) -> List[str]:
        # Simple splitting logic: look for end markers
        # We find all matches of ends and split
        
        extracted = []
        # Pattern matches: . ! ? followed by whitespace OR \n
        # This is tricky because "Mr." or "1.5" shouldn't split
        # For simplicity and low latency, we follow the MANDATORY RULES:
        # Immediately emit sentence when detecting: . ! ? newline
        
        # Find positions of delimiters
        last_pos = 0
        for i, char in enumerate(self.buffer):
            if char in ".!?\n":
                # Check if it's a decimal point (digit before and after)
                if char == "." and i > 0 and i < len(self.buffer) - 1:
                    if self.buffer[i-1].isdigit() and self.buffer[i+1].isdigit():
                        continue
                
                sentence = self.buffer[last_pos:i+1]
                extracted.append(sentence)
                last_pos = i + 1
        
        # Update buffer to keep only the trailing incomplete part
        self.buffer = self.buffer[last_pos:]
        return extracted
