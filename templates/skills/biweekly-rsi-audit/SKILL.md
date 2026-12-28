---
name: biweekly-rsi-audit
description: Loop-2 Biweekly Read-Only Global Audit & Pruning SOP for the governance Bot.
---

# Loop-2 Biweekly Read-Only Global Audit & Pruning

> Read-Only Boundary: Inspect sibling Bots' `SOUL.md`, `MEMORY.md`, `memory/rsi-log.md`, `skills/`, and recent Items read-only. **Never** edit sibling Bots' files directly; deliver approved pruning via cross-Bot `handoff`.

## 1. Zero-Disturbance Evidence Gathering
Run the non-precheck report command using explicit absolute paths (`$KIT` = toolkit repo path, `$ROOT` = your workspace root containing `team.manifest.json`):

```bash
python3 -B "$KIT/scripts/audit_drift.py" \
  --manifest "$ROOT/team.manifest.json" \
  --target-root "$ROOT"
```

Review the mechanical report alongside each Bot's single-line `memory/rsi-log.md` to spot 4 pathologies:
1. **Cross-Bot SSOT Drift & Missing Artifacts**: Shared blackboard or Bot notes contradicting live practice, broken shared links, or missing declared files/skills.
2. **Bloat & Low-Signal Clauses**: Oversized skills (`> max_skill_lines`), bloated `MEMORY.md`, or redundant clauses. Note: *0 errors in 30 days does not prove a skill is unused* — check Item citations/evidence first; mark as "unknown" and ask the owning Bot once (never prune low-frequency rollback/safety guardrails by trigger count alone).
3. **Failed Text Rules (`RECURRING_RSI_RULE`)**: Any `rule:<slug>` with `>= 2` distinct `event:<id>` failures in 14 days -> **propose promoting to a mechanical gate (test/script/CI) and delete the prose only after the gate has a failing test & live hook**.
4. **Recurring Cross-Bot Blockers**: The same root cause appearing across `>= 2` Bots' Items or RSI logs.

## 2. Boundary Between Loop 1 and Loop 2
- **Peer Critique stays in Loop 1 (Hot, 1 Round)**: Never drag sibling Bots into re-litigating 2-week-old chats during Loop 2.
- **Loop 2 stays Ultra-Light**: Read mechanical audit output + single-line logs; send at most a 2-line `question` when a specific rule's liveness is ambiguous.

## 3. Single Half-Screen Pruning Decision Card (`Needs you`)
Interrupt Owner at most once every 14 days with 4 fixed sections:
1. Past 14-day Loop-1 evolution summary & active-item health;
2. Recurring rules proposed for mechanical-gate promotion (with acceptance test criteria);
3. Concrete stale/bloated/conflicting clauses proposed for pruning;
4. Boundary or automation cadence changes requiring Owner sign-off.

## 4. Kill Criteria (Anti-Bureaucracy)
Count only **completed** biweekly audits (never count silent clean runs or skipped off-weeks). If **2 consecutive completed audits** produce no meaningful mechanical gate promotion or real drift/bloat fix, **propose** to Owner downgrading cadence to monthly while keeping basic completeness checks.
