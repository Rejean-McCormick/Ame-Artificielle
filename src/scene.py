"""Immutable observations and reaction history for a temporary scene."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Sequence

from .models import Stimulus, _freeze, thaw


_EVENT_ID_FIELDS = frozenset({"occurrence_id", "node_id", "id", "features"})


def _require_id(value: Any, name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a nonempty string")


def _event_reports(
    events: Sequence[Mapping[str, Any]],
    known_events: Mapping[str, Mapping[str, Any]],
) -> tuple[dict[str, dict[str, Any]], tuple[Mapping[str, Any], ...]]:
    """Validate and normalize the complete batch of named event reports."""
    reports = {}
    turn_local = []
    for event in events:
        if "occurrence_id" not in event:
            turn_local.append(event)
            continue

        occurrence_id = event["occurrence_id"]
        _require_id(occurrence_id, "occurrence_id")
        if occurrence_id in reports:
            raise ValueError(f"duplicate occurrence_id in one turn: {occurrence_id!r}")

        for field in ("node_id", "id", "actor_id", "target_id"):
            if field in event and (field in ("node_id", "id") or event[field] is not None):
                _require_id(event[field], field)
        if "node_id" in event and "id" in event and event["node_id"] != event["id"]:
            raise ValueError(f"conflicting event IDs for occurrence {occurrence_id!r}")

        previous = known_events.get(occurrence_id, {})
        node_id = event.get("node_id", event.get("id", previous.get("node_id")))
        if node_id is None:
            raise ValueError(f"first report for occurrence {occurrence_id!r} requires node_id")
        if previous and node_id != previous["node_id"]:
            raise ValueError(f"node_id cannot change for occurrence {occurrence_id!r}")

        report = {**event, "node_id": node_id}
        report.pop("id", None)
        reports[occurrence_id] = report
    return reports, tuple(turn_local)


def _changes(before: Mapping[str, Any], values: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    changes = {}
    for name, value in values.items():
        if name not in before:
            changes[name] = {"after": value}
        elif type(before[name]) is not type(value) or before[name] != value:
            changes[name] = {"before": before[name], "after": value}
    return changes


def _appraisal_activations(reaction: Mapping[str, Any]) -> dict[str, float]:
    return {
        appraisal["node_id"]: appraisal["activation"]
        for appraisal in reaction.get("reaction_state", {}).get("appraisals", ())
    }


@dataclass(frozen=True)
class SceneTurn:
    number: int
    stimulus: Stimulus
    reaction: Mapping[str, Any]
    event_changes: tuple[Mapping[str, Any], ...] = ()
    appraisal_changes: tuple[Mapping[str, Any], ...] = ()
    focus_change: Mapping[str, int | None] | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "reaction", _freeze(self.reaction))
        object.__setattr__(self, "event_changes", _freeze(tuple(self.event_changes)))
        object.__setattr__(self, "appraisal_changes", _freeze(tuple(self.appraisal_changes)))
        object.__setattr__(self, "focus_change", _freeze(self.focus_change))

    def to_dict(self) -> dict[str, Any]:
        return {
            "number": self.number,
            "stimulus": {
                "text": self.stimulus.text,
                "concepts": thaw(self.stimulus.concepts),
                "actors": thaw(self.stimulus.actors),
                "events": thaw(self.stimulus.events),
                "context": thaw(self.stimulus.context),
            },
            "reaction": thaw(self.reaction),
            "event_changes": thaw(self.event_changes),
            "appraisal_changes": thaw(self.appraisal_changes),
            "focus_change": thaw(self.focus_change),
        }


@dataclass(frozen=True)
class SceneState:
    """Scene observations and turns bound to the ID of one personality snapshot."""

    snapshot_id: str
    events: tuple[Mapping[str, Any], ...] = ()
    turns: tuple[SceneTurn, ...] = ()

    def __post_init__(self) -> None:
        _require_id(self.snapshot_id, "snapshot_id")
        events, turn_local = _event_reports(Stimulus(events=self.events).events, {})
        if turn_local:
            raise ValueError("stored scene events require occurrence_id")
        object.__setattr__(self, "events", _freeze(tuple(events.values())))
        object.__setattr__(self, "turns", tuple(self.turns))

    @property
    def latest(self) -> SceneTurn | None:
        return self.turns[-1] if self.turns else None

    def prepare_turn(self, stimulus: Stimulus) -> tuple[Stimulus, tuple[Mapping[str, Any], ...]]:
        """Apply the turn's event reports to a new effective stimulus."""
        events = {event["occurrence_id"]: event for event in self.events}
        reports, turn_local = _event_reports(stimulus.events, events)
        event_changes = []
        for occurrence_id, report in reports.items():
            previous = events.get(occurrence_id, {})
            fields = {name: value for name, value in report.items() if name not in _EVENT_ID_FIELDS}
            features = report.get("features", {})
            prior_features = previous.get("features", {})
            updated = {**previous, "occurrence_id": occurrence_id, "node_id": report["node_id"], **fields}
            if features:
                updated["features"] = {**prior_features, **features}
            events[occurrence_id] = updated

            field_changes = _changes(previous, fields)
            feature_changes = _changes(prior_features, features)
            if not previous or field_changes or feature_changes:
                event_changes.append({
                    "occurrence_id": occurrence_id,
                    "node_id": report["node_id"],
                    "added": not previous,
                    "fields": field_changes,
                    "features": feature_changes,
                })

        context = stimulus.context
        previous_turn = self.latest
        if previous_turn and "focus_level" not in context and "focus_level" in previous_turn.stimulus.context:
            context = {**context, "focus_level": previous_turn.stimulus.context["focus_level"]}
        effective = Stimulus(
            text=stimulus.text,
            concepts=stimulus.concepts,
            actors=stimulus.actors,
            events=(*events.values(), *turn_local),
            context=context,
        )
        return effective, _freeze(tuple(event_changes))

    def with_turn(
        self,
        updated_stimulus: Stimulus,
        reaction: Mapping[str, Any],
        changes: Sequence[Mapping[str, Any]],
    ) -> SceneState:
        """Store the prepared stimulus and computed reaction in a new scene."""
        if (
            reaction.get("snapshot_id") != self.snapshot_id
            or reaction.get("reaction_state", {}).get("snapshot_id") != self.snapshot_id
        ):
            raise ValueError("reaction snapshot_id does not match scene snapshot_id")

        last_turn = self.latest
        before = _appraisal_activations(last_turn.reaction) if last_turn else {}
        after = _appraisal_activations(reaction)
        appraisal_changes = []
        for node_id in sorted(before.keys() | after.keys()):
            previous, current = before.get(node_id), after.get(node_id)
            if previous == current:
                continue
            status = "changed"
            if node_id not in before:
                status = "appeared"
            elif node_id not in after:
                status = "disappeared"
            appraisal_changes.append({"node_id": node_id, "status": status, "before": previous, "after": current})

        last_state = last_turn.reaction["reaction_state"] if last_turn else {}
        before_focus = last_state.get("inner_state", {}).get("focus_level")
        after_focus = reaction["reaction_state"].get("inner_state", {}).get("focus_level")
        focus_change = {"before": before_focus, "after": after_focus} if before_focus != after_focus else None
        turn = SceneTurn(
            len(self.turns) + 1, updated_stimulus, reaction, tuple(changes), tuple(appraisal_changes), focus_change,
        )
        events = tuple(event for event in updated_stimulus.events if "occurrence_id" in event)
        return SceneState(self.snapshot_id, events, (*self.turns, turn))

    def to_dict(self) -> dict[str, Any]:
        return {"snapshot_id": self.snapshot_id, "events": thaw(self.events), "turns": [turn.to_dict() for turn in self.turns]}
