#!/usr/bin/env python3
"""Manifest-driven, read-only, zero-token Loop-2 RSI drift, completeness & recurrence auditor (stdlib only).

Exit codes:
  Default report mode: 0 (non-zero on CLI/manifest error)
  --precheck mode (for Orca Automations):
    0 -> Findings detected (wake governance Bot to produce a pruning decision card)
    1 -> Clean or off-week (0 LLM tokens consumed)
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
from pathlib import Path
from typing import Any

from manifest_utils import load_and_validate_manifest

LINK_RE = re.compile(r"`([^`\n]*README\.md)`")
# Supports ASCII & Unicode rule/event slugs (no whitespace or pipe)
RSI_LINE_RE = re.compile(
    r"^\s*-\s*(\d{4}-\d{2}-\d{2})\s*\|\s*event:([^\s|]+)\s*\|\s*rule:([^\s|]+)\s*\|"
)


def _compile_rules(manifest: dict[str, Any]) -> list[dict[str, Any]]:
    compiled: list[dict[str, Any]] = []
    for raw in manifest.get("drift_rules") or []:
        compiled.append({
            "code": str(raw["code"]),
            "regex": re.compile(raw["regex"]),
            "description": str(raw.get("description") or raw["code"]),
            "allowlist": re.compile(raw["allowlist_regex"]) if raw.get("allowlist_regex") else None,
        })
    return compiled


def _scan_text_rules(text: str, rel_file: str, scope: str, rules: list[dict[str, Any]], findings: list[dict[str, Any]]) -> None:
    """Span-level allowlist matching: only exempt a hit whose exact span lies inside a tight allowlist match."""
    for idx, line in enumerate(text.splitlines(), 1):
        for rule in rules:
            matches = list(rule["regex"].finditer(line))
            if not matches:
                continue
            allow_spans = [(am.start(), am.end()) for am in rule["allowlist"].finditer(line)] if rule["allowlist"] else []
            has_unexempted = False
            for m in matches:
                if any(a_start <= m.start() and m.end() <= a_end for a_start, a_end in allow_spans):
                    continue
                has_unexempted = True
                break
            if has_unexempted:
                findings.append({
                    "scope": scope,
                    "file": f"{rel_file}:{idx}",
                    "code": rule["code"],
                    "desc": rule["description"],
                })


def _collect_rsi_events(
    rsi_log: Path,
    *,
    ref_date: dt.date,
    window_days: int,
    global_rule_events: dict[str, set[str]],
    global_rule_sources: dict[str, set[str]],
    scope: str,
) -> None:
    """Collect distinct event IDs per rule globally across all Bots within exact inclusive window_days."""
    # Exact inclusive window: e.g. window_days=14 ending on ref_date covers [ref_date - 13d, ref_date]
    cutoff = ref_date - dt.timedelta(days=max(0, window_days - 1))
    for line in rsi_log.read_text(encoding="utf-8", errors="ignore").splitlines():
        m = RSI_LINE_RE.match(line)
        if not m:
            continue
        try:
            ev_date = dt.date.fromisoformat(m.group(1))
        except ValueError:
            continue
        if ev_date < cutoff or ev_date > ref_date:
            continue
        ev_id, rule_id = m.group(2), m.group(3)
        global_rule_events.setdefault(rule_id, set()).add(ev_id)
        global_rule_sources.setdefault(rule_id, set()).add(scope)


def is_biweekly_due(ref_date: dt.date, anchor_monday_str: str) -> bool:
    """True every 14 days aligned to an anchor Monday (immune to 53-week ISO year boundaries)."""
    anchor = dt.date.fromisoformat(anchor_monday_str)
    ref_monday = ref_date - dt.timedelta(days=ref_date.weekday())
    anchor_monday = anchor - dt.timedelta(days=anchor.weekday())
    delta_weeks = (ref_monday - anchor_monday).days // 7
    return (delta_weeks % 2) == 0


def audit_workspace(
    manifest_path: Path,
    target_root: Path,
    *,
    ref_date: dt.date | None = None,
) -> dict[str, Any]:
    if not target_root.is_dir():
        raise ValueError(f"Target root directory does not exist: {target_root}")

    today = ref_date or dt.date.today()
    manifest = load_and_validate_manifest(manifest_path)
    shared_rel = manifest["paths"]["shared_dir"]
    bots_rel = manifest["paths"]["bots_dir"]
    shared_dir = target_root / shared_rel
    bots_dir = target_root / bots_rel
    expected_shared_index = (shared_dir / "README.md").resolve()

    bloat = manifest.get("bloat_thresholds", {})
    max_soul = int(bloat.get("max_soul_lines", 120))
    max_mem = int(bloat.get("max_memory_lines", 80))
    max_skill = int(bloat.get("max_skill_lines", 100))
    require_rsi = bool(bloat.get("require_rsi_log_for_skilled_bots", True))

    rec = manifest.get("rsi_recurrence", {})
    window_days = int(rec.get("window_days", 14))
    min_events = int(rec.get("min_distinct_events", 2))

    rules = _compile_rules(manifest)
    findings: list[dict[str, Any]] = []
    scanned_bots: list[dict[str, Any]] = []
    global_rule_events: dict[str, set[str]] = {}
    global_rule_sources: dict[str, set[str]] = {}

    # 1. Shared blackboard completeness & drift scan
    if not shared_dir.is_dir():
        findings.append({
            "scope": "shared",
            "file": shared_rel,
            "code": "MISSING_SHARED_BLACKBOARD",
            "desc": "Shared blackboard directory is missing",
        })
    else:
        for req_name in ("README.md", "TEAM_RULES.md", "SYSTEM_MAP.md"):
            if not (shared_dir / req_name).is_file():
                findings.append({
                    "scope": "shared",
                    "file": f"{shared_rel}/{req_name}",
                    "code": "MISSING_SHARED_FILE",
                    "desc": f"Required shared blackboard file '{req_name}' is missing",
                })
        for md in sorted(shared_dir.glob("*.md")):
            _scan_text_rules(
                md.read_text(encoding="utf-8", errors="ignore"),
                f"{shared_rel}/{md.name}",
                "shared",
                rules,
                findings,
            )

    # 2. Bidirectional bot check: manifest -> disk AND disk -> manifest
    if not bots_dir.is_dir():
        findings.append({
            "scope": "bots",
            "file": bots_rel,
            "code": "MISSING_BOTS_DIR",
            "desc": "Declared bots directory is missing",
        })
        return {
            "system_version": manifest.get("system_version", "unknown"),
            "scanned_bots": scanned_bots,
            "finding_count": len(findings),
            "findings": findings,
        }

    declared_by_id = {b["id"]: b for b in manifest["bots"]}
    disk_dirs = {p.name: p for p in sorted(bots_dir.iterdir()) if p.is_dir() and not p.name.startswith(".")}

    for disk_name in sorted(disk_dirs):
        if disk_name not in declared_by_id:
            findings.append({
                "scope": disk_name,
                "file": f"{bots_rel}/{disk_name}",
                "code": "UNMANAGED_BOT_DIR",
                "desc": "Directory is not declared in manifest (verify if unmanaged or retired)",
            })

    for bot_id, bot in declared_by_id.items():
        bot_name = bot["name"]
        bdir = disk_dirs.get(bot_id)
        if bdir is None:
            findings.append({
                "scope": bot_name,
                "file": f"{bots_rel}/{bot_id}",
                "code": "MISSING_BOT_DIR",
                "desc": "Declared bot directory is missing on disk",
            })
            continue

        soul = bdir / "SOUL.md"
        mem = bdir / "MEMORY.md"
        rsi_log = bdir / "memory" / "rsi-log.md"
        skills_dir = bdir / "skills"
        skill_files = sorted(skills_dir.glob("*/SKILL.md")) if skills_dir.is_dir() else []

        if not soul.is_file():
            findings.append({
                "scope": bot_name,
                "file": f"{bots_rel}/{bot_id}/SOUL.md",
                "code": "MISSING_REQUIRED_FILE",
                "desc": "Required SOUL.md is missing",
            })
        if not mem.is_file():
            findings.append({
                "scope": bot_name,
                "file": f"{bots_rel}/{bot_id}/MEMORY.md",
                "code": "MISSING_REQUIRED_FILE",
                "desc": "Required MEMORY.md is missing",
            })

        for declared_skill in bot["skills"]:
            sk_path = skills_dir / declared_skill / "SKILL.md"
            if not sk_path.is_file():
                findings.append({
                    "scope": bot_name,
                    "file": f"{bots_rel}/{bot_id}/skills/{declared_skill}/SKILL.md",
                    "code": "MISSING_DECLARED_SKILL",
                    "desc": f"Declared skill '{declared_skill}' is missing",
                })

        soul_text = soul.read_text(encoding="utf-8", errors="ignore") if soul.is_file() else ""
        mem_text = mem.read_text(encoding="utf-8", errors="ignore") if mem.is_file() else ""
        soul_lines = len(soul_text.splitlines())
        mem_lines = len(mem_text.splitlines())

        # Verify SOUL.md contains a link that actually resolves to manifest shared/README.md (never echo raw link text)
        if soul.is_file():
            links = LINK_RE.findall(soul_text)
            if not links:
                findings.append({
                    "scope": bot_name,
                    "file": f"{bots_rel}/{bot_id}/SOUL.md",
                    "code": "MISSING_SHARED_LINK",
                    "desc": "SOUL.md is missing a shared blackboard README.md pointer",
                })
            else:
                points_to_expected = False
                for lk in links:
                    try:
                        resolved = (bdir / lk).resolve()
                        if resolved == expected_shared_index and resolved.is_file():
                            points_to_expected = True
                            break
                    except OSError:
                        continue
                if not points_to_expected:
                    findings.append({
                        "scope": bot_name,
                        "file": f"{bots_rel}/{bot_id}/SOUL.md",
                        "code": "BROKEN_SHARED_LINK",
                        "desc": "Shared blackboard reference in SOUL.md does not resolve to the manifest shared README.md",
                    })

        scanned_bots.append({
            "id": bot_id,
            "name": bot_name,
            "soul_lines": soul_lines,
            "memory_lines": mem_lines,
            "skills": len(skill_files),
            "has_rsi_log": rsi_log.is_file(),
        })

        if soul_lines > max_soul:
            findings.append({
                "scope": bot_name,
                "file": f"{bots_rel}/{bot_id}/SOUL.md",
                "code": "SOUL_BLOAT",
                "desc": f"SOUL.md exceeds {max_soul} lines ({soul_lines})",
            })
        if mem_lines > max_mem:
            findings.append({
                "scope": bot_name,
                "file": f"{bots_rel}/{bot_id}/MEMORY.md",
                "code": "MEMORY_BLOAT",
                "desc": f"MEMORY.md exceeds {max_mem} lines ({mem_lines})",
            })
        if require_rsi and (skill_files or bot["skills"]) and not rsi_log.is_file():
            findings.append({
                "scope": bot_name,
                "file": f"{bots_rel}/{bot_id}/memory/rsi-log.md",
                "code": "MISSING_RSI_LOG",
                "desc": "Bot has skills but is missing memory/rsi-log.md",
            })

        if rsi_log.is_file():
            _collect_rsi_events(
                rsi_log,
                ref_date=today,
                window_days=window_days,
                global_rule_events=global_rule_events,
                global_rule_sources=global_rule_sources,
                scope=bot_name,
            )

        for sk in skill_files:
            sk_lines = len(sk.read_text(encoding="utf-8", errors="ignore").splitlines())
            if sk_lines > max_skill:
                findings.append({
                    "scope": bot_name,
                    "file": f"{bots_rel}/{bot_id}/skills/{sk.parent.name}/SKILL.md",
                    "code": "SKILL_BLOAT",
                    "desc": f"Skill '{sk.parent.name}' exceeds {max_skill} lines ({sk_lines})",
                })

        for f in [p for p in (soul, mem) if p.is_file()] + skill_files:
            rel = f"{bots_rel}/{bot_id}/{f.relative_to(bdir).as_posix()}"
            _scan_text_rules(f.read_text(encoding="utf-8", errors="ignore"), rel, bot_name, rules, findings)

    # 3. Global cross-Bot Loop-1 recurrence check (deduplicated by event:<id> across all Bots)
    for rule_id, events in sorted(global_rule_events.items()):
        if len(events) >= min_events:
            sources = sorted(global_rule_sources.get(rule_id, set()))
            scope_label = sources[0] if len(sources) == 1 else "team"
            findings.append({
                "scope": scope_label,
                "file": f"rsi-log({','.join(sources)})",
                "code": "RECURRING_RSI_RULE",
                "desc": f"Rule '{rule_id}' recurred across {len(events)} distinct event(s) in last {window_days}d (promote to mechanical gate)",
            })

    return {
        "system_version": manifest.get("system_version", "unknown"),
        "scanned_bots": scanned_bots,
        "finding_count": len(findings),
        "findings": findings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Manifest-driven Loop-2 RSI drift, completeness & recurrence auditor")
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--target-root", type=Path, required=True)
    parser.add_argument("--biweekly", action="store_true", help="Only evaluate on due 14-day anchor weeks in --precheck mode")
    parser.add_argument("--today", type=str, default="", help="Override YYYY-MM-DD (strict ISO date) for deterministic testing")
    parser.add_argument("--json", action="store_true", dest="as_json")
    parser.add_argument("--precheck", action="store_true", help="Exit 0 when findings > 0, else 1")
    args = parser.parse_args(argv)

    ref_date = dt.date.fromisoformat(args.today) if args.today else dt.date.today()
    manifest = load_and_validate_manifest(args.manifest)

    if args.biweekly and args.precheck:
        anchor = str((manifest.get("schedule") or {}).get("biweekly_anchor_monday", "2026-01-05"))
        if not is_biweekly_due(ref_date, anchor):
            return 1

    result = audit_workspace(args.manifest, args.target_root, ref_date=ref_date)
    if args.as_json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"Scanned {len(result['scanned_bots'])} bot(s); findings={result['finding_count']}")
        for item in result["findings"]:
            print(f"- [{item['code']}] {item['scope']} ({item['file']}): {item['desc']}")

    if args.precheck:
        return 0 if result["finding_count"] > 0 else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
