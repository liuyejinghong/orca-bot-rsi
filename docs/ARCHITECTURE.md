# System Architecture & Interconnection Contract

`orca-bot-rsi` intentionally separates **machine-enforced scripts** from **team/Bot conventions** so nothing claims automated enforcement it does not actually implement.

## 1. Machine-Checked Parameters vs. Team Conventions

| Layer | Enforced By | Exact Scope |
| :--- | :--- | :--- |
| **Manifest Validation** | `scripts/manifest_utils.py` | Validates `schema_version`, safe non-overlapping `paths`, unique safe `bots[].id`/`name`, list-typed `never` & `skills` across all 3 operational scripts |
| **Demo Scaffolding** | `scripts/init_workspace.py` | Atomic pre-validation before first write; computes relative `shared/README.md` link (`../../shared/README.md`); renders `SYSTEM_MAP.md` role table; never overwrites existing files or runtime `bot.json` |
| **Loop-2 Audit Gate** | `scripts/audit_drift.py` | Bidirectional manifest↔disk completeness check (`MISSING_BOT_DIR`, `MISSING_REQUIRED_FILE`, `MISSING_DECLARED_SKILL`, `BROKEN_SHARED_LINK`, `UNMANAGED_BOT_DIR`), bloat line caps, clause-level drift regexes, Loop-1 `RECURRING_RSI_RULE` detection, and 14-day anchor-Monday `--biweekly` gating |
| **Backlog Sweeper** | `scripts/sweep_ghost_items.py` | Paginated Orca CLI (`--cursor`) fetching, 13-digit ms epoch & ISO timestamp parsing (`lastActivityAt → updatedAt → createdAt`), `ACTIVE_CAP_EXCEEDED`, `STALE_P0_OR_INCIDENT` / `STALE_WAITING_REVIEW` / `STALE_PLANNED`, partial collection-error surfacing, redacted output |
| **Pre-Publish Guard** | `scripts/check_sanitization.py` | Scans all files (no filename exemptions), flags unexpected binary/bytecode files (`.pyc`), validates RFC1918 + CGNAT IPv4 ranges, checks git commit emails (`--check-git`), redacts matched values |
| **Team Conventions** | `templates/shared/TEAM_RULES.md` + Bot `SOUL.md` / `skills/` | Read-only review etiquette, traffic-light prefixes, `Needs you` approval red lines, `Closes-Item: #<id>` owner-Bot closure protocol, 1-round hot peer critique, and manual Loop-2 pruning decisions |

## 2. How Loop 1 and Loop 2 Interlock

```text
Real Incident / Rework (>=2 rounds) / QA Rejection / Cross-Bot Friction / Owner Correction
        │
        ▼
[Loop 1: Event-Driven Micro-Evolution] (Default: write nothing on smooth runs)
  1) Can this become a mechanical gate (test / CI / precheck / schema)?
     -> YES: Build gate with a failing test + live hook, then delete obsolete prose.
  2) If prose is unavoidable -> Tighten existing SKILL.md (avoid endless appending).
  3) Log 1 structured line in memory/rsi-log.md:
     `- YYYY-MM-DD | event:<id> | rule:<slug> | Trigger | Update | Pruned`
  4) If cross-Bot friction occurred -> 1-round hot peer critique sharing the SAME `event:<id>`
     (Keep / Change / Single Owner + Acceptance Criterion) so Loop 2 never double-counts one incident.
        │
        ▼ (Every 14 days via anchor-Monday parity; exit 1 = 0 tokens on clean or off-weeks)
[Loop 2: Biweekly Read-Only Global Audit & Pruning]
  1) audit_drift.py checks completeness, bloat, static drift, AND Loop-1 rule recurrence
     (>= min_distinct_events distinct `event:<id>`s for the same `rule:<slug>` within window_days).
  2) Governance Bot wakes ONLY on exit 0, re-runs non-precheck report, and verifies evidence.
  3) Posts ONE half-screen Pruning Decision Card (Needs you) for Owner sign-off.
  4) Kill Criteria: After 2 consecutive COMPLETED audits with no meaningful gate/fix,
     propose downgrading cadence to monthly while retaining completeness checks.
```

## 3. Safe Upstream ↔ Downstream Upgrades (Diff-Only, Zero Sync Daemon)

Keep your private Orca workspace physically separate from any public governance repo:
1. **Never symlink** your live `~/.orca/` folder into a public git repository.
2. Record the adopted template version in your private workspace (`system_version`). When upgrading, diff `old template` vs `new template` vs `your private file` and adopt section by section—never overwrite private `MEMORY.md`, `memory/rsi-log.md`, or Orca's runtime `bot.json`.
3. When contributing a lesson back upstream, write a fresh generalized pattern + synthetic unit test—never copy private files into the public repo.
4. Before every public commit or tag, run `PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/check_sanitization.py --root . --check-git` (plus `--forbid` for your private terms outside the repo) and `PYTHONDONTWRITEBYTECODE=1 python3 -B tests/test_toolkit.py`.
