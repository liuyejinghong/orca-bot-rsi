# orca-bot-rsi

**English** | [简体中文](README.zh-CN.md)

> **Make your AI Bot team smoother, smarter, and better aligned with how you actually work — week after week.**  
> A lightweight, zero-dependency **Dual-Loop RSI (Recursive Self-Improvement)** playbook and Python stdlib toolkit for multi-Agent teams on [Orca](https://orca.dev/) (and beyond).

[![Version](https://img.shields.io/badge/version-0.1.0-blue.svg)](CHANGELOG.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10%2B%20stdlib%20only-informational.svg)](#5-minute-offline-quickstart)

---

## Why I Built This

If you run AI agents every day — especially a small team of specialized Bots (product, engineering, ops, research) — you have probably felt the same frustration:

**They feel magical on Day 1, and noticeably dumber, messier, and noisier by Week 3.**

Whenever a Bot makes a mistake, misunderstands your style, or repeats a bug, our reflex is to append one more rule to its prompt, memory, or skill file: *"NEVER do X"*, *"ALWAYS remember Y"*. A month later, every Bot drags around thousands of words of contradictory instructions:
- Prompts bloat until the model starts quietly ignoring half of them.
- Different Bots hold different outdated versions of the same rule and collide on handoffs.
- The exact same silly mistake happens again two weeks later under slightly different wording.
- The same context writes the code and grades its own homework — green on paper, broken in practice.

My original intention for open-sourcing this workflow is simple: **I do not want AI Bots to stay disposable tools. Centered on RSI (Recursive Self-Improvement), I want them to grow into a team that gets smoother, sharper, and closer to my working style and real needs the longer we work together.**

Good workflows do not rely on a human babysitting prompts forever. They give the team two reflexes: **reflect right after friction happens, and prune ruthlessly every two weeks.**

> This repo open-sources only the **sanitized, domain-agnostic working method and scripts** — nothing tied to any specific industry or business. Whether you build SaaS, indie products, content pipelines, or research tooling — and whether you use [Orca](https://orca.dev/), Claude Code, Cursor, Codex, or another agent setup — you can lift the core method straight into your own stack.

---

## The Fastest Way to Use It: Hand This Repo to Your AI

Do not want to read every doc and script first? Paste this straight into your AI and let it adapt the method to your setup:

```text
Please read https://github.com/liuyejinghong/orca-bot-rsi (focus on README.md, docs/PLAYBOOK.md, and docs/ARCHITECTURE.md).
1. Summarize the core idea of Dual-Loop RSI (event-driven reflection + biweekly pruning + turning repeated text rules into mechanical gates) in plain language.
2. Ask me 2–3 questions about my current AI tools and workflow, then tailor a minimal version I can start using today.
```

---

## The Core Idea: Dual-Loop RSI

What actually makes an AI team smarter over time is not an ever-growing wall of prompt rules — it is **one fast loop and one slow loop**:

### Loop 1: Event-Driven Reflection (Learn While Context Is Hot)
Never run ritual retrospectives when everything went smoothly. Trigger Loop 1 **only on real friction** (an incident, a rollback, ≥2 rework rounds, an explicit correction from you, or a painful cross-Bot handoff):
1. **Find the real miss, not a polite apology**: What did the Bot see? Where did it go wrong? Why did existing checks miss it?
2. **Prefer a mechanical gate over another text rule**: If a mistake is reproducible, add a minimal fail-before / pass-after test or script check first. Only update a local `SKILL.md` when a mechanical check is not possible, and log **one structured line** (`event:<id> | rule:<slug>`) in `memory/rsi-log.md`.
3. **One-round factual peer review while context is hot**: When two Bots fumble a handoff, have only those two Bots exchange **one** blunt, fact-only round (`keep / change / boundary ownership`) and update their local skills immediately — never drag old threads up weeks later.

### Loop 2: Biweekly Read-Only Audit & Pruning (Subtract Before You Bloat)
Every 14 days, a governance Bot (e.g., PM) runs a **zero-token Python precheck script** to quietly read all Bots' `SOUL.md`, `MEMORY.md`, `skills/`, and `memory/rsi-log.md` — without interrupting other Bots — and does three things:
1. **Catch drift and zombie rules**: Spot contradictory conventions across Bots and bloated or unused rules (zero triggers in 30 days) and propose deleting them.
2. **Promote repeated text rules into mechanical gates**: If the same text rule fails `≥ 2` times inside 14 days, stop trusting prose reminders — propose turning it into a script/test/CI check and **delete the text rule**.
3. **Deliver one half-screen decision card**: Bother the human at most once every two weeks with a crisp keep/prune/promote card.

> **Built-in Kill Criteria**: If two consecutive biweekly audits fail to produce at least one real pruned rule or one mechanical gate that prevents repeat rework, downgrade the cadence to monthly or shut it off. Never keep ceremony for ceremony's sake.

---

## 4 Everyday Habits That Keep a Multi-Bot Team Smooth

Alongside Dual-Loop RSI, this kit packages four high-leverage habits from daily multi-Bot work:

1. **One Shared Blackboard (SSOT)**: Shared rules and system maps live in one maintainer-owned, team-read-only folder (`shared/`). Change once, everyone stays aligned. Never put secrets there.
2. **Write-vs-Verify Separation**: The context that writes code or specs never self-approves; send work through independent blind review and read-only UX verification before merge.
3. **Low-Noise Async Protocol**: Say nothing (`NO_REPLY`) when nobody is waiting; prefix chat updates with traffic lights (`✅ Done` / `🔔 Needs your decision` / `🚨 Alert`); put real human choices on structured decision cards (`Needs you`) instead of burying them in chat.
4. **No Ghost Backlog**: Every cross-Bot request carries `Closes-Item: #<id>` so finished work closes cleanly, backed by a weekly zero-token backlog sweeper (`sweep_ghost_items.py`) that flags stale cards.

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

> **Language & Customization Note**: Templates under `templates/` and `docs/PLAYBOOK.md` default to Chinese (`zh-CN`) and include 3 starter roles (`PM`, `CTO`, `Ops`). For a minimal 2-Bot start, remove `ops` from your copied manifest; for English teams, translate the short template files once before bootstrapping. Read [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the exact split between machine-enforced scripts vs. team conventions, and [docs/PLAYBOOK.md](docs/PLAYBOOK.md) for the full operational manual.

---

## Repository Layout

| Path | Purpose |
| :--- | :--- |
| `README.md` / `README.zh-CN.md` | English & Simplified Chinese overview, motivation, and quickstart |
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
