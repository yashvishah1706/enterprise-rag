import aiohttp
import json
from typing import List
import structlog

logger = structlog.get_logger()


class APILoader:
    """
    Fetches data from any external REST API endpoint and converts
    the JSON response into indexable text chunks.
    """

    async def load(
        self,
        url: str,
        headers: dict = None,
        jq_path: str = None,
    ) -> List[dict]:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                url,
                headers=headers or {},
                timeout=aiohttp.ClientTimeout(total=15),
            ) as resp:
                data = await resp.json()

        # Flatten JSON to text
        text = json.dumps(data, indent=2)
        chunks = []
        for i in range(0, len(text), 800):
            chunks.append({
                "content": text[i : i + 800],
                "chunk_index": i // 800,
                "metadata": {"api_url": url},
            })

        logger.info("API data ingested", url=url, chunks=len(chunks))
        return chunks
