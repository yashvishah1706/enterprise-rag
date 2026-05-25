from pypdf import PdfReader
from typing import List
import structlog

logger = structlog.get_logger()


class PDFLoader:
    CHUNK_SIZE = 800
    CHUNK_OVERLAP = 150

    def load(self, file_path: str) -> List[dict]:
        reader = PdfReader(file_path)
        full_text = "".join(page.extract_text() + "\n" for page in reader.pages)
        chunks = self._chunk_text(full_text)
        logger.info("PDF loaded", path=file_path, chunks=len(chunks))
        return chunks

    def _chunk_text(self, text: str) -> List[dict]:
        chunks, start, idx = [], 0, 0
        while start < len(text):
            end = start + self.CHUNK_SIZE
            chunks.append({
                "content": text[start:end],
                "chunk_index": idx,
                "metadata": {"start_char": start, "end_char": end},
            })
            start += self.CHUNK_SIZE - self.CHUNK_OVERLAP
            idx += 1
        return chunks
