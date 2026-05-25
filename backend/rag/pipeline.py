import time
from backend.rag.retriever import VectorRetriever
from backend.safety.injection_detector import InjectionDetector
from backend.safety.permission_guard import PermissionGuard
from backend.safety.audit_logger import AuditLogger
from backend.orchestration.llm_router import LLMRouter
from backend.orchestration.trace_collector import TraceCollector
import structlog

logger = structlog.get_logger()


class RAGPipeline:
    def __init__(self):
        self.retriever = VectorRetriever()
        self.detector = InjectionDetector()
        self.guard = PermissionGuard()
        self.auditor = AuditLogger()
        self.router = LLMRouter()
        self.tracer = TraceCollector()

    async def query(self, question: str, user_id: str = "anonymous") -> dict:
        pipeline_start = time.perf_counter()
        trace = self.tracer.new_trace(question)

        # ── Step 1: Safety Check ──────────────────────────────────────────
        trace.step("safety_check", "running")
        is_injection, flags, confidence = self.detector.detect(question)

        if is_injection:
            trace.step("safety_check", "blocked",
                       {"flags": flags, "confidence": confidence})
            await self.auditor.log_query(
                query=question, answer="BLOCKED",
                model="none", input_tokens=0, output_tokens=0,
                latency_ms=0, safety_passed=False,
                safety_flags=flags, trace=trace.export(),
                user_id=user_id,
            )
            return {
                "answer": "This query was blocked by the safety layer.",
                "blocked": True,
                "flags": flags,
                "trace": trace.export(),
            }
        trace.step("safety_check", "passed")

        # ── Step 2: Permission Check ──────────────────────────────────────
        trace.step("permission_check", "running")
        allowed_ids = await self.guard.get_allowed_document_ids(user_id)
        trace.step("permission_check", "passed", {
            "allowed_scope": "all" if allowed_ids is None else len(allowed_ids)
        })

        # ── Step 3: Vector Retrieval ──────────────────────────────────────
        trace.step("retrieval", "running")
        retrieval_result = await self.retriever.retrieve(
            question, top_k=5, allowed_doc_ids=allowed_ids
        )
        chunks = retrieval_result["chunks"]
        trace.step("retrieval", "completed", {
            "chunks_found": len(chunks),
            "latency_ms": retrieval_result["retrieval_latency_ms"],
        })

        # ── Step 4: Build Prompt ──────────────────────────────────────────
        context = "\n\n".join([
            f"[Source: {c['source_type']} — {c['source_uri']}]\n{c['content']}"
            for c in chunks
        ])
        prompt = f"""You are an enterprise knowledge assistant. Answer the question \
using ONLY the provided context. If the answer is not in the context, say so clearly.

Context:
{context}

Question: {question}

Answer:"""

        # ── Step 5: LLM Generation ────────────────────────────────────────
        trace.step("llm_generation", "running")
        llm_result = await self.router.generate(
            prompt=prompt,
            model_key="gemini-flash",
            context_length=len(context),
        )
        trace.step("llm_generation", "completed", {
            "model": llm_result["model"],
            "latency_ms": llm_result["latency_ms"],
            "tokens": llm_result["input_tokens"] + llm_result["output_tokens"],
        })

        # ── Step 6: Audit Log ─────────────────────────────────────────────
        total_latency = round((time.perf_counter() - pipeline_start) * 1000)
        await self.auditor.log_query(
            query=question,
            answer=llm_result["text"],
            model=llm_result["model"],
            input_tokens=llm_result["input_tokens"],
            output_tokens=llm_result["output_tokens"],
            latency_ms=total_latency,
            safety_passed=True,
            safety_flags=[],
            trace=trace.export(),
            user_id=user_id,
        )

        return {
            "answer": llm_result["text"],
            "sources": [
                {"uri": c["source_uri"], "type": c["source_type"]}
                for c in chunks
            ],
            "model": llm_result["model"],
            "latency_ms": total_latency,
            "retrieval_latency_ms": retrieval_result["retrieval_latency_ms"],
            "blocked": False,
            "trace": trace.export(),
        }
