import google.generativeai as genai
import asyncio
import time
from typing import List
from backend.config import settings
import structlog

logger = structlog.get_logger()

genai.configure(api_key=settings.GOOGLE_API_KEY)


class GeminiEmbedder:
    """
    Generates embeddings using Gemini text-embedding-004.
    768 dimensions, optimized for semantic search.
    """
    MODEL = "models/text-embedding-004"
    BATCH_SIZE = 20

    async def embed_text(self, text: str) -> List[float]:
        start = time.perf_counter()
        result = await asyncio.to_thread(
            genai.embed_content,
            model=self.MODEL,
            content=text,
            task_type="retrieval_document",
        )
        latency_ms = round((time.perf_counter() - start) * 1000)
        logger.info("Embedding generated", model=self.MODEL,
                    text_length=len(text), latency_ms=latency_ms)
        return result["embedding"]

    async def embed_query(self, query: str) -> List[float]:
        """Separate task_type for queries — improves retrieval quality."""
        result = await asyncio.to_thread(
            genai.embed_content,
            model=self.MODEL,
            content=query,
            task_type="retrieval_query",
        )
        return result["embedding"]

    async def embed_batch(self, texts: List[str]) -> List[List[float]]:
        embeddings = []
        for i in range(0, len(texts), self.BATCH_SIZE):
            batch = texts[i : i + self.BATCH_SIZE]
            batch_results = await asyncio.gather(*[self.embed_text(t) for t in batch])
            embeddings.extend(batch_results)
        return embeddings
