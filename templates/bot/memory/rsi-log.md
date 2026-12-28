# RSI Self-Improvement Log (`memory/rsi-log.md`)

> **Loop-1 rule**: Record **only** real incidents, rollbacks, QA rejections, cross-Bot friction, `>= 2`-round rework, or explicit Owner corrections (default: write nothing on smooth runs). Prefer promoting failures into mechanical gates over adding prose.
>
> **Structured format** (enables `scripts/audit_drift.py` to detect recurring failures across distinct events without double-counting peer-critique rows sharing the same `event:<id>`):
>
> `- YYYY-MM-DD | event:<shared-event-id> | rule:<rule-slug> | Trigger & Evidence | Mechanical Gate or Skill Update | Pruned Clause`
