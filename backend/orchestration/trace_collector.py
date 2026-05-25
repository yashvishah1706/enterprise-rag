import time
from datetime import datetime, timezone
from typing import Any


class Trace:
    def __init__(self, query: str):
        self.query = query
        self.steps: list = []
        self.start_time = time.perf_counter()

    def step(self, name: str, status: str, data: Any = None):
        self.steps.append({
            "name": name,
            "status": status,
            "data": data or {},
            "elapsed_ms": round((time.perf_counter() - self.start_time) * 1000),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })

    def export(self) -> dict:
        return {
            "query": self.query,
            "total_elapsed_ms": round(
                (time.perf_counter() - self.start_time) * 1000
            ),
            "steps": self.steps,
        }


class TraceCollector:
    def new_trace(self, query: str) -> Trace:
        return Trace(query)
