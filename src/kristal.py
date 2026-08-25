"""Mapping between SoulSnapshot and a Kristal-v5-shaped Structured Epistemic State.

This is an application profile adapter, not an implementation of Kristal core validation.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, Mapping

from .models import SoulEdge, SoulGraph, SoulNode, SoulSnapshot

PROFILE_ID = "kristal.v5:soul-graph"


def _sha256_id(payload: Mapping[str, Any]) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def snapshot_to_structured_epistemic_state(snapshot: SoulSnapshot) -> Dict[str, Any]:
    assertions = []
    for node in sorted(snapshot.graph.nodes, key=lambda n: n.node_id):
        core = {
            "statement": {
                "subject": {"id": node.node_id},
                "predicate": {"id": "soul:has_node_type"},
                "object": {"kind": "string", "value": node.node_type},
                "qualifiers": [
                    {"predicate": {"id": "soul:origin"}, "object": {"kind": "string", "value": node.origin}},
                    {"predicate": {"id": "soul:label"}, "object": {"kind": "string", "value": node.label}},
                ],
            },
            "assertion_status": "hypothesis" if node.origin == "hypothesized_innate" else "claimed",
            "certainty_level": str(node.properties.get("epistemic_certainty", "unknown")),
            "validated_as": "symbolic_model" if node.origin == "hypothesized_innate" else "publisher_declaration",
            "scope": {
                "domain": "research",
                "subdomain": "artificial-soul",
                "time_window": str(snapshot.valid_during.get("label", snapshot.valid_during.get("age", ""))) or None,
            },
            "provenance_refs": list(node.properties.get("provenance_refs", ())),
            "evidence_refs": list(node.properties.get("evidence_refs", ())),
            "authority_recognition_refs": [],
            "validation_refs": [],
            "lineage": {},
            "extensions": {"soul_graph": {"node": node.to_dict()}},
        }
        core["assertion_id"] = _sha256_id(core)
        assertions.append(core)

    for edge in sorted(snapshot.graph.edges, key=lambda e: e.edge_id):
        core = {
            "statement": {
                "subject": {"id": edge.source},
                "predicate": {"id": f"soul:{edge.predicate}"},
                "object": {"kind": "entity", "id": edge.target},
                "qualifiers": [
                    {"predicate": {"id": f"soul:{k}"}, "object": {"kind": "json", "value": v}}
                    for k, v in sorted(edge.to_dict()["qualifiers"].items())
                ],
            },
            "assertion_status": str(edge.qualifiers.get("assertion_status", "claimed")),
            "certainty_level": str(edge.qualifiers.get("epistemic_certainty", "unknown")),
            "validated_as": str(edge.qualifiers.get("validated_as", "publisher_declaration")),
            "scope": {
                "domain": "research",
                "subdomain": "artificial-soul",
                "time_window": str(snapshot.valid_during.get("label", snapshot.valid_during.get("age", ""))) or None,
            },
            "provenance_refs": list(edge.qualifiers.get("provenance_refs", ())),
            "evidence_refs": list(edge.qualifiers.get("evidence_refs", ())),
            "authority_recognition_refs": [],
            "validation_refs": [],
            "lineage": {},
            "extensions": {"soul_graph": {"edge": edge.to_dict()}},
        }
        core["assertion_id"] = _sha256_id(core)
        assertions.append(core)

    state = {
        "schema_version": "5.0",
        "artifact_type": "structured_epistemic_state",
        "created_at": snapshot.metadata.get("created_at", "1970-01-01T00:00:00Z"),
        "created_by": snapshot.metadata.get("created_by", {"type": "application", "name": "Ame-Artificielle"}),
        "scope": {
            "domain": "research",
            "subdomain": "artificial-soul",
            "time_window": str(snapshot.valid_during.get("label", snapshot.valid_during.get("age", ""))) or None,
        },
        "source_refs": list(snapshot.metadata.get("source_refs", ())),
        "derived_from": ([{"artifact_id": snapshot.source_snapshot_ref}] if snapshot.source_snapshot_ref else []),
        "merged_from": [],
        "supersedes": [],
        "assertions": assertions,
        "provenance": list(snapshot.metadata.get("provenance", ())),
        "review_refs": [],
        "policy_refs": [],
        "certainty_summary": {},
        "validation_summary": {},
        "extensions": {
            "profile_id": PROFILE_ID,
            "person_id": snapshot.person_id,
            "snapshot_id": snapshot.snapshot_id,
            "valid_during": dict(snapshot.to_dict()["valid_during"]),
        },
    }
    state["state_id"] = _sha256_id({k: v for k, v in state.items() if k != "state_id"})
    return state


def structured_epistemic_state_to_snapshot(state: Mapping[str, Any]) -> SoulSnapshot:
    ext = state.get("extensions", {}) or {}
    if ext.get("profile_id") != PROFILE_ID:
        raise ValueError(f"Structured Epistemic State is not profile {PROFILE_ID}")
    nodes = []
    edges = []
    for assertion in state.get("assertions", []):
        sx = (assertion.get("extensions", {}) or {}).get("soul_graph", {})
        if "node" in sx:
            nodes.append(SoulNode.from_dict(sx["node"]))
        if "edge" in sx:
            edges.append(SoulEdge.from_dict(sx["edge"]))
    graph = SoulGraph(nodes=tuple(nodes), edges=tuple(edges), metadata={"kristal_state_id": state.get("state_id")})
    return SoulSnapshot(
        person_id=str(ext["person_id"]),
        snapshot_id=str(ext["snapshot_id"]),
        graph=graph,
        valid_during=ext.get("valid_during", {}) or {},
        source_snapshot_ref=(state.get("derived_from") or [{}])[0].get("artifact_id") if state.get("derived_from") else None,
        metadata={"kristal_state_id": state.get("state_id")},
    )
