"""JSON persistence helpers for SoulSnapshot fixtures and local tooling."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .models import SoulSnapshot


def save_snapshot(snapshot: SoulSnapshot, path: str | Path) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(snapshot.to_dict(), ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return target


def load_snapshot(path: str | Path) -> SoulSnapshot:
    data: Any = json.loads(Path(path).read_text(encoding="utf-8"))
    return SoulSnapshot.from_dict(data)
