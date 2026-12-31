"""Import a scored personality assessment into a new Soul Snapshot."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any, Sequence

from src.models import SoulSnapshot
from src.personality_assessment import import_personality_assessment, read_personality_report
from src.soul_graph import make_graph, make_snapshot


def _read_object(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        raise ValueError(f"could not read {path} ({exc})") from None
    if not isinstance(value, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return value


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path, metavar="REPORT", help="scored personality report in UTF-8 JSON")
    parser.add_argument("--snapshot", type=Path, metavar="SNAPSHOT", help="existing native Soul Snapshot")
    parser.add_argument("--timing-mapping", type=Path, metavar="RULES", help="optional response timing rules in JSON")
    parser.add_argument("--output", type=Path, metavar="OUTPUT", help="new JSON file (defaults to standard output)")
    args = parser.parse_args(argv)

    try:
        inputs = (args.report, args.snapshot, args.timing_mapping)
        if args.output is not None and args.output.resolve() in {path.resolve() for path in inputs if path is not None}:
            raise ValueError("output must differ from the report, snapshot and timing mapping inputs")

        report = _read_object(args.report)
        if args.snapshot is not None:
            snapshot = SoulSnapshot.from_dict(_read_object(args.snapshot))
        else:
            person_id = read_personality_report(report)["person_id"]
            snapshot = make_snapshot(person_id=person_id, graph=make_graph((), ()))

        timing_mapping = _read_object(args.timing_mapping) if args.timing_mapping is not None else None
        result = import_personality_assessment(snapshot, report, timing_mapping=timing_mapping)
        serialized = json.dumps(result.to_dict(), ensure_ascii=False, indent=2, allow_nan=False) + "\n"

        if args.output is None:
            sys.stdout.write(serialized)
        else:
            encoded = serialized.encode("utf-8")
            with args.output.open("xb") as handle:
                handle.write(encoded)
    except FileExistsError:
        parser.error(f"output file already exists ({args.output})")
    except KeyError as exc:
        parser.error(f"missing field {exc.args[0]!r}")
    except (AttributeError, OSError, OverflowError, TypeError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
