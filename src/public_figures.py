"""Compile sourced public-behavior templates and query their separate Kristal corpora."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
import json
from pathlib import Path
from typing import Any, Mapping
from urllib.parse import urlsplit

from .engine import ArtificialSoulEngine
from .knowledge import build_knowledge_kristal, select_knowledge
from .models import SoulEdge, SoulNode, SoulSnapshot, Stimulus, _freeze
from .response_timing import normalize_response_profile
from .scene import SceneState
from .soul_graph import make_edge_id, make_graph, make_snapshot

_DISCUSSION_EVENT = "event:public-discussion"
_MODEL_SCOPE = "public_behavior_template"


def _available_feature(knowledge_id: str) -> str:
    return f"available:{knowledge_id}"


def _fact_features(values: Mapping[str, Any], *, name: str) -> dict[str, Any]:
    if not Stimulus.valid_event_features(values):
        raise ValueError(f"{name} must map names to finite JSON scalar values")
    return {f"fact:{key}": value for key, value in values.items()}


def _observations(records: list[dict], cutoff: str) -> dict[str, dict]:
    evidence: dict[str, dict] = {}
    for record in records:
        identifier, source = record["id"], record["source"]
        if not isinstance(identifier, str) or not identifier.strip() or identifier in evidence:
            raise ValueError("observation IDs must be unique nonempty strings")
        if not isinstance(record["summary"], str) or not record["summary"].strip():
            raise ValueError(f"observation {identifier} requires a summary")
        publication_date = date.fromisoformat(source["published_on"])
        if publication_date.isoformat() != source["published_on"] or publication_date > date.fromisoformat(cutoff):
            raise ValueError(f"observation {identifier} must have been public by {cutoff}")
        url = urlsplit(source["url"])
        if url.scheme not in {"http", "https"} or not url.hostname or not source["title"].strip():
            raise ValueError(f"observation {identifier} requires a titled public source")
        evidence[identifier] = record
    return evidence


@dataclass(frozen=True)
class PublicFigureTemplate:
    name: str
    cutoff: str
    snapshot: SoulSnapshot
    kristal: Mapping[str, Any]

    def __post_init__(self) -> None:
        profile = self.snapshot.graph.metadata["public_profile"]
        if (profile["knowledge_state_id"], profile["cutoff"]) != (self.kristal["state_id"], self.cutoff):
            raise ValueError("the template must use its pinned Kristal and cutoff")
        object.__setattr__(self, "kristal", _freeze(self.kristal))

    def advance_discussion(
        self,
        engine: ArtificialSoulEngine,
        scene: SceneState,
        *,
        occurrence_id: str,
        agenda: str,
        interlocutor_id: str,
        interlocutor_move: str | None = None,
        focus_level: int | None = None,
        observations: Mapping[str, bool | int | float | str | None] | None = None,
        response_context: Mapping[str, float] | None = None,
    ) -> tuple[SceneState, tuple[dict, ...]]:
        """Retrieve admissible claims and apply any observations to the occurrence."""
        if not isinstance(agenda, str) or not agenda.strip():
            raise ValueError("a discussion turn requires an agenda")
        agenda = agenda.strip().casefold()
        facts = {} if observations is None else _fact_features(observations, name="observations")
        claims = select_knowledge(
            self.kristal, person_id=self.snapshot.person_id, topics=(agenda,), as_of=self.cutoff,
        )
        available_ids = {claim["id"] for claim in claims}
        knowledge_ids = self.snapshot.graph.metadata["public_profile"]["knowledge_ids"]
        features = {
            "agenda": agenda,
            "interlocutor_move": interlocutor_move,
            **{_available_feature(identifier): identifier in available_ids for identifier in knowledge_ids},
            **facts,
        }
        stimulus = {
            "events": [{
                "occurrence_id": occurrence_id,
                "node_id": _DISCUSSION_EVENT,
                "status": "actual",
                "actor_id": interlocutor_id,
                "target_id": self.snapshot.person_id,
                "features": features,
            }],
        }
        if focus_level is not None or response_context is not None:
            context = {}
            if focus_level is not None:
                context["focus_level"] = focus_level
            if response_context is not None:
                context["response_context"] = response_context
            stimulus["context"] = context
        next_scene = engine.advance_scene(snapshot=self.snapshot, scene=scene, stimulus=stimulus)
        return next_scene, claims


def load_public_figure(path: Path, *, corpus_path: Path | None = None) -> PublicFigureTemplate:
    """Read the editable source and optionally check the matching materialized Kristal."""
    data = json.loads(path.read_text(encoding="utf-8"))
    person_id, name, cutoff = data["person_id"], data["name"], data["knowledge_cutoff"]
    if not isinstance(name, str) or not name.strip():
        raise ValueError("a public figure template requires a name")
    compiled = build_knowledge_kristal(
        person_id=person_id, cutoff=cutoff, created_at=data["corpus_created_at"], entries=data["knowledge"],
    )
    kristal = json.loads(corpus_path.read_text(encoding="utf-8")) if corpus_path else compiled
    if kristal != compiled:
        raise ValueError(f"the Kristal for {person_id} differs from its editorial source")

    observations = _observations(data["observations"], cutoff)
    topics = sorted({topic for record in data["knowledge"] for topic in record["topics"]})
    available = select_knowledge(kristal, person_id=person_id, topics=topics, as_of=cutoff)
    claims = {claim["id"]: claim for claim in available}
    nodes = [SoulNode(
        _DISCUSSION_EVENT, "Event", "discussion publique simulée", properties={"event_statuses": ["actual"]},
    )]
    edges = []
    mechanism_ids = set()
    for item in data["mechanisms"]:
        key, agenda, knowledge_id = item["id"], item["agenda"], item["knowledge_id"]
        label, level, tendency = item["label"], item["level"], item["tendency"]
        source_ids = item["observation_ids"]
        if not isinstance(key, str) or not key.strip() or key in mechanism_ids:
            raise ValueError("mechanism IDs must be unique nonempty strings")
        if type(level) is not int or not 1 <= level <= 9:
            raise ValueError(f"invalid level for mechanism {key}")
        if not label.strip() or not tendency.strip():
            raise ValueError(f"mechanism {key} requires a label and a response tendency")
        if not source_ids or any(obs_id not in observations for obs_id in source_ids):
            raise ValueError(f"mechanism {key} requires documented observations")
        supporting_ids = item.get("supporting_knowledge_ids", [])
        if not isinstance(supporting_ids, list) or any(not isinstance(ref, str) for ref in supporting_ids):
            raise ValueError(f"mechanism {key} requires named supporting references")
        required_ids = tuple(dict.fromkeys([knowledge_id, *supporting_ids]))
        if any(ref not in claims or agenda not in claims[ref]["topics"] for ref in required_ids):
            raise ValueError(f"mechanism {key} requires matching topics in its Kristal references")
        features = {"agenda": agenda, **{_available_feature(ref): True for ref in required_ids}}
        if "when" in item:
            conditions = _fact_features(item["when"], name=f"mechanism {key} when")
            if not conditions:
                raise ValueError(f"mechanism {key} when requires at least one observation")
            features.update(conditions)
        if "reply_to" in item:
            reply_to = item["reply_to"]
            if not isinstance(reply_to, str) or not reply_to.strip():
                raise ValueError(f"invalid interlocutor move for mechanism {key}")
            features["interlocutor_move"] = reply_to
        mechanism_ids.add(key)

        cue_id, rule_id, reaction_id = f"context:{key}", f"rule:{key}", f"reaction:{key}"
        nodes.extend([
            SoulNode(cue_id, "Context", properties={"situation_cue": {
                "event_id": _DISCUSSION_EVENT,
                "status": "actual",
                "features": features,
            }}),
            SoulNode(rule_id, "IntellectualRule", label, properties={
                "propagation_only": True,
                "processing_layers": [level],
                "observation_ids": source_ids,
                "epistemic_status": "authored_behavior_hypothesis",
            }),
            SoulNode(reaction_id, "ReactionPattern", label, properties={
                "propagation_only": True,
                "tendency": tendency,
                "agenda": agenda,
                "knowledge_ids": required_ids,
                "assertion_ids": [claims[ref]["assertion_id"] for ref in required_ids],
                "observation_ids": source_ids,
            }),
        ])
        for source, predicate, target in (
            (cue_id, "activates", rule_id),
            (rule_id, "predisposes_to", reaction_id),
        ):
            edges.append(SoulEdge(make_edge_id(source, predicate, target), source, predicate, target, {"strength": 0.85}))
    if not mechanism_ids:
        raise ValueError("a public figure template requires at least one behavior mechanism")

    graph_metadata = {"public_profile": {
        "scope": _MODEL_SCOPE,
        "cutoff": cutoff,
        "knowledge_state_id": kristal["state_id"],
        "knowledge_ids": sorted(claims),
        "observations": observations,
    }}
    if "response_profile" in data:
        graph_metadata["response_profile"] = normalize_response_profile(data["response_profile"])
    graph = make_graph(nodes, edges, metadata=graph_metadata)
    snapshot = make_snapshot(person_id=person_id, graph=graph, valid_during={"as_of": cutoff})
    return PublicFigureTemplate(name, cutoff, snapshot, kristal)
