import time
from typing import List, Optional
from backend.db.alloydb import execute_query
from backend.rag.embedder import GeminiEmbedder
import structlog

logger = structlog.get_logger()


class VectorRetriever:
    def __init__(self):
        self.embedder = GeminiEmbedder()

    async def retrieve(
        self,
        query: str,
        top_k: int = 5,
        allowed_doc_ids: Optional[List[str]] = None,
    ) -> dict:
        start = time.perf_counter()
        query_embedding = await self.embedder.embed_query(query)

        filter_clause = ""
        filter_args: list = [query_embedding, top_k]
        if allowed_doc_ids is not None:
            filter_clause = "AND c.document_id = ANY($3)"
            filter_args.append(allowed_doc_ids)

        rows = await execute_query(
            f"""
            SELECT
                c.id,
                c.content,
                c.metadata,
                d.source_type,
                d.source_uri,
                d.title,
                1 - (c.embedding <=> $1::vector) AS similarity
            FROM chunks c
            JOIN documents d ON c.document_id = d.id
            WHERE 1=1 {filter_clause}
            ORDER BY c.embedding <=> $1::vector
            LIMIT $2
            """,
            *filter_args,
        )

        latency_ms = round((time.perf_counter() - start) * 1000)
        logger.info("Vector retrieval complete",
                    query_preview=query[:50],
                    results=len(rows),
                    latency_ms=latency_ms)

        return {
            "chunks": [dict(r) for r in rows],
            "retrieval_latency_ms": latency_ms,
        }
