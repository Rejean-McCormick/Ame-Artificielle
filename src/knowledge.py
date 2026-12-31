"""Build and read a source-bound public knowledge corpus in native Kristal v5 SES."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import date, datetime, timezone
import hashlib
import json
from typing import Any
from urllib.parse import urlsplit

from .models import thaw


KNOWLEDGE_PROFILE = "ame-artificielle:public-knowledge"
_PROFILE_VERSION = "1"
_PUBLIC_PREDICATES = {status: f"{KNOWLEDGE_PROFILE}:{status}" for status in ("public_statement", "public_record")}
_PUBLIC_STATUSES = {predicate: status for status, predicate in _PUBLIC_PREDICATES.items()}
_PUBLISHED_ON = f"{KNOWLEDGE_PROFILE}:publication-date"
_TOPIC = f"{KNOWLEDGE_PROFILE}:topic"


def _canonical_bytes(value: Any) -> bytes:
    # This profile uses ASCII object keys, strings, arrays and objects. The
    # independent Kristal JCS reference produces these same canonical bytes.
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical_bytes(value)).hexdigest()


def _text(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a nonempty string")
    return value


def _date(value: Any, name: str) -> str:
    value = _text(value, name)
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        raise ValueError(f"{name} must be a calendar date in YYYY-MM-DD format") from None
    if parsed.isoformat() != value:
        raise ValueError(f"{name} must be a calendar date in YYYY-MM-DD format")
    return value


def _creation_time(value: Any, cutoff: str) -> str:
    value = _text(value, "created_at")
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        raise ValueError("created_at must be an RFC 3339 UTC timestamp to the second") from None
    canonical = parsed.isoformat(timespec="seconds").replace("+00:00", "Z")
    if parsed.tzinfo != timezone.utc or canonical != value:
        raise ValueError("created_at must be an RFC 3339 UTC timestamp to the second")
    if parsed.date() < date.fromisoformat(cutoff):
        raise ValueError("created_at cannot predate the historical corpus cutoff")
    return value


def _topics(value: Any) -> list[str]:
    if not isinstance(value, (list, tuple)):
        raise ValueError("topics must be a sequence of topic names")
    names = {_text(name, "topic").strip() for name in value}
    return sorted(names, key=_canonical_bytes)


def _entry(value: Mapping[str, Any], cutoff: str) -> dict[str, Any]:
    if not isinstance(value, Mapping) or set(value) != {"id", "statement", "topics", "source", "status"}:
        raise ValueError("each knowledge entry requires exactly id, statement, topics, source and status")
    entry_id = _text(value["id"], "entry id")
    statement = _text(value["statement"], "statement")
    topics = _topics(value["topics"])
    if not topics:
        raise ValueError(f"entry {entry_id!r} requires at least one topic")

    source = value["source"]
    if not isinstance(source, Mapping) or set(source) != {"title", "url", "published_on"}:
        raise ValueError("a source requires exactly title, url and published_on")
    title = _text(source["title"], "source title")
    url = _text(source["url"], "source url")
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname or parts.username is not None or any(ch.isspace() for ch in url):
        raise ValueError("source url must be an absolute HTTP(S) URL without credentials")
    published_on = _date(source["published_on"], "source published_on")
    if published_on > cutoff:
        raise ValueError(f"entry {entry_id!r} was published after the corpus cutoff")

    status = _text(value["status"], "entry status")
    if status not in _PUBLIC_PREDICATES:
        raise ValueError("entry status must be public_statement or public_record")
    return {
        "id": entry_id,
        "statement": statement,
        "topics": topics,
        "source": {"title": title, "url": url, "published_on": published_on},
        "status": status,
    }


def _qualifier(predicate: str, kind: str, value: Any) -> dict[str, Any]:
    return {"predicate": {"external_id": predicate}, "object": {"kind": kind, "value": value}}


def build_knowledge_kristal(
    *, person_id: str, cutoff: str, created_at: str, entries: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Build one dated SES from supplied public references and paraphrases."""
    person_id = _text(person_id, "person_id")
    cutoff = _date(cutoff, "cutoff")
    created_at = _creation_time(created_at, cutoff)
    normalized = sorted((_entry(entry, cutoff) for entry in entries), key=lambda entry: entry["id"])
    if not normalized:
        raise ValueError("a knowledge Kristal requires at least one public entry")
    if len({entry["id"] for entry in normalized}) != len(normalized):
        raise ValueError("knowledge entry IDs must be unique within the corpus")

    agent = {"agent_id": "agent:ame-artificielle:knowledge-builder", "name": "Âme Artificielle", "agent_type": "system"}
    scope = {"domain": "culture", "subdomain": "public-persona-knowledge"}
    source_refs = {}
    assertions = []
    for entry in normalized:
        source = entry["source"]
        source_id = "source:ame-artificielle:" + _digest(source)
        source_ref = {"source_id": source_id, "source_type": "document", "source_url": source["url"], "title": source["title"]}
        source_refs[source_id] = source_ref
        assertion = {
            "source_assertion_id": entry["id"],
            "statement": {
                "subject": {"external_id": person_id},
                "predicate": {"external_id": _PUBLIC_PREDICATES[entry["status"]]},
                "object": {"kind": "string", "value": entry["statement"]},
                "qualifiers": [
                    _qualifier(_PUBLISHED_ON, "time", {"iso8601": source["published_on"], "precision": "day"}),
                    *(_qualifier(_TOPIC, "string", topic) for topic in entry["topics"]),
                ],
            },
            "assertion_status": "sourced",
            "certainty_level": "unknown",
            "scope": dict(scope),
            "evidence_refs": [{"source_ref": dict(source_ref)}],
        }
        assertion["assertion_id"] = "sha256:" + _digest(assertion)
        assertions.append(assertion)

    sources = [source_refs[source_id] for source_id in sorted(source_refs)]
    payload = {
        "schema_version": "5.0",
        "artifact_type": "structured_epistemic_state",
        "artifact_status": "working",
        "created_at": created_at,
        "created_by": agent,
        "canonicalization_profile": "kristal.v5:jcs-rfc8785",
        "canonicalization_version": "1",
        "hash_target_policy": {
            "exclude_fields": ["state_id", "content_hash", "signatures"],
            "notes": "The creation time of the editorial version is fixed in its input and included in its hash.",
        },
        "scope": {**scope, "time_window": cutoff},
        "source_refs": sources,
        "assertions": assertions,
        "provenance": [
            {
                "provenance_id": f"provenance:{source['source_id']}",
                "event_type": "created",
                "created_at": created_at,
                "source_ref": dict(source),
                "notes": "Source reference supplied for this editorial version. Retrieval time is unspecified.",
            }
            for source in sources
        ],
        "extensions": {KNOWLEDGE_PROFILE: {"version": _PROFILE_VERSION, "person_id": person_id, "cutoff": cutoff}},
    }
    digest = _digest(payload)
    return {**payload, "state_id": "sha256:" + digest, "content_hash": {"alg": "sha256", "value": digest}}


