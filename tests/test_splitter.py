import asyncio
from pipeline.sentence_splitter import SentenceSplitter

async def test_splitter():
    splitter = SentenceSplitter()
    
    async def mock_stream():
        chunks = ["Hello", " world.", " How ", "are you?", "\nI am fine.", " And", " you?"]
        for chunk in chunks:
            yield chunk
            await asyncio.sleep(0.1)

    print("Starting splitter test...")
    async for sentence in splitter.split_stream(mock_stream()):
        print(f"Detected sentence: '{sentence}'")

if __name__ == "__main__":
    asyncio.run(test_splitter())
