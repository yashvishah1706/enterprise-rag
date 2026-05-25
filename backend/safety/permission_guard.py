from typing import Optional, List
from backend.db.alloydb import execute_query
import structlog

logger = structlog.get_logger()


class PermissionGuard:
    """Permission-scoped document access control."""

    async def get_allowed_document_ids(
        self, user_id: str
    ) -> Optional[List[str]]:
        """Returns None for full access, list of IDs for scoped access."""
        rows = await execute_query(
            """
            SELECT document_id, source_type
            FROM permissions
            WHERE user_id = $1 AND can_read = true
            """,
            user_id,
        )

        if not rows:
            return []

        for row in rows:
            if row["document_id"] is None and row["source_type"] is None:
                return None  # wildcard — full access

        return [str(row["document_id"]) for row in rows if row["document_id"]]

    async def grant_full_access(self, user_id: str):
        await execute_query(
            """
            INSERT INTO permissions (user_id, can_read, can_ingest)
            VALUES ($1, true, true)
            ON CONFLICT DO NOTHING
            """,
            user_id,
        )
