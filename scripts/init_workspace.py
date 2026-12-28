#!/usr/bin/env python3
"""Idempotent offline workspace scaffolder driven by team.manifest.json (stdlib only).

Safety rules:
- Designed for standalone demo or staging directories (never overwrites existing files).
- Pre-validates every source template, bot id, skill name, ancestor path type, and case-insensitive
  destination uniqueness inside target_root BEFORE creating any file on disk.
- Does not generate or modify Orca-managed runtime metadata (`bot.json`).
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path

from manifest_utils import load_and_validate_manifest

REPO_ROOT = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = REPO_ROOT / "templates"


def _validate_target_path(root: Path, dest: Path) -> None:
    resolved_root = root.resolve()
    resolved_dest = dest.resolve()
    if resolved_dest != resolved_root and resolved_root not in resolved_dest.parents:
        raise ValueError(f"Planned output path escapes target_root: {dest}")
    # Ensure no existing ancestor inside target_root is a regular file (prevents mid-run NotADirectoryError)
    cur = dest.parent
    while True:
        if cur.exists() and not cur.is_dir():
            raise ValueError(f"Planned directory ancestor is an existing non-directory file: {cur}")
        if cur.resolve() == resolved_root or cur.parent == cur:
            break
        cur = cur.parent
    if dest.exists() and dest.is_dir():
        raise ValueError(f"Planned file destination is an existing directory: {dest}")


def _render_system_map(manifest: dict) -> str:
    tpl = (TEMPLATES_DIR / "shared" / "SYSTEM_MAP.md").read_text(encoding="utf-8")
    rows = []
    for bot in manifest["bots"]:
        never_summary = "；".join(bot["never"][:2]) if bot["never"] else "严守岗位边界"
        rows.append(f"| **{bot['name']}** (`{bot['id']}`) | {bot['role'] or '—'} | {never_summary} |")
    return tpl.replace("{{ROLE_TABLE_ROWS}}", "\n".join(rows))


def plan_workspace(manifest_path: Path, target_root: Path) -> list[tuple[Path, str]]:
    if target_root.exists() and not target_root.is_dir():
        raise ValueError(f"target_root exists and is not a directory: {target_root}")

    manifest = load_and_validate_manifest(manifest_path)
    shared_dir = target_root / manifest["paths"]["shared_dir"]
    bots_dir = target_root / manifest["paths"]["bots_dir"]

    shared_tpl = TEMPLATES_DIR / "shared"
    soul_tpl = (TEMPLATES_DIR / "bot" / "SOUL.md").read_text(encoding="utf-8")
    mem_tpl = (TEMPLATES_DIR / "bot" / "MEMORY.md").read_text(encoding="utf-8")
    rsi_tpl = (TEMPLATES_DIR / "bot" / "memory" / "rsi-log.md").read_text(encoding="utf-8")

    planned: list[tuple[Path, str]] = []
    seen_paths_ci: set[str] = set()
    planned_dirs_ci: set[str] = set()

    def add_plan(dest: Path, content: str) -> None:
        _validate_target_path(target_root, dest)
        key = str(dest.resolve()).lower()
        if key in seen_paths_ci or key in planned_dirs_ci:
            raise ValueError(f"Conflicting output path in plan: {dest}")
        cur = dest.parent.resolve()
        root_res = target_root.resolve()
        while cur != root_res and cur.parent != cur:
            ck = str(cur).lower()
            if ck in seen_paths_ci:
                raise ValueError(f"Directory conflicts with planned file path: {cur}")
            planned_dirs_ci.add(ck)
            cur = cur.parent
        seen_paths_ci.add(key)
        planned.append((dest, content))

    # 1. Shared blackboard files
    for src in sorted(shared_tpl.glob("*.md")):
        if src.name == "SYSTEM_MAP.md":
            add_plan(shared_dir / src.name, _render_system_map(manifest))
        else:
            add_plan(shared_dir / src.name, src.read_text(encoding="utf-8"))

    # 2. Bot homes (no runtime bot.json; dynamic relative link to shared/README.md)
    shared_index = shared_dir / "README.md"
    for bot in manifest["bots"]:
        bdir = bots_dir / bot["id"]
        rel_shared = Path(os.path.relpath(shared_index, bdir)).as_posix()
        never_md = "\n".join(f"- {item}" for item in bot["never"]) if bot["never"] else "- 严守岗位边界。"
        soul_rendered = (
            soul_tpl.replace("{{SHARED_README_REL}}", rel_shared)
            .replace("{{BOT_NAME}}", bot["name"])
            .replace("{{BOT_ROLE}}", bot["role"])
            .replace("{{BOT_NEVER_LIST}}", never_md)
        )
        add_plan(bdir / "SOUL.md", soul_rendered)
        add_plan(bdir / "MEMORY.md", mem_tpl)
        add_plan(bdir / "memory" / "rsi-log.md", rsi_tpl)

        for skill_name in bot["skills"]:
            src_skill = TEMPLATES_DIR / "skills" / skill_name / "SKILL.md"
            if not src_skill.is_file():
                raise ValueError(f"Unknown template skill {skill_name!r} referenced by bot {bot['id']!r}")
            add_plan(bdir / "skills" / skill_name / "SKILL.md", src_skill.read_text(encoding="utf-8"))

    # 3. Copy manifest snapshot into target_root if distinct
    dest_manifest = target_root / "team.manifest.json"
    if manifest_path.resolve() != dest_manifest.resolve():
        add_plan(dest_manifest, manifest_path.read_text(encoding="utf-8"))

    return planned


def init_workspace(manifest_path: Path, target_root: Path, *, dry_run: bool = False) -> list[str]:
    planned = plan_workspace(manifest_path, target_root)
    actions: list[str] = []
    for dest, content in planned:
        if dest.exists():
            actions.append(f"skip (exists): {dest}")
            continue
        actions.append(f"create: {dest}")
        if not dry_run:
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(content, encoding="utf-8")
    return actions


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Scaffold a standalone demo or staging multi-Bot workspace from team.manifest.json"
    )
    parser.add_argument("--manifest", type=Path, required=True, help="Path to team.manifest.json")
    parser.add_argument(
        "--target-root",
        type=Path,
        required=True,
        help="Target standalone directory (e.g. /tmp/orca-bot-rsi-demo; existing files are never overwritten)",
    )
    parser.add_argument("--dry-run", action="store_true", help="Print planned actions without writing files")
    args = parser.parse_args(argv)

    actions = init_workspace(args.manifest, args.target_root, dry_run=args.dry_run)
    mode = "DRY-RUN" if args.dry_run else "APPLIED"
    print(f"[{mode}] {len(actions)} action(s):")
    for act in actions:
        print(f"  - {act}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
