"""Deterministic debug renderer for ReactionState.

A production renderer/LLM can replace this module without changing the Soul Graph.
"""
from __future__ import annotations

from typing import Any, Mapping

from .models import ReactionState, SoulSnapshot


def render_reaction(
    reaction: ReactionState,
    *,
    snapshot: SoulSnapshot,
    stimulus_text: str = "",
    style: Mapping[str, Any] | None = None,
) -> str:
    style = dict(style or {})
    tendencies = reaction.reaction_tendencies
    interpretations = reaction.interpretations

    if reaction.integrated_response:
        response = reaction.integrated_response
        primary, secondary = response["primary"], response["secondary"]
        main = (
            f"Réaction intégrée : {response['label']} "
            f"({primary['tendency']} {primary['score']:.2f}, {secondary['tendency']} {secondary['score']:.2f})."
        )
    elif tendencies and tendencies[0]["score"] > 0:
        top = tendencies[0]
        tied = [item["tendency"] for item in tendencies if item["score"] == top["score"]]
        if len(tied) > 1:
            main = f"Tendances à égalité ({top['score']:.2f}) : {', '.join(tied)}."
        else:
            main = f"Tendance dominante: {top['tendency']} ({float(top['score']):.2f})."
    elif interpretations:
        top_i = interpretations[0]
        main = f"Interprétation dominante: {top_i['label'] or top_i['type']} ({float(top_i['activation']):.2f})."
    else:
        main = "Aucune réaction psycho-causale forte n’a été activée par ce stimulus."

    if style.get("include_affect", False):
        affect = ", ".join(f"{k}={float(v):+.2f}" for k, v in reaction.affective_state.items())
        main += f" État affectif: {affect}."
    return main
