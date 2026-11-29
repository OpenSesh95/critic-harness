"""The Verifier — a verdict-concluding verification seat.

A registered seat type with a restricted toolset by
construction: verify() receives INSPECT callables only (they
return observations/evidence); it holds no handle that can
redo the work. Verification is a tracked state machine —
PENDING → INSPECTING → CONCLUDED — persisted to a state file
under an exclusive lock, so verification itself is resumable
and its verdict is a state transition, not a chat opinion.
A verifier that has not inspected cannot conclude.
"""
from __future__ import annotations

import json
import os
import time
from contextlib import contextmanager
from pathlib import Path

STATES = ("pending", "inspecting", "concluded")


class VerifierError(RuntimeError):
    pass


class Verifier:
    def __init__(self, root: str | Path, run_id: str):
        self.dir = Path(root) / run_id
        self.dir.mkdir(parents=True, exist_ok=True)
        self.state_path = self.dir / "verify-state.json"
        if not self.state_path.exists():
            self._save({"run_id": run_id, "state": "pending",
                        "evidence": [], "verdict": None, "updated": time.time()})

    @contextmanager
    def _locked(self):
        """Exclusive lockfile beside the state file: every
        read-modify-write (inspect · conclude) runs under it,
        so concurrent calls cannot interleave; each save is
        additionally an atomic replace."""
        lock = self.state_path.with_suffix(".lock")
        fd = None
        for _ in range(200):
            try:
                fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                break
            except FileExistsError:
                time.sleep(0.025)
        if fd is None:
            raise VerifierError("verifier state lock timed out")
        try:
            yield
        finally:
            os.close(fd)
            lock.unlink(missing_ok=True)

    def _load(self) -> dict:
        return json.loads(self.state_path.read_text())

    def _save(self, state: dict) -> None:
        tmp = self.state_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(state, indent=1, sort_keys=True))
        os.replace(tmp, self.state_path)

    def inspect(self, *inspect_fns) -> dict:
        """Run the inspect callables, recording their evidence.

        Each callable takes no arguments and returns a string
        evidence pointer (a path, an id, a one-line finding).
        """
        with self._locked():
            state = self._load()
            if state["state"] == "concluded":
                raise VerifierError("verification already concluded; a concluded verdict is final")
            state["state"] = "inspecting"
            for fn in inspect_fns:
                state["evidence"].append(str(fn()))
            state["updated"] = time.time()
            self._save(state)
        return state

    def conclude(self, verdict: str, *, criterion: str) -> dict:
        """Conclude with a verdict against a named criterion.

        Refuses from PENDING (nothing inspected) and refuses a
        second conclusion. The verdict vocabulary is binary —
        a verifier concludes pass or fail per criterion; nuance
        belongs to the Critic's report, not to this seat.
        """
        if verdict not in ("pass", "fail"):
            raise VerifierError(f"verdict must be 'pass' or 'fail', got {verdict!r}")
        with self._locked():
            state = self._load()
            if state["state"] == "pending":
                raise VerifierError("cannot conclude before inspecting — no evidence recorded")
            if state["state"] == "concluded":
                raise VerifierError("verification already concluded; a concluded verdict is final")
            state["state"] = "concluded"
            state["verdict"] = {"result": verdict, "criterion": criterion,
                                "evidence": list(state["evidence"])}
            state["updated"] = time.time()
            self._save(state)
        return state
