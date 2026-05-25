import aiohttp
from bs4 import BeautifulSoup
from typing import List
import structlog

logger = structlog.get_logger()


class URLLoader:
    CHUNK_SIZE = 800
    CHUNK_OVERLAP = 150

    async def load(self, url: str) -> List[dict]:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                url, timeout=aiohttp.ClientTimeout(total=10)
            ) as resp:
                html = await resp.text()

        soup = BeautifulSoup(html, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()

        text = soup.get_text(separator="\n", strip=True)
        chunks = self._chunk(text)
        logger.info("URL loaded", url=url, chunks=len(chunks))
        return chunks

    def _chunk(self, text: str) -> List[dict]:
        chunks, start, idx = [], 0, 0
        while start < len(text):
            end = start + self.CHUNK_SIZE
            chunks.append({
                "content": text[start:end],
                "chunk_index": idx,
                "metadata": {},
            })
            start += self.CHUNK_SIZE - self.CHUNK_OVERLAP
            idx += 1
        return chunks
