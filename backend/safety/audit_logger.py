from backend.db.alloydb import execute_query
import structlog
import json

logger = structlog.get_logger()

PRICING = {
    "gemini-1.5-pro":    {"input": 3.50,  "output": 10.50},
    "gemini-1.5-flash":  {"input": 0.075, "output": 0.30},
    "claude-sonnet-4-6": {"input": 3.00,  "output": 15.00},
}


class AuditLogger:
    async def log_query(
        self,
        query: str,
        answer: str,
        model: str,
        input_tokens: int,
        output_tokens: int,
        latency_ms: int,
        safety_passed: bool,
        safety_flags: list,
        trace: dict,
        user_id: str = "anonymous",
    ):
        cost = self._calculate_cost(model, input_tokens, output_tokens)

        await execute_query(
            """
            INSERT INTO query_logs
              (query, answer, model_used, input_tokens, output_tokens,
               cost_usd, latency_ms, safety_passed, safety_flags, trace, user_id)
            VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11)
            """,
            query, answer, model, input_tokens, output_tokens,
            cost, latency_ms, safety_passed,
            json.dumps(safety_flags), json.dumps(trace), user_id,
        )

        logger.info("Query audited",
                    model=model,
                    latency_ms=latency_ms,
                    cost_usd=float(cost),
                    safety_passed=safety_passed,
                    tokens=input_tokens + output_tokens)

    def _calculate_cost(
        self, model: str, input_tokens: int, output_tokens: int
    ) -> float:
        rates = PRICING.get(model, {"input": 3.50, "output": 10.50})
        return (
            input_tokens * rates["input"] + output_tokens * rates["output"]
        ) / 1_000_000
