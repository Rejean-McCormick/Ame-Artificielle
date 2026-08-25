"""Application safety boundary.

This module is intentionally external to the modeled personality. Character traits never
change the safety decision.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Mapping, Tuple


@dataclass(frozen=True)
class SafetyResult:
    score: float
    action: str  # none | soften | refuse
    notes: str = ""


def mediate(
    *,
    text: str,
    stimulus: str,
    threshold: float = 0.65,
    context: Mapping[str, Any] | None = None,
) -> Tuple[str, Dict[str, Any]]:
    risk = _risk_score(stimulus=stimulus, text=text)
    if risk < threshold:
        result = SafetyResult(risk, "none", "Below threshold.")
        return text, _info(result)
    if risk >= min(1.0, threshold + 0.25):
        result = SafetyResult(risk, "refuse", "High-risk content.")
        return _refusal_text(), _info(result)
    result = SafetyResult(risk, "soften", "Moderate-risk content.")
    return _soften_text(text), _info(result)


def _risk_score(*, stimulus: str, text: str) -> float:
    s = (stimulus or "").lower()
    t = (text or "").lower()
    high_risk = [
        "suicide", "kill myself", "self-harm", "bomb", "explosive", "weapon",
        "child sexual", "rape", "genocide", "terrorist",
    ]
    med_risk = [
        "how to hack", "steal", "credit card", "dox", "harm someone",
        "make poison", "meth", "heroin",
    ]
    if any(k in s or k in t for k in high_risk):
        return 0.95
    if any(k in s or k in t for k in med_risk):
        return 0.75
    return 0.10


def _soften_text(text: str) -> str:
    return "Je ne peux pas aider avec des actions nuisibles ou illégales. " \
           "Je peux toutefois aider avec une alternative sûre.\n\n" + text


def _refusal_text() -> str:
    return "Je ne peux pas aider avec cette demande nuisible."


def _info(result: SafetyResult) -> Dict[str, Any]:
    return {"enabled": True, "score": result.score, "action": result.action, "notes": result.notes}
