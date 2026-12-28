#!/usr/bin/env python3
"""Manifest-driven, zero-token ghost-card sweeper for Orca Bot Items (stdlib only).

Hardened behavior:
- Supports real Orca CLI JSON envelopes (`{ok, result: {items, nextCursor}}`) with full `--cursor` pagination.
- Flags `PAGINATION_LOOP` and `PAGINATION_TRUNCATED` instead of silently reporting clean on incomplete reads.
- Parses 13-digit ms epoch ints, 10-digit sec ints, and ISO-8601 strings; isolates malformed rows/timestamps.
- Enforces total per-bot deadline across pages.
- Privacy-safe output: emits only enumerated error codes, bot name, item number, finding code, and age
  (never raw item titles, CLI stderr text, or local executable paths).

Exit codes:
  Default report mode: 0 (non-zero on CLI/validation error)
  --precheck mode:
    0 -> Stale items, cap violations, malformed rows, or collection errors need governance review
    1 -> Verified clean across all declared bots (0 LLM tokens consumed)
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import time
from pathlib import Path
from typing import Any

from manifest_utils import load_and_validate_manifest

CLOSED_STATUSES = {"done", "canceled", "cancelled"}
# Explicit priority/incident markers only (avoids false positives on words like "incidentally" or "事故复盘模板")
P0_TAG_RE = re.compile(r"(\[P0\]|(?<![A-Za-z0-9])P0(?![A-Za-z0-9])|\[故障\]|\[INCIDENT\])", re.IGNORECASE)


class CollectionFailure(Exception):
    """Structured error carrying only a safe enumerated error code (no raw stderr/path leakage)."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def parse_timestamp(raw: Any) -> dt.datetime | None:
    """Parse Orca 13-digit ms epoch int, 10-digit sec epoch int/float, or ISO-8601 string (naive -> UTC)."""
    if raw is None or isinstance(raw, bool):
        return None
    if isinstance(raw, (int, float)):
        try:
            val = float(raw)
            if val <= 0:
                return None
            sec = val / 1000.0 if val >= 1e11 else val
            return dt.datetime.fromtimestamp(sec, tz=dt.timezone.utc)
        except (OverflowError, OSError, ValueError):
            return None
    if isinstance(raw, str):
        s = raw.strip()
        if not s:
            return None
        if s.isdigit():
            if len(s) > 20:
                return None
            try:
                return parse_timestamp(int(s))
            except (OverflowError, ValueError):
                return None
        try:
            parsed = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=dt.timezone.utc)
            return parsed.astimezone(dt.timezone.utc)
        except (OverflowError, OSError, ValueError):
            return None
    return None


def _extract_page(payload: Any) -> tuple[list[Any], str | None]:
    if not isinstance(payload, dict):
        raise CollectionFailure("INVALID_ENVELOPE")
    if payload.get("ok") is False:
        raise CollectionFailure("CLI_OK_FALSE")
    res = payload.get("result")
    if isinstance(res, dict) and isinstance(res.get("items"), list):
        nxt = res.get("nextCursor")
        return res["items"], (str(nxt) if nxt else None)
    if isinstance(payload.get("items"), list):
        nxt = payload.get("nextCursor")
        return payload["items"], (str(nxt) if nxt else None)
    raise CollectionFailure("INVALID_ENVELOPE")


