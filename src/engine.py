"""Soul Causal Engine.

The engine evaluates an immutable SoulSnapshot against a stimulus. It does not learn from
or mutate the snapshot during a conversation. Biographical evolution is represented by a
separate, explicitly authored snapshot.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Mapping, Optional, Sequence

from .activation import ActivationConfig, run_activation
from .inner_state import normalize_inner_profile
from .models import SoulEdge, SoulNode, SoulSnapshot, Stimulus, thaw
from .projections import project_behavioral_signature, project_traits
from .renderer import render_reaction
from .response_timing import normalize_response_profile
from .scene import SceneState
from .soul_graph import make_edge_id, make_graph, make_node_id, make_snapshot


@dataclass(frozen=True)
class EngineConfig:
    max_steps: int = 5
    activation_threshold: float = 0.08
    entry_threshold: float = 0.18
    default_decay: float = 0.82
    max_entry_nodes: int = 12
    max_active_nodes: int = 128
    include_hypothesized: bool = True

    # Rendering is downstream from the psycho-causal calculation.
    render_text: bool = True
    include_affect_in_debug_text: bool = False

    # Application safety is downstream and external to personality.
    safety_enabled: bool = True
    safety_threshold: float = 0.65

    def activation_config(self) -> ActivationConfig:
        return ActivationConfig(
            max_steps=self.max_steps,
            activation_threshold=self.activation_threshold,
            entry_threshold=self.entry_threshold,
            default_decay=self.default_decay,
            max_entry_nodes=self.max_entry_nodes,
            max_active_nodes=self.max_active_nodes,
            include_hypothesized=self.include_hypothesized,
        )


# Compatibility name: the old mutable SoulState no longer exists.
SoulState = SoulSnapshot


class ArtificialSoulEngine:
    """Orchestrates semantic anchoring, causal activation, affect and reaction derivation."""

    def __init__(self, config: Optional[EngineConfig] = None) -> None:
        self.config = config or EngineConfig()

    def react(
        self,
        *,
        snapshot: SoulSnapshot | None = None,
        state: SoulSnapshot | None = None,
        stimulus: Stimulus | str | Mapping[str, Any],
        context: Optional[Mapping[str, Any]] = None,
        render: Optional[bool] = None,
        apply_safety: Optional[bool] = None,
        style: Optional[Mapping[str, Any]] = None,
        sliders: Optional[Mapping[str, float]] = None,
    ) -> Dict[str, Any]:
        """Evaluate a stimulus without mutating the snapshot.

        ``state`` remains accepted as a compatibility alias for ``snapshot``.
        ``sliders`` remains accepted but is treated only as renderer style metadata.
        """
        snap = snapshot or state
        if snap is None:
            raise TypeError("react() requires snapshot=SoulSnapshot")
        if not isinstance(snap, SoulSnapshot):
            raise TypeError("snapshot must be a SoulSnapshot")

        before = snap.to_dict()
        stim = Stimulus.coerce(stimulus, context=context)
        reaction = run_activation(snap, stim, self.config.activation_config())
        after = snap.to_dict()
        if before != after:
            raise RuntimeError("SoulSnapshot mutated during react(); this violates the engine contract")

        style_data: Dict[str, Any] = dict(style or {})
        if sliders:
            style_data["legacy_sliders"] = dict(sliders)
        style_data.setdefault("include_affect", self.config.include_affect_in_debug_text)

        should_render = self.config.render_text if render is None else bool(render)
        text = render_reaction(reaction, snapshot=snap, stimulus_text=stim.text, style=style_data) if should_render else ""

        safety_info = {"enabled": False, "score": None, "action": "none", "notes": "External safety disabled."}
        should_apply_safety = self.config.safety_enabled if apply_safety is None else bool(apply_safety)
        if should_apply_safety and text:
            from . import safety
            text, safety_info = safety.mediate(
                text=text,
                stimulus=stim.text,
                threshold=self.config.safety_threshold,
                context=stim.context,
            )

        reaction_data = reaction.to_dict()
        return {
            "text": text,
            "reaction_state": reaction_data,
            "trace": thaw(reaction.trace),
            "safety": safety_info,
            "snapshot_id": snap.snapshot_id,
            "snapshot_unchanged": before == after,
        }

    def start_scene(self, *, snapshot: SoulSnapshot) -> SceneState:
        """Start a temporary scene bound to one biographical snapshot."""
        if not isinstance(snapshot, SoulSnapshot):
            raise TypeError("snapshot must be a SoulSnapshot")
        return SceneState(snapshot_id=snapshot.snapshot_id)

    def advance_scene(
        self,
        *,
        snapshot: SoulSnapshot,
        scene: SceneState,
        stimulus: Stimulus | str | Mapping[str, Any],
        render: Optional[bool] = None,
        apply_safety: Optional[bool] = None,
    ) -> SceneState:
        """Apply observations, recompute the reaction and return a new scene state."""
        if not isinstance(snapshot, SoulSnapshot) or not isinstance(scene, SceneState):
            raise TypeError("advance_scene requires a SoulSnapshot and a SceneState")
        if scene.snapshot_id != snapshot.snapshot_id:
            raise ValueError("a scene must be advanced with its original snapshot")

        effective, changes = scene.prepare_turn(Stimulus.coerce(stimulus))
        reaction = self.react(snapshot=snapshot, stimulus=effective, render=render, apply_safety=apply_safety)
        return scene.with_turn(effective, reaction, changes)

    def build_snapshot(
        self,
        *,
        person_id: str,
        nodes: Sequence[SoulNode | Mapping[str, Any]],
        edges: Sequence[SoulEdge | Mapping[str, Any]],
        valid_during: Mapping[str, Any] | None = None,
        source_snapshot_ref: str | None = None,
        metadata: Mapping[str, Any] | None = None,
        inner_profile: Mapping[str, Any] | None = None,
        response_profile: Mapping[str, float] | None = None,
    ) -> SoulSnapshot:
        ns = tuple(n if isinstance(n, SoulNode) else SoulNode.from_dict(n) for n in nodes)
        es = tuple(e if isinstance(e, SoulEdge) else SoulEdge.from_dict(e) for e in edges)
        graph_metadata = {}
        if inner_profile is not None:
            graph_metadata["inner_profile"] = normalize_inner_profile(inner_profile)
        if response_profile is not None:
            graph_metadata["response_profile"] = normalize_response_profile(response_profile)
        graph = make_graph(ns, es, metadata=graph_metadata)
        return make_snapshot(
            person_id=person_id,
            graph=graph,
            valid_during=valid_during,
            source_snapshot_ref=source_snapshot_ref,
            metadata=metadata,
        )

    def behavioral_signature(
        self,
        *,
        snapshot: SoulSnapshot,
        situations: Mapping[str, Stimulus | str | Mapping[str, Any]],
    ) -> Dict[str, Any]:
        """Summarize the same snapshot's simulated reactions to named situations."""
        config = self.config.activation_config()
        reactions = {
            name: run_activation(snapshot, Stimulus.coerce(stimulus), config)
            for name, stimulus in situations.items()
        }
        return project_behavioral_signature(reactions)

    def build_state_from_identity(
        self,
        *,
        identity: Mapping[str, Any],
        axis_position: Optional[int] = None,
    ) -> SoulSnapshot:
        """Legacy-compatible numerology builder.

        Numerology now creates *hypothesized disposition nodes*. It no longer defines the
        personality or a mutable runtime state. ``axis_position`` is retained only as metadata.
        """
        from .numerology import NumerologyConfig, build_signature

        name = identity.get("name")
        dob = identity.get("dob") or identity.get("date_of_birth")
        signature = build_signature(name=name, dob=dob, cfg=NumerologyConfig(apply_inversion=True))
        if not signature:
            raise ValueError("identity must contain at least name or dob/date_of_birth")

        person_id = str(identity.get("person_id") or make_node_id(str(name or dob), prefix="person"))
        person_node = SoulNode(person_id, "Person", label=str(name or person_id), origin="unknown")
        nodes = [person_node]
        edges = []

        for key in sorted(signature):
            values = signature[key]
            digit = values.get("inverted", values.get("pythagorean"))
            if digit is None:
                continue
            node_id = f"soul:hypothesis:numerology:{key}:{digit}"
            node = SoulNode(
                node_id=node_id,
                node_type="Disposition",
                label=f"Numerology {key} {digit}",
                description="Symbolic disposition proposal; not an observed psychological fact.",
                origin="hypothesized_innate",
                properties={
                    "source_model": "numerology",
                    "signature_component": key,
                    "digit": digit,
                    "raw": values,
                    "epistemic_certainty": "speculative",
                    "axis_projection": axis_position,
                },
            )
            nodes.append(node)
            edges.append(SoulEdge(
                edge_id=make_edge_id(person_id, "has_hypothesized_disposition", node_id),
                source=person_id,
                predicate="related_to",
                target=node_id,
                qualifiers={"source_model": "numerology", "strength": 1.0},
            ))

        graph = make_graph(nodes, edges, metadata={"source_model": "numerology"})
        return make_snapshot(
            person_id=person_id,
            graph=graph,
            valid_during={"label": identity.get("age") or identity.get("valid_during") or "unspecified"},
            metadata={"numerology_signature": signature, "legacy_axis_position": axis_position},
        )

    @staticmethod
    def project_trait_vector(snapshot: SoulSnapshot, *, include_hypothesized: bool = True) -> Dict[str, float]:
        return project_traits(snapshot.graph, include_hypothesized=include_hypothesized)
