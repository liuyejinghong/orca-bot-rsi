# Changelog

All notable changes to `orca-bot-rsi` are documented here.

## [0.1.0] - 2026-12-28

### Added
- **Unified Manifest & Shared Validator** (`team.manifest.example.json`, `scripts/manifest_utils.py`): centralizes declared roles, bloat caps, clause-level drift rules, 14-day anchor-Monday schedule, Loop-1 recurrence window, and backlog SLAs.
- **Operational Playbook & Architecture Docs** (`docs/PLAYBOOK.md`, `docs/ARCHITECTURE.md`, `docs/SANITIZATION_CHECKLIST.md`): sanitized multi-Bot Orca collaboration handbook, clear split between machine-checked scripts and team conventions, and Dual-Loop RSI methodology.
- **Ready-to-Use Templates** (`templates/shared/`, `templates/bot/`, `templates/skills/`): Shared Blackboard SSOT (`README.md`, `TEAM_RULES.md`, `SYSTEM_MAP.md`), Bot home templates (`SOUL.md` with computed relative blackboard link, `MEMORY.md`, structured `memory/rsi-log.md`), and 3 reusable SOP skills (`bounded-brief`, `pre-delivery-ux-qa`, `biweekly-rsi-audit`).
- **Zero-Dependency Python Stdlib Toolkit** (`scripts/`):
  - `init_workspace.py`: standalone demo/staging scaffolder with pre-write atomic validation and `--dry-run`.
  - `audit_drift.py`: bidirectional completeness, bloat, clause-level drift & Loop-1 recurrence auditor with 14-day anchor-Monday `--biweekly` and `--precheck`.
  - `sweep_ghost_items.py`: paginated Orca CLI (`--cursor`) backlog sweeper supporting 13-digit ms epoch timestamps, partial-error reporting, redacted output, `--mock-json`, and `--precheck`.
  - `check_sanitization.py`: pre-publish leak scanner covering files, bytecode/binary artifacts, filenames, RFC1918/CGNAT IPs, and git commit emails (`--check-git`).
- **Offline Stdlib Unit Test Suite** (`tests/test_toolkit.py`): covers scaffolding, bidirectional completeness, Loop-1 recurrence deduplication, cross-year 14-day biweekly cadence, real Orca 2-page ms-epoch JSON envelopes, partial errors, and redacted sanitization checks.