def fetch_bot_items_live(orca_cmd: str, bot_name: str, *, timeout_sec: int = 15, max_pages: int = 20) -> list[Any]:
    collected: list[Any] = []
    cursor: str | None = None
    seen_cursors: set[str] = set()
    deadline = time.monotonic() + max(1, timeout_sec)

    for _ in range(max_pages):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise CollectionFailure("CLI_TIMEOUT")
        cmd = [orca_cmd, "bot", "item", "list", "--bot", bot_name, "--json"]
        if cursor:
            cmd.extend(["--cursor", cursor])
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=remaining, check=False)
        except subprocess.TimeoutExpired as exc:
            raise CollectionFailure("CLI_TIMEOUT") from exc
        except OSError as exc:
            raise CollectionFailure("CLI_EXEC_ERROR") from exc

        if proc.returncode != 0:
            raise CollectionFailure(f"CLI_EXIT_{proc.returncode}")
        try:
            payload = json.loads(proc.stdout)
        except json.JSONDecodeError as exc:
            raise CollectionFailure("INVALID_JSON") from exc

        page_items, next_cursor = _extract_page(payload)
        collected.extend(page_items)
        if not next_cursor:
            return collected
        if next_cursor in seen_cursors:
            raise CollectionFailure("PAGINATION_LOOP")
        seen_cursors.add(next_cursor)
        cursor = next_cursor

    # Exhausted max_pages while server still reported a nextCursor -> incomplete read
    raise CollectionFailure("PAGINATION_TRUNCATED")


def evaluate_items(
    manifest: dict[str, Any],
    items_by_bot: dict[str, list[Any]],
    *,
    collection_errors: dict[str, str] | None = None,
    now: dt.datetime | None = None,
) -> dict[str, Any]:
    now_dt = now or dt.datetime.now(dt.timezone.utc)
    sla = manifest.get("ghost_item_sla_hours", {})
    p0_h = float(sla.get("p0_or_incident", 24))
    waiting_h = float(sla.get("waiting_review", sla.get("waiting_without_worker", 48)))
    planned_h = float(sla.get("planned_stale", 168))
    max_active = int(manifest.get("governance", {}).get("max_active_items_per_bot", 6))

    findings: list[dict[str, Any]] = []
    counts: dict[str, int] = {}
    errors = dict(collection_errors or {})

    for bot_name, err_code in sorted(errors.items()):
        findings.append({
            "bot": bot_name,
            "code": "COLLECTION_ERROR",
            "item": None,
            "desc": f"Collection failed with error_code={err_code}",
        })

    for bot_name, items in items_by_bot.items():
        if not isinstance(items, list):
            findings.append({
                "bot": bot_name,
                "code": "INVALID_ITEM_ROW",
                "item": None,
                "desc": "Items payload for bot is not a list",
            })
            continue

        active_dicts: list[dict[str, Any]] = []
        for idx, row in enumerate(items):
            if not isinstance(row, dict):
                findings.append({
                    "bot": bot_name,
                    "code": "INVALID_ITEM_ROW",
                    "item": None,
                    "desc": f"Malformed non-object item entry at index {idx}",
                })
                continue
            if str(row.get("status", "")).lower() not in CLOSED_STATUSES:
                active_dicts.append(row)

        counts[bot_name] = len(active_dicts)
        if len(active_dicts) > max_active:
            findings.append({
                "bot": bot_name,
                "code": "ACTIVE_CAP_EXCEEDED",
                "item": None,
                "desc": f"Active item count {len(active_dicts)} exceeds cap={max_active}",
            })

        for it in active_dicts:
            status = str(it.get("status", "")).lower()
            title = str(it.get("title", ""))
            raw_ts = (
                it.get("lastActivityAt")
                if it.get("lastActivityAt") is not None
                else it.get("updatedAt")
                if it.get("updatedAt") is not None
                else it.get("updated_at")
                if it.get("updated_at") is not None
                else it.get("createdAt")
                if it.get("createdAt") is not None
                else it.get("created_at")
            )
            activity_dt = parse_timestamp(raw_ts)
            if activity_dt is None:
                findings.append({
                    "bot": bot_name,
                    "code": "INVALID_TIMESTAMP",
                    "item": it.get("number"),
                    "desc": "Missing or unparseable activity timestamp",
                })
                continue

            age_h = max(0.0, (now_dt - activity_dt).total_seconds() / 3600.0)
            if P0_TAG_RE.search(title) and age_h > p0_h:
                findings.append({
                    "bot": bot_name,
                    "code": "STALE_P0_OR_INCIDENT",
                    "item": it.get("number"),
                    "age_hours": round(age_h, 1),
                    "desc": f"P0/Incident item inactive for {age_h:.1f}h (>{p0_h:.0f}h)",
                })
            elif status == "waiting" and age_h > waiting_h:
                findings.append({
                    "bot": bot_name,
                    "code": "STALE_WAITING_REVIEW",
                    "item": it.get("number"),
                    "age_hours": round(age_h, 1),
                    "desc": f"Waiting item inactive for {age_h:.1f}h (>{waiting_h:.0f}h)",
                })
            elif status == "planned" and age_h > planned_h:
                findings.append({
                    "bot": bot_name,
                    "code": "STALE_PLANNED",
                    "item": it.get("number"),
                    "age_hours": round(age_h, 1),
                    "desc": f"Planned item inactive for {age_h:.1f}h (>{planned_h:.0f}h)",
                })

    return {
        "status": "partial_error" if errors else "ok",
        "active_counts": counts,
        "collection_errors": errors,
        "finding_count": len(findings),
        "findings": findings,
    }


