"""Typed scores — Langfuse's score model (teardown D §3.1)
as a module beside the Critic (shortlist item 14).

Scores are TYPED, CONFIG-VALIDATED, first-class rows:
numeric / boolean / categorical, each validated at write
against a ScoreConfig (allowed range or category set per
score name — an unconfigured name refuses). Every score
carries the full linkage — item → run → trace → score —
as fields on the row, so any score joins back to the run
and the trace that produced it.

THE GOLD BINDING (panel amendment): a gold set is built
by OPERATOR CURATION ONLY. add_gold() is an explicit act
that names its curator and records the curation on the
entry. This module contains no path that harvests gold
entries from production traces automatically — there is
no import-from-trace function to call.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

SCORE_TYPES = ("numeric", "boolean", "categorical")


class ScoreError(ValueError):
    pass


class ScoreConfigs:
    """name -> {type, min/max (numeric), categories (categorical)}."""

    def __init__(self):
        self._configs: dict[str, dict] = {}

    def register(self, name: str, type_: str, *, min_: float | None = None,
                 max_: float | None = None, categories: list[str] | None = None) -> None:
        if type_ not in SCORE_TYPES:
            raise ScoreError(f"score type must be one of {SCORE_TYPES}, got {type_!r}")
        if type_ == "categorical" and not categories:
            raise ScoreError(f"categorical score {name!r} needs its category set")
        if type_ == "numeric" and min_ is not None and max_ is not None and min_ > max_:
            raise ScoreError(f"score {name!r}: min > max")
        self._configs[name] = {"type": type_, "min": min_, "max": max_,
                               "categories": list(categories) if categories else None}

    def validate(self, name: str, value) -> str:
        cfg = self._configs.get(name)
        if cfg is None:
            raise ScoreError(f"no ScoreConfig registered for {name!r} — unconfigured scores refuse")
        t = cfg["type"]
        if t == "numeric":
            if not isinstance(value, (int, float)) or isinstance(value, bool):
                raise ScoreError(f"score {name!r} is numeric, got {value!r}")
            if cfg["min"] is not None and value < cfg["min"]:
                raise ScoreError(f"score {name!r}={value} below its configured min {cfg['min']}")
            if cfg["max"] is not None and value > cfg["max"]:
                raise ScoreError(f"score {name!r}={value} above its configured max {cfg['max']}")
        elif t == "boolean":
            if not isinstance(value, bool):
                raise ScoreError(f"score {name!r} is boolean, got {value!r}")
        else:
            if value not in cfg["categories"]:
                raise ScoreError(
                    f"score {name!r}={value!r} not in its configured categories {cfg['categories']}")
        return t


class ScoreStore:
    """Append-only JSONL rows under a root; linkage on every row."""

    def __init__(self, root: str | Path, configs: ScoreConfigs):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.configs = configs
        self.path = self.root / "scores.jsonl"
        self.gold_path = self.root / "gold.jsonl"

    def _append(self, path: Path, row: dict) -> dict:
        with open(path, "a") as fh:
            fh.write(json.dumps(row, sort_keys=True) + "\n")
        return row

    def _read(self, path: Path) -> list[dict]:
        if not path.exists():
            return []
        return [json.loads(line) for line in path.read_text().splitlines() if line]

    def score(self, *, item_id: str, run_id: str, trace_id: str,
              name: str, value, source: str) -> dict:
        type_ = self.configs.validate(name, value)
        return self._append(self.path, {
            "item_id": item_id, "run_id": run_id, "trace_id": trace_id,
            "name": name, "type": type_, "value": value,
            "source": source, "ts": time.time(),
        })

    def scores_for_item(self, item_id: str) -> list[dict]:
        return [r for r in self._read(self.path) if r["item_id"] == item_id]

    def scores_for_run(self, run_id: str) -> list[dict]:
        return [r for r in self._read(self.path) if r["run_id"] == run_id]

    # -- the gold set: operator curation only ------------------------
    def add_gold(self, *, item_id: str, run_id: str, trace_id: str,
                 expected: dict, curated_by: str, note: str = "") -> dict:
        """An explicit curation act. The curator is named and
        recorded; there is no other way into the gold set."""
        if not curated_by:
            raise ScoreError("a gold entry names its curator — anonymous curation refuses")
        return self._append(self.gold_path, {
            "item_id": item_id, "run_id": run_id, "trace_id": trace_id,
            "expected": expected, "curated_by": curated_by,
            "note": note, "ts": time.time(),
        })

    def gold(self) -> list[dict]:
        return self._read(self.gold_path)
