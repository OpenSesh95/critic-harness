"""Versioned run reports — append-only, content-hashed.

Each report is a file: reports/<run_id>/v<n>.json carrying the
mechanical facts, the schema-bound judgment, the watermark it
was produced at, and the sha256 of its own canonical body. A
report is never edited in place: a later evaluation of the same
run is the next version. Readers can verify a report's hash
against its body — a report that does not hash to itself is
not a report.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path


def _canonical(body: dict) -> bytes:
    return json.dumps(body, sort_keys=True, separators=(",", ":")).encode()


class ReportStore:
    def __init__(self, root: str | Path):
        self.root = Path(root)

    def _dir(self, run_id: str) -> Path:
        d = self.root / run_id
        d.mkdir(parents=True, exist_ok=True)
        return d

    def versions(self, run_id: str) -> list[int]:
        d = self.root / run_id
        if not d.exists():
            return []
        return sorted(int(p.stem[1:]) for p in d.glob("v*.json"))

    def latest(self, run_id: str) -> dict | None:
        vs = self.versions(run_id)
        if not vs:
            return None
        return json.loads((self._dir(run_id) / f"v{vs[-1]}.json").read_text())

    def append(self, run_id: str, facts: dict, judgment: dict) -> dict:
        vs = self.versions(run_id)
        version = (vs[-1] + 1) if vs else 1
        body = {
            "run_id": run_id,
            "version": version,
            "watermark": facts.get("watermark"),
            "facts": facts,
            "judgment": judgment,
        }
        body["sha256"] = hashlib.sha256(_canonical(body)).hexdigest()
        (self._dir(run_id) / f"v{version}.json").write_text(
            json.dumps(body, indent=1, sort_keys=True))
        return body

    @staticmethod
    def verify(report: dict) -> bool:
        body = {k: v for k, v in report.items() if k != "sha256"}
        return hashlib.sha256(_canonical(body)).hexdigest() == report.get("sha256")
