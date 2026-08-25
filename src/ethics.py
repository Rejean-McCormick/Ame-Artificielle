"""Deprecated compatibility wrapper.

Safety is not part of the Artificial Soul model. New code should import ``src.safety``.
"""
from __future__ import annotations

import warnings
from typing import Any, Dict, Mapping, Tuple

from .safety import SafetyResult, mediate as _safety_mediate

EthicsResult = SafetyResult


def mediate(
    *,
    text: str,
    stimulus: str,
    trait_vector: Mapping[str, float] | None = None,
    threshold: float = 0.65,
    context: Mapping[str, Any] | None = None,
) -> Tuple[str, Dict[str, Any]]:
    warnings.warn(
        "src.ethics is deprecated; safety is an external application boundary. "
        "trait_vector is ignored.",
        DeprecationWarning,
        stacklevel=2,
    )
    return _safety_mediate(text=text, stimulus=stimulus, threshold=threshold, context=context)
