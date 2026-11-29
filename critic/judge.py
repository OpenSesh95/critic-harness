"""Schema-bound judgment — the Critic's evaluative half.

The judge (any callable the caller supplies — a panel seat, a
model lane) returns a dict; this module is the boundary that
keeps the judgment honest: the output must match JUDGMENT_SCHEMA
exactly. Extra keys refuse. A missing verdict refuses. The
judgment may interpret the facts but travels in the report
BESIDE them, never instead of them.
"""
from __future__ import annotations

VERDICTS = ("pass", "pass_with_findings", "fail")

JUDGMENT_KEYS = {"summary", "achievements", "failures", "verdict"}


class JudgmentError(ValueError):
    pass


def validate_judgment(raw) -> dict:
    if not isinstance(raw, dict):
        raise JudgmentError(f"judgment must be an object, got {type(raw).__name__}")
    extra = set(raw) - JUDGMENT_KEYS
    if extra:
        raise JudgmentError(f"judgment carries off-schema keys: {sorted(extra)}")
    missing = JUDGMENT_KEYS - set(raw)
    if missing:
        raise JudgmentError(f"judgment is missing keys: {sorted(missing)}")
    if raw["verdict"] not in VERDICTS:
        raise JudgmentError(f"verdict must be one of {VERDICTS}, got {raw['verdict']!r}")
    if not isinstance(raw["summary"], str) or not raw["summary"]:
        raise JudgmentError("summary must be a non-empty string")
    for key in ("achievements", "failures"):
        if not isinstance(raw[key], list) or not all(isinstance(x, str) for x in raw[key]):
            raise JudgmentError(f"{key} must be a list of strings")
    return raw
