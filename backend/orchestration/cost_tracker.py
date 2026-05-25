from dataclasses import dataclass, field
from typing import List


@dataclass
class CostEntry:
    model: str
    input_tokens: int
    output_tokens: int
    cost_usd: float


class CostTracker:
    def __init__(self):
        self.entries: List[CostEntry] = []

    def record(self, model: str, input_tokens: int, output_tokens: int):
        from backend.safety.audit_logger import PRICING
        rates = PRICING.get(model, {"input": 3.50, "output": 10.50})
        cost = (input_tokens * rates["input"] + output_tokens * rates["output"]) / 1_000_000
        self.entries.append(CostEntry(model, input_tokens, output_tokens, cost))

    def total_cost(self) -> float:
        return sum(e.cost_usd for e in self.entries)

    def summary(self) -> dict:
        return {
            "total_cost_usd": self.total_cost(),
            "total_input_tokens": sum(e.input_tokens for e in self.entries),
            "total_output_tokens": sum(e.output_tokens for e in self.entries),
            "calls": len(self.entries),
        }
