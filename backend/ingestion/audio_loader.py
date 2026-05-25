import asyncio
from typing import List
import structlog

logger = structlog.get_logger()


class AudioLoader:
    """Transcribes audio files using OpenAI Whisper and chunks the transcript."""

    def __init__(self, model_size: str = "base"):
        # Lazy load — whisper + torch are heavy
        self._model = None
        self._model_size = model_size

    def _get_model(self):
        if self._model is None:
            import whisper
            self._model = whisper.load_model(self._model_size)
        return self._model

    async def load(self, file_path: str) -> List[dict]:
        model = self._get_model()
        result = await asyncio.to_thread(model.transcribe, file_path)
        text: str = result["text"]

        chunks = []
        for i in range(0, len(text), 800):
            chunks.append({
                "content": text[i : i + 800],
                "chunk_index": i // 800,
                "metadata": {"source": "audio_transcription"},
            })

        logger.info("Audio transcribed", path=file_path, chunks=len(chunks))
        return chunks