def _read_entry(assertion: Mapping[str, Any]) -> dict[str, Any]:
    statement = assertion["statement"]
    qualifiers = statement["qualifiers"]
    topics = []
    dates = []
    for qualifier in qualifiers:
        predicate = qualifier["predicate"]["external_id"]
        if predicate == _TOPIC:
            topics.append(qualifier["object"]["value"])
        elif predicate == _PUBLISHED_ON:
            dates.append(qualifier["object"]["value"]["iso8601"])
    if len(dates) != 1 or len(assertion["evidence_refs"]) != 1:
        raise ValueError("each public assertion requires one publication date and one source")
    source = assertion["evidence_refs"][0]["source_ref"]
    return {
        "id": assertion["source_assertion_id"],
        "statement": statement["object"]["value"],
        "topics": topics,
        "source": {"title": source["title"], "url": source["source_url"], "published_on": dates[0]},
        "status": _PUBLIC_STATUSES[statement["predicate"]["external_id"]],
    }


def select_knowledge(
    kristal: Mapping[str, Any], *, person_id: str, topics: Sequence[str], as_of: str,
) -> tuple[dict[str, Any], ...]:
    """Select only matching public entries whose sources were already available."""
    person_id = _text(person_id, "person_id")
    as_of = _date(as_of, "as_of")
    requested = {topic.casefold() for topic in _topics(topics)}
    if not isinstance(kristal, Mapping):
        raise ValueError("knowledge Kristal must be a native Structured Epistemic State")
    payload = thaw(kristal)
    extensions = payload.get("extensions")
    profile = extensions.get(KNOWLEDGE_PROFILE) if isinstance(extensions, Mapping) else None
    if not isinstance(profile, Mapping) or profile.get("version") != _PROFILE_VERSION:
        raise ValueError("unsupported public knowledge Kristal profile or version")
    if profile.get("person_id") != person_id:
        raise ValueError("knowledge Kristal person_id does not match the requested person")
    cutoff = _date(profile.get("cutoff"), "cutoff")
    if as_of > cutoff:
        raise ValueError("as_of must be on or before the knowledge Kristal cutoff")

    try:
        entries = [_read_entry(assertion) for assertion in payload["assertions"]]
        rebuilt = build_knowledge_kristal(
            person_id=person_id, cutoff=cutoff, created_at=payload["created_at"], entries=entries,
        )
    except (IndexError, KeyError, TypeError) as exc:
        raise ValueError("malformed public knowledge Kristal") from exc
    if rebuilt != payload:
        raise ValueError("knowledge Kristal does not match its canonical public corpus")

    return tuple(
        {**entry, "assertion_id": assertion["assertion_id"]}
        for entry, assertion in zip(entries, payload["assertions"])
        if entry["source"]["published_on"] <= as_of and requested.intersection(topic.casefold() for topic in entry["topics"])
    )
