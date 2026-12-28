# orca-bot-rsi

> **A lightweight governance template kit and Dual-Loop RSI (Recursive Self-Improvement) toolkit for running a multi-Bot AI team on [Orca](https://orca.dev/).**

[![Version](https://img.shields.io/badge/version-0.1.0-blue.svg)](CHANGELOG.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10%2B%20stdlib%20only-informational.svg)](#repository-layout)

Multi-Bot teams commonly degrade over time from **prompt bloat**, **cross-Bot rule drift**, **self-approval blind spots**, **notification spam**, and **stale backlog items**.

`orca-bot-rsi` combines **human/Bot team conventions** with **zero-dependency Python stdlib checks** around six interlocking building blocks:

1. **Manifest-Driven Checks (`team.manifest.json`)** — Centralizes machine-checked parameters: declared Bots, bloat line caps, drift regex rules, 14-day anchor schedule, Loop-1 recurrence window, and ghost-item backlog thresholds.
2. **Shared Blackboard (SSOT)** — A single maintainer-owned, team-read-only directory (`shared/`) so cross-Bot conventions stay in one place (never store secrets there).
3. **Write-vs-Verify Separation (Convention)** — Implementation contexts never self-approve; code goes through independent blind review and read-only UX verification before merge.
4. **Low-Noise Async Protocol (Convention)** — `question` / `handoff` / `reply` + strict `NO_REPLY`, traffic-light prefixes (`✅` / `🔔` / `🚨`), goal-level delegation, and structured owner decision cards (`Needs you`).
5. **Anti-Ghost-Card 4-Piece Kit (Convention + Sweeper)** — Entry rules + cross-Bot `Closes-Item: #<id>` closure protocol + weekly zero-token backlog sweeper (`sweep_ghost_items.py`) + visible stale review.
6. **Dual-Loop RSI (Event-Driven Upgrade + Biweekly Read-Only Pruning)** — Loop 1 promotes recurring failures into mechanical gates and logs structured `event:<id> | rule:<slug>` rows; Loop 2 runs `audit_drift.py` every 14 days to catch drift, bloat, missing files, and recurring Loop-1 rules.

> **Language & Customization Note**: Templates under `templates/` and `docs/PLAYBOOK.md` default to Chinese (`zh-CN`) and include 3 starter roles (`PM`, `CTO`, `Ops`). For a minimal 2-Bot start, simply remove `ops` from your copied manifest; for English teams, translate the short template files once before bootstrapping.

---

## System Architecture (How Every Piece Connects)

```mermaid
flowchart LR
    M["team.manifest.json\n(Machine-Checked Config)"] --> INIT["scripts/init_workspace.py\n(Offline Demo Scaffolder)"]
    M --> DRIFT["scripts/audit_drift.py\n(14-Day Loop-2 0-Token Gate)"]
    M --> SWEEP["scripts/sweep_ghost_items.py\n(Weekly 0-Token Backlog Sweeper)"]
    INIT --> SB["shared/ Blackboard (SSOT)\nREADME + TEAM_RULES + SYSTEM_MAP"]
    INIT --> BOTS["Role Bots\nSOUL + MEMORY + skills + rsi-log"]
    BOTS -->|"Loop 1: Incident / Rework"| GATE["Mechanical Gate > Text Rule\n(Structured event/rule rsi-log)"]
    GATE --> BOTS
    DRIFT -->|"Exit 0 on Drift/Bloat/Recurrence"| AUDIT["Governance Bot\n(Half-Screen Pruning Card)"]
    SWEEP -->|"Exit 0 on Stale Items or Errors"| AUDIT
    AUDIT -->|"Owner Decision"| SB
    AUDIT -->|"Cross-Bot Handoff"| BOTS
```

Read [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the exact split between machine-enforced scripts vs. team conventions, and [docs/PLAYBOOK.md](docs/PLAYBOOK.md) for the full operational manual.

---

## Repository Layout

| Path | Purpose |
| :--- | :--- |
| `team.manifest.example.json` | Example manifest controlling bots, bloat caps, drift rules, 14-day anchor, recurrence window, and backlog SLAs |
| `docs/PLAYBOOK.md` | Complete Chinese handbook covering multi-Bot collaboration, Dual-Loop RSI, and 7-day adoption |
| `docs/ARCHITECTURE.md` | Machine-checked parameters vs. team conventions, Loop-1/Loop-2 handoff, and safe diff-based upgrades |
| `docs/SANITIZATION_CHECKLIST.md` | Pre-publish privacy checklist (automated checks + required manual review items) |
| `templates/shared/` | Shared Blackboard templates (`README.md`, `TEAM_RULES.md`, `SYSTEM_MAP.md`) |
| `templates/bot/` | Bot home templates (`SOUL.md`, `MEMORY.md`, `memory/rsi-log.md`) |
| `templates/skills/` | 3 reusable SOP skills (`bounded-brief`, `pre-delivery-ux-qa`, `biweekly-rsi-audit`) |
| `scripts/manifest_utils.py` | Shared strict manifest validator imported by all operational scripts |
| `scripts/init_workspace.py` | Safe offline scaffolder for standalone demo/staging directories (`--dry-run`, never overwrites existing files) |
| `scripts/audit_drift.py` | Read-only Loop-2 drift, completeness, bloat & recurrence auditor (`--precheck`, `--biweekly`, `--json`) |
| `scripts/sweep_ghost_items.py` | Zero-token paginated Orca Item backlog sweeper (`--precheck`, `--mock-json`, `--json`) |
| `scripts/check_sanitization.py` | Pre-publish leak scanner covering files, binaries, filenames & git commit emails (`--check-git`) |
| `tests/test_toolkit.py` | Pure stdlib offline test suite covering all scripts and real Orca JSON shapes |

---

## 5-Minute Offline Quickstart

All scripts require **Python 3.10+ standard library only** (zero third-party packages). Never customize your private `team.manifest.json` inside the public repo clone; keep your private workspace outside this repo.

```bash
# 1. Disable Python bytecode writes so quickstart runs never leave .pyc artifacts in the repo,
#    and create a fresh standalone demo root outside this repo
export PYTHONDONTWRITEBYTECODE=1
KIT="$(pwd)"
DEMO="$(mktemp -d)"

# 2. Preview scaffolding from the example manifest (safe dry-run)
python3 -B "$KIT/scripts/init_workspace.py" --manifest "$KIT/team.manifest.example.json" --target-root "$DEMO" --dry-run

# 3. Scaffold the standalone demo workspace (copies manifest snapshot to $DEMO/team.manifest.json)
python3 -B "$KIT/scripts/init_workspace.py" --manifest "$KIT/team.manifest.example.json" --target-root "$DEMO"

# 4. Run Loop-2 drift, completeness, bloat & recurrence audit (report mode exits 0; --precheck exits 1 when clean)
python3 -B "$KIT/scripts/audit_drift.py" --manifest "$DEMO/team.manifest.json" --target-root "$DEMO"

# 5. Run the offline unit test suite and pre-publish sanitization scan (including git commit identity)
python3 -B "$KIT/tests/test_toolkit.py"
python3 -B "$KIT/scripts/check_sanitization.py" --root "$KIT" --check-git
```

### Connecting to a Real Orca Workspace

`init_workspace.py` only generates markdown files in a standalone directory — **it does not create or register Orca Bots**. On a live Orca machine:
1. Create your real Bots via Orca (`orca bot create` / Orca UI) and adopt only the template sections you want into each Bot's folder (`SOUL.md`, `MEMORY.md`, `memory/rsi-log.md`, `skills/`), keeping Orca's runtime `bot.json` untouched.
2. Place your private `team.manifest.json` in your Orca workspace root (`$ROOT`, mapping `bots[].id` to actual Bot folder names and `bots[].name` to exact Orca Bot names).
3. Test both non-precheck report commands manually with explicit absolute paths first, then wire zero-token Orca Automations (`--precheck` exits `0` only when findings or collection errors require review; exits `1` when clean or off-week, consuming 0 LLM tokens — see [Orca Automations docs](https://orca.dev/docs/cli/automations)):

```bash
# Replace /ABS/PATH/TO/KIT and /ABS/PATH/TO/ROOT with your real absolute paths, and PM with your governance Bot name.

# Weekly backlog sweeper (Sundays 20:30)
orca automations create \
  --name 'Weekly Ghost-Card Zero-Token Sweeper' \
  --bot 'PM' \
  --trigger '30 20 * * 0' \
  --runs-in new \
  --results-to chat \
  --precheck 'python3 -B "/ABS/PATH/TO/KIT/scripts/sweep_ghost_items.py" --manifest "/ABS/PATH/TO/ROOT/team.manifest.json" --precheck' \
  --prompt 'Run python3 -B "/ABS/PATH/TO/KIT/scripts/sweep_ghost_items.py" --manifest "/ABS/PATH/TO/ROOT/team.manifest.json" first. Distinguish collection errors from stale items, then present one concise backlog cleanup summary.'

# Biweekly Loop-2 RSI drift & recurrence audit (Sundays 20:00, gated to every 14 days by anchor Monday)
orca automations create \
  --name 'Biweekly Loop-2 RSI Drift Audit' \
  --bot 'PM' \
  --trigger '0 20 * * 0' \
  --runs-in new \
  --results-to chat \
  --precheck 'python3 -B "/ABS/PATH/TO/KIT/scripts/audit_drift.py" --manifest "/ABS/PATH/TO/ROOT/team.manifest.json" --target-root "/ABS/PATH/TO/ROOT" --biweekly --precheck' \
  --prompt 'Run python3 -B "/ABS/PATH/TO/KIT/scripts/audit_drift.py" --manifest "/ABS/PATH/TO/ROOT/team.manifest.json" --target-root "/ABS/PATH/TO/ROOT" first, follow the biweekly-rsi-audit skill, and post one half-screen pruning card.'
```

> Note on exit codes: In report mode (without `--precheck`), both scripts exit `0` even when findings exist (and non-zero on CLI/config error). In `--precheck` mode, exit codes invert for Orca Automations (`0` = wake Bot, `1` = silent skip). Always verify one real scheduled trigger after creation, because manual "Run now" bypasses `--precheck`.

---

## 7-Day Minimal Adoption Path

Start small — do **not** launch 6 Bots on Day 1:
- **Day 1–2**: Start with 2 Bots (`Builder` + `Reviewer/PM`; drop `ops` from the starter manifest), keep `SOUL.md` under 1 page, enforce Write-vs-Verify separation.
- **Day 3–4**: Enable `shared/TEAM_RULES.md` + `Needs you` approval boundaries + `Closes-Item: #<id>` closure protocol + strict `NO_REPLY`.
- **Day 5–6**: Wire your first `--precheck` zero-token automation and enable Loop-1 structured `memory/rsi-log.md` (promote 1 recurring failure into a mechanical test).
- **Day 7**: Run `audit_drift.py`, review findings, and prune any redundant or unused clauses.

---

## License

MIT — see [LICENSE](LICENSE).
