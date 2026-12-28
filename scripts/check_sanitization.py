#!/usr/bin/env python3
"""Pre-publish sanitization & secret-leak guard for public governance repos (stdlib only).

Hardened guarantees:
- Fails on non-existent root, non-directory root, or 0 scanned files.
- Never skips source or test files by filename.
- Flags compiled bytecode (`.pyc`/`.pyo`), non-UTF-8 binaries, AND NUL bytes inside decodable files.
- Applies ALL built-in & custom rules to BOTH file contents and relative file paths (handles CJK-adjacent
  emails/IPv4s and single-backslash Windows user paths).
- Optionally audits `git log` author/committer emails (`--check-git`).
- Strictly redacted output: NEVER echoes matched secrets, private `--forbid` terms, or offending filenames.
"""
from __future__ import annotations

import argparse
import ipaddress
import re
import subprocess
from pathlib import Path
from typing import Any

SKIP_DIRS = {".git"}

# ASCII-boundary lookarounds that still catch CJK-adjacent tokens, sentence-ending periods, and file extensions
# while rejecting multi-segment dotted numbers like 1.2.3.4.5
IPV4_CANDIDATE_RE = re.compile(r"(?<![0-9.])(\d{1,3}(?:\.\d{1,3}){3})(?![0-9]|\.\d)")
EMAIL_RE = re.compile(r"(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]+@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,})(?![A-Za-z0-9-])")
ALLOWED_PUBLIC_EMAIL_DOMAINS = {"example.com", "example.org", "users.noreply.github.com"}

BUILTIN_LEAK_RULES: list[tuple[str, re.Pattern[str]]] = [
    ("PRIVATE_KEY", re.compile(r"BEGIN (RSA |EC |OPENSSH |PGP )?PRIVATE KEY")),
    (
        "API_TOKEN",
        re.compile(
            r"(?<![A-Za-z0-9_-])(sk-(?:proj-)?[A-Za-z0-9_-]{20,}|gh[po]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|xox[baprs]-[A-Za-z0-9-]{10,})(?![A-Za-z0-9_-])"
        ),
    ),
    (
        "LOCAL_USER_PATH",
        re.compile(r"(/Users/[A-Za-z0-9._-]+/|/home/[A-Za-z0-9._-]+/|[A-Za-z]:\\Users\\[A-Za-z0-9._-]+\\)"),
    ),
]


def _is_sensitive_ipv4(ip_str: str) -> bool:
    try:
        ip = ipaddress.IPv4Address(ip_str)
    except ValueError:
        return False
    # RFC1918 private networks (10/8, 172.16/12, 192.168/16) and RFC6598 CGNAT (0x64400000/10)
    cgnat = ipaddress.IPv4Network((0x64400000, 10))
    return ip.is_private or (ip in cgnat)


def _match_text_rules(text: str, all_rules: list[tuple[str, re.Pattern[str]]]) -> list[str]:
    matched: list[str] = []
    for label, pat in all_rules:
        if pat.search(text):
            matched.append(label)
    for em in EMAIL_RE.finditer(text):
        if em.group(1).lower() not in ALLOWED_PUBLIC_EMAIL_DOMAINS:
            matched.append("NON_EXAMPLE_EMAIL")
    for ipm in IPV4_CANDIDATE_RE.finditer(text):
        if _is_sensitive_ipv4(ipm.group(1)):
            matched.append("PRIVATE_OR_CGNAT_IP")
    return matched


def _check_git_metadata(root: Path) -> list[dict[str, Any]]:
    if not (root / ".git").exists():
        return []
    proc = subprocess.run(
        ["git", "-C", str(root), "log", "--all", "--format=%H\t%ae\t%ce"],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        return [{"rule": "GIT_LOG_ERROR", "location": ".git", "line": 0}]
    hits: list[dict[str, Any]] = []
    for row in proc.stdout.splitlines():
        parts = row.split("\t")
        if len(parts) != 3:
            continue
        sha, ae, ce = parts
        for role, email in (("author", ae), ("committer", ce)):
            m = EMAIL_RE.search(email)
            if m and m.group(1).lower() not in ALLOWED_PUBLIC_EMAIL_DOMAINS:
                hits.append({"rule": f"GIT_{role.upper()}_EMAIL", "location": f"git:{sha[:7]}", "line": 0})
    return hits


def scan_directory(
    root: Path,
    *,
    extra_forbidden: list[str] | None = None,
    check_git: bool = False,
) -> dict[str, Any]:
    if not root.is_dir():
        raise ValueError(f"Scan root is not an existing directory: {root}")

    extra_res = [
        (f"CUSTOM_FORBIDDEN_{idx + 1}", re.compile(re.escape(term), re.IGNORECASE))
        for idx, term in enumerate(extra_forbidden or [])
        if term.strip()
    ]
    all_rules = BUILTIN_LEAK_RULES + extra_res

    hits: list[dict[str, Any]] = []
    scanned_files = 0

    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        rel_parts = path.relative_to(root).parts
        if any(part in SKIP_DIRS for part in rel_parts):
            continue
        scanned_files += 1
        rel = path.relative_to(root).as_posix()

        # Check filename/path itself against ALL rules; redact path in output if path itself matched
        path_matches = _match_text_rules(rel, all_rules)
        safe_loc = f"<redacted-path:#{scanned_files}>" if path_matches else rel
        for label in path_matches:
            hits.append({"rule": f"{label}_PATH", "location": safe_loc, "line": 0})

        if path.suffix in {".pyc", ".pyo"} or "__pycache__" in rel_parts:
            hits.append({"rule": "BYTECODE_ARTIFACT", "location": safe_loc, "line": 0})
            continue

        raw_bytes = path.read_bytes()
        if b"\x00" in raw_bytes:
            hits.append({"rule": "BINARY_OR_NUL_FILE", "location": safe_loc, "line": 0})
            continue

        try:
            text = raw_bytes.decode("utf-8")
        except UnicodeDecodeError:
            hits.append({"rule": "UNEXPECTED_BINARY", "location": safe_loc, "line": 0})
            continue

        for idx, line in enumerate(text.splitlines(), 1):
            for label in _match_text_rules(line, all_rules):
                hits.append({"rule": label, "location": safe_loc, "line": idx})

    if scanned_files == 0:
        raise ValueError(f"No scannable files found under {root}")

    if check_git:
        hits.extend(_check_git_metadata(root))

    return {
        "scanned_files": scanned_files,
        "hit_count": len(hits),
        "hits": hits,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Pre-publish leak scanner for public governance repos (redacted output)")
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--forbid", action="append", default=[], help="Extra case-insensitive forbidden string (repeatable, redacted in output)")
    parser.add_argument("--check-git", action="store_true", help="Also verify git commit author/committer emails use public/noreply domains")
    args = parser.parse_args(argv)

    res = scan_directory(args.root, extra_forbidden=args.forbid, check_git=args.check_git)
    if res["hit_count"] > 0:
        print(f"SANITIZATION FAILED: {res['hit_count']} finding(s) across {res['scanned_files']} file(s) (raw values redacted):")
        for h in res["hits"]:
            loc = f"{h['location']}:{h['line']}" if h["line"] else h["location"]
            print(f"  - [{h['rule']}] {loc}")
        return 1
    print(f"SANITIZATION PASSED: 0 findings across {res['scanned_files']} file(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
