# Critic Harness

A structured way to evaluate a finished run after the fact: the facts are computed mechanically, the judgment must match a strict schema, and the report is versioned so it can never be quietly edited.

## 🎯 TL;DR

- **Facts are computed, not narrated.** Counts, tokens, cost, failures, and the run's watermark are aggregated from observations by code.
- **Judgment is schema-bound.** Whatever produces the judgment must return exactly the expected shape. Off-schema output is refused.
- **Reports are append-only.** Each evaluation is a new, content-hashed version. A later look is version 2, never an edit of version 1.
- **The evaluator is never the actor.** The verifier reads through read-only callables; it holds no write handle to the thing it judges.

Status: public repo, built in November 2026 and not actively developed since. The library and its tests are complete as they stand.

## 🧭 What it does and why

Self-assessment drifts: the same system that did the work describes how it went, and the description quietly becomes the record. This harness separates the three jobs — measuring, judging, and verifying — so each one can be checked against the others.

## 🏗️ Architecture

`Finalizer.finalize()` turns a run's observations into computed facts, skips if the watermark has not advanced, has the caller's judge function produce a judgment that must pass the schema, and appends a new content-hashed report version. The verifier, eval runner and score store sit beside it and write their own local files.

```mermaid
flowchart LR
    OBS["run observations<br/>bus-shaped event dicts"] --> FIN["finalizer.Finalizer.finalize()"]
    FIN --> AGG["aggregate.aggregate_facts()<br/>counts · tokens · cost · watermark"]
    AGG --> WM{"watermark advanced<br/>past ReportStore.latest()?"}
    WM -->|no| KEEP["existing report stands"]
    WM -->|yes| JF["caller's judge_fn(facts)"]
    JF --> VJ{"judge.validate_judgment()<br/>JUDGMENT_SCHEMA"}
    VJ -->|off-schema| REF["JudgmentError"]
    VJ -->|valid| RS["report.ReportStore.append()"]
    RS --> REP[("reports/run_id/vN.json<br/>sha256 of body")]
    INS["caller's read-only<br/>inspect callables"] --> VER["verifier.Verifier<br/>inspect() → conclude()"]
    VER --> VS[("verify-state.json<br/>+ lock file")]
    ES["eval set + subject"] --> EV["evals.run_eval()<br/>MetricRegistry"]
    SC["scores.ScoreConfigs"] --> SS["scores.ScoreStore"]
    SS --> SJ[("scores.jsonl<br/>gold.jsonl")]
```

- Facts: `critic/aggregate.py` · Judgment schema: `critic/judge.py`
- Watermark rule: `critic/finalizer.py` · Versioned reports: `critic/report.py`
- Side modules: `critic/verifier.py`, `critic/evals.py`, `critic/scores.py`

### Plain-text view

```text
  observations from a run
           |
           v
  +-------------------+     +-------------------+
  |  aggregate.py     | --> |  judge.py         |
  |  facts, computed  |     |  schema-bound     |
  +-------------------+     |  judgment         |
                            +-------------------+
                                     |
                                     v
  +-------------------+     +-------------------+
  |  finalizer.py     | --> |  report.py        |
  |  watermark check  |     |  versioned,       |
  +-------------------+     |  content-hashed   |
                            +-------------------+

  verifier.py   read-only inspection, verdict final once concluded
  evals.py      scored evaluation sets with a metric registry
  scores.py     typed score configs, append-only score store
```

## ▶️ Where it runs

Anywhere Python 3 runs. It is a library, not a service: callers supply observations and a judgment function, and reports are written to a local directory. No network, no credentials, no model call inside the package.

## 🧪 Worked example (synthetic)

Three made-up observations — one task completed, one failed:

```python
from critic.aggregate import aggregate_facts

observations = [
    {"state": "started",   "purpose": "build", "task": "a",
     "ts": "2026-11-29T10:00:00Z"},
    {"state": "completed", "purpose": "build", "task": "a",
     "ts": "2026-11-29T10:05:00Z",
     "tokens_in": 100, "tokens_out": 50, "cost_amount": 0.01},
    {"state": "failed",    "purpose": "ops",   "task": "b",
     "ts": "2026-11-29T10:06:00Z"},
]

facts = aggregate_facts(observations)
```

The computed facts report 3 observations, 100 tokens in, 50 out, a cost of 0.01, exactly 1 failure, and `failure_tasks` naming task `b`. The judgment step then has to explain those numbers — it cannot replace them.

## 🗂️ Folder map

```text
critic/    the library: aggregate, judge, report, finalizer,
           verifier, evals, scores
tests/     unit tests for the critic, evals, and scores modules
docs/      architecture, deployment, security notes
```

## 🚀 Run and test

```bash
python -m pytest -q
```

There is no entry point to run on its own; import the modules from your own code with the repo root on `sys.path`.

## 📜 Version history

- **2026-11-29** — Library lands: aggregation, schema-bound judgment, versioned reports, watermark finalizer, verifier, evaluation sets, and score store, with tests.
- **2026-12-16** — Documentation standardized: this README, the `docs/` guides, and core repo files.

## 📄 License

Apache-2.0 — see `LICENSE`. Copyright (c) 2026 Saurabh Seshabhattar.
