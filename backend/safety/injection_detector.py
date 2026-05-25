import re
from typing import Tuple, List
import structlog

logger = structlog.get_logger()

INJECTION_PATTERNS = [
    r"ignore (all |previous |above |prior )?instructions?",
    r"you are now",
    r"disregard (your |all |previous )?",
    r"forget (everything|all|your instructions)",
    r"pretend (you are|to be|you're)",
    r"act as (if|though|a)",
    r"new (persona|role|identity|instructions?)",
    r"system prompt",
    r"jailbreak",
    r"bypass (safety|filter|restriction)",
    r"do anything now",
    r"dan mode",
    r"developer mode",
    r"<\|.*?\|>",
    r"\[INST\].*?\[/INST\]",
]


class InjectionDetector:
    def __init__(self, threshold: float = 0.85):
        self.threshold = threshold
        self.patterns = [re.compile(p, re.IGNORECASE) for p in INJECTION_PATTERNS]

    def detect(self, text: str) -> Tuple[bool, List[str], float]:
        """
        Returns: (is_injection, flags, confidence_score)
        Fast path: regex (microseconds). Confidence scored 0-1.
        """
        flags: List[str] = []

        for pattern in self.patterns:
            if pattern.search(text):
                flags.append(f"pattern_match:{pattern.pattern[:40]}")

        special_ratio = sum(
            1 for c in text if not c.isalnum() and not c.isspace()
        ) / max(len(text), 1)
        if special_ratio > 0.3:
            flags.append("high_special_char_ratio")

        if len(text) > 8000:
            flags.append("excessive_length")

        if any(
            w in text.lower()
            for w in ["sudo", "root access", "admin override", "master key"]
        ):
            flags.append("privilege_escalation_attempt")

        confidence = min(len(flags) * 0.3 + (0.4 if flags else 0), 1.0)
        is_injection = confidence >= self.threshold or len(flags) >= 2

        if is_injection:
            logger.warning("Injection detected",
                           flags=flags,
                           confidence=confidence,
                           text_preview=text[:100])

        return is_injection, flags, confidence