def _load_mock_fixture(mock_path: Path) -> dict[str, list[Any]]:
    raw = json.loads(mock_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("Mock fixture must map bot_name -> list of items or Orca CLI page(s)")
    out: dict[str, list[Any]] = {}
    for bot_name, val in raw.items():
        if isinstance(val, list) and val and isinstance(val[0], dict) and ("result" in val[0] or "ok" in val[0]):
            merged: list[Any] = []
            for page in val:
                page_items, _ = _extract_page(page)
                merged.extend(page_items)
            out[bot_name] = merged
        elif isinstance(val, dict):
            page_items, _ = _extract_page(val)
            out[bot_name] = page_items
        elif isinstance(val, list):
            out[bot_name] = val
        else:
            raise ValueError(f"Unsupported mock payload for {bot_name}")
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Zero-token ghost-card sweeper for Orca Bot Items")
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--mock-json", type=Path, default=None, help="Offline JSON fixture (items list or Orca CLI envelopes)")
    parser.add_argument("--now", type=str, default="", help="Override timestamp (ISO-8601 or epoch ms) for deterministic testing")
    parser.add_argument("--timeout", type=int, default=15, help="Per-bot total fetch deadline in seconds")
    parser.add_argument("--max-pages", type=int, default=20, help="Maximum pagination pages per bot before flagging truncation")
    parser.add_argument("--json", action="store_true", dest="as_json")
    parser.add_argument("--precheck", action="store_true", help="Exit 0 when findings or errors > 0, else 1")
    args = parser.parse_args(argv)

    manifest = load_and_validate_manifest(args.manifest)
    now_dt: dt.datetime | None = None
    if args.now:
        now_dt = parse_timestamp(args.now)
        if now_dt is None:
            raise ValueError(f"Invalid --now timestamp: {args.now!r}")

    collection_errors: dict[str, str] = {}
    if args.mock_json:
        items_by_bot = _load_mock_fixture(args.mock_json)
    else:
        orca_cmd = os.environ.get("ORCA_CLI_COMMAND", "orca")
        items_by_bot = {}
        for bot in manifest["bots"]:
            name = bot["name"]
            try:
                items_by_bot[name] = fetch_bot_items_live(
                    orca_cmd, name, timeout_sec=args.timeout, max_pages=args.max_pages
                )
            except CollectionFailure as exc:
                collection_errors[name] = exc.code
            except Exception:
                collection_errors[name] = "UNEXPECTED_FETCH_ERROR"

    result = evaluate_items(manifest, items_by_bot, collection_errors=collection_errors, now=now_dt)

    if args.as_json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"Status={result['status']}; active_counts={result['active_counts']}; findings={result['finding_count']}")
        for f in result["findings"]:
            item_tag = f" #{f['item']}" if f.get("item") is not None else ""
            print(f"- [{f['code']}] {f['bot']}{item_tag}: {f['desc']}")

    if args.precheck:
        return 0 if result["finding_count"] > 0 else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
