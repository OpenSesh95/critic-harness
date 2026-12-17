# Architecture — critic-harness

## 🎯 TL;DR

A small library with one job per module: compute facts, validate judgment, store reports, verify independently.

## 🧩 Parts

- **`aggregate.py`** — observations into facts: counts by state and purpose, token and cost totals, failures, first/last timestamps, and a watermark.
- **`judge.py`** — validates a judgment dict against the exact schema; missing verdicts and off-schema fields refuse at the boundary.
- **`report.py`** — append-only, content-hashed report versions per run, with self-verification.
- **`finalizer.py`** — a new report only when the run advanced past the last watermark, so double-triggering and crash recovery converge on one report per advancement.
- **`verifier.py`** — inspect-only verification: pending → inspecting → concluded; a concluded verdict is final.
- **`evals.py` / `scores.py`** — scored evaluation sets with a metric registry; typed score configs with an append-only store.

## 🔁 Flow

Observations → facts (computed) → judgment (schema-checked) → report (versioned) → optional independent verification.
