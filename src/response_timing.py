"""Estimate simulated deliberation time from ranked response tendencies."""

from __future__ import annotations

from typing import Any, Mapping, Sequence


_PROFILE_DEFAULTS = {"deliberation": 0.5, "competition_sensitivity": 0.75}
_CONTEXT_DEFAULTS = {"urgency": 0.0, "complexity": 0.0}


def _unit_parameters(
    value: Mapping[str, Any], defaults: Mapping[str, float], name: str,
) -> dict[str, float]:
    if not isinstance(value, Mapping) or value.keys() - defaults.keys():
        raise ValueError(f"{name} must map these parameters: {', '.join(defaults)}")
    parameters = dict(defaults)
    for key, number in value.items():
        if type(number) not in (int, float) or not 0 <= number <= 1:
            raise ValueError(f"{name}.{key} must be a finite number between 0 and 1")
        parameters[key] = float(number)
    return parameters


def normalize_response_profile(value: Mapping[str, Any]) -> dict[str, float]:
    return _unit_parameters(value, _PROFILE_DEFAULTS, "response_profile")


def estimate_response_timing(
    tendencies: Sequence[Mapping[str, Any]],
    profile: Mapping[str, Any],
    context: Mapping[str, Any],
) -> dict[str, float] | None:
    personality = normalize_response_profile(profile)
    situation = _unit_parameters(context, _CONTEXT_DEFAULTS, "response_context")
    if not tendencies or tendencies[0]["score"] <= 0:
        return None

    lead = tendencies[0]["score"]
    runner_up = tendencies[1]["score"] if len(tendencies) > 1 else 0.0
    competition = runner_up / lead
    base_delay = 0.4 + 1.2 * personality["deliberation"]
    sensitivity = personality["competition_sensitivity"]
    delay = (
        base_delay
        * (1 + situation["complexity"])
        * (1 - 0.5 * situation["urgency"])
        * (1 + sensitivity * competition)
    )
    return {
        "delay_seconds": delay,
        "base_delay_seconds": base_delay,
        "competition": competition,
        "competition_sensitivity": sensitivity,
        **situation,
    }
