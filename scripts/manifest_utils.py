#!/usr/bin/env python3
"""Shared manifest loader & strict validator for all orca-bot-rsi scripts (stdlib only)."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

SAFE_SEGMENT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
RESERVED_ROOT_NAMES = {"team.manifest.json"}


def _validate_rel_dir(raw: Any, field: str) -> Path:
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError(f"Manifest paths.{field} must be a non-empty relative path string")
    p = Path(raw)
    if p.is_absolute() or ".." in p.parts or any(part.startswith(".") for part in p.parts):
        raise ValueError(f"Manifest paths.{field} must be a safe non-hidden relative path: {raw!r}")
    if p.parts and p.parts[0].lower() in RESERVED_ROOT_NAMES:
        raise ValueError(f"Manifest paths.{field} conflicts with reserved file name: {raw!r}")
    return p


def _validate_str_list(raw: Any, field: str) -> list[str]:
    if raw is None:
        return []
    if not isinstance(raw, list) or not all(isinstance(x, str) and x.strip() for x in raw):
        raise ValueError(f"Manifest {field} must be a list of non-empty strings")
    return [x.strip() for x in raw]


def _paths_overlap_ci(a: Path, b: Path) -> bool:
    pa = tuple(part.lower() for part in a.parts)
    pb = tuple(part.lower() for part in b.parts)
    return pa == pb or pa[: len(pb)] == pb or pb[: len(pa)] == pa


def load_and_validate_manifest(manifest_path: Path) -> dict[str, Any]:
    if not manifest_path.is_file():
        raise ValueError(f"Manifest file not found: {manifest_path}")
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Manifest root must be a JSON object")
    if data.get("schema_version") != 1:
        raise ValueError(f"Unsupported manifest schema_version: {data.get('schema_version')!r}")

    paths_cfg = data.get("paths") or {}
    if not isinstance(paths_cfg, dict):
        raise ValueError("Manifest 'paths' must be an object")
    shared_rel = _validate_rel_dir(paths_cfg.get("shared_dir", "shared"), "shared_dir")
    bots_rel = _validate_rel_dir(paths_cfg.get("bots_dir", "bots"), "bots_dir")
    if _paths_overlap_ci(shared_rel, bots_rel):
        raise ValueError(f"Manifest shared_dir ({shared_rel}) and bots_dir ({bots_rel}) must not overlap")

    bots = data.get("bots")
    if not isinstance(bots, list) or not bots:
        raise ValueError("Manifest must declare a non-empty 'bots' list")

    seen_ids_ci: set[str] = set()
    seen_names_ci: set[str] = set()
    normalized_bots: list[dict[str, Any]] = []
    for idx, bot in enumerate(bots):
        if not isinstance(bot, dict):
            raise ValueError(f"Manifest bots[{idx}] must be an object")
        bid = bot.get("id")
        if not isinstance(bid, str) or not SAFE_SEGMENT_RE.match(bid):
            raise ValueError(f"Invalid bots[{idx}].id (must match {SAFE_SEGMENT_RE.pattern}): {bid!r}")
        name = bot.get("name", bid)
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"Invalid bots[{idx}].name: {name!r}")
        name = name.strip()
        # Reject case-insensitive duplicates so macOS/Windows case-insensitive filesystems cannot collide
        if bid.lower() in seen_ids_ci:
            raise ValueError(f"Duplicate (or case-colliding) bot id: {bid!r}")
        if name.lower() in seen_names_ci:
            raise ValueError(f"Duplicate (or case-colliding) bot name: {name!r}")
        seen_ids_ci.add(bid.lower())
        seen_names_ci.add(name.lower())

        skills = _validate_str_list(bot.get("skills"), f"bots[{idx}].skills")
        seen_sk_ci: set[str] = set()
        for sk in skills:
            if not SAFE_SEGMENT_RE.match(sk):
                raise ValueError(f"Invalid skill name in bots[{idx}].skills: {sk!r}")
            if sk.lower() in seen_sk_ci:
                raise ValueError(f"Duplicate skill name in bots[{idx}].skills: {sk!r}")
            seen_sk_ci.add(sk.lower())
        never = _validate_str_list(bot.get("never"), f"bots[{idx}].never")
        role = bot.get("role", "")
        if not isinstance(role, str):
            raise ValueError(f"Manifest bots[{idx}].role must be a string")

        normalized_bots.append({
            "id": bid,
            "name": name,
            "role": role.strip(),
            "never": never,
            "skills": skills,
        })

    data = dict(data)
    data["paths"] = {"shared_dir": shared_rel.as_posix(), "bots_dir": bots_rel.as_posix()}
    data["bots"] = normalized_bots
    return data
