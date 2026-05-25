import asyncpg
from pgvector.asyncpg import register_vector
from backend.config import settings
import structlog

logger = structlog.get_logger()

_pool = None


async def get_pool():
    global _pool
    if _pool is None:
        _pool = await asyncpg.create_pool(
            host=settings.ALLOYDB_HOST,
            port=settings.ALLOYDB_PORT,
            database=settings.ALLOYDB_DB,
            user=settings.ALLOYDB_USER,
            password=settings.ALLOYDB_PASSWORD,
            min_size=5,
            max_size=20,
            init=register_vector,
        )
        logger.info("AlloyDB pool created")
    return _pool


async def execute_query(query: str, *args):
    pool = await get_pool()
    async with pool.acquire() as conn:
        return await conn.fetch(query, *args)
