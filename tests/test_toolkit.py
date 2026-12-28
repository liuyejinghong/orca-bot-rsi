#!/usr/bin/env python3
"""Comprehensive offline stdlib test suite for orca-bot-rsi (zero external dependencies)."""
from __future__ import annotations

import io
import json
import subprocess
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import audit_drift  # noqa: E402
import check_sanitization  # noqa: E402
import init_workspace  # noqa: E402
import manifest_utils  # noqa: E402
import sweep_ghost_items  # noqa: E402

EXAMPLE_MANIFEST = REPO_ROOT / "team.manifest.example.json"


def test_init_workspace_atomic_validation_links_and_collisions() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        # 1. Invalid skill in manifest fails BEFORE writing any files
        bad_manifest = json.loads(EXAMPLE_MANIFEST.read_text(encoding="utf-8"))
        bad_manifest["bots"][0]["skills"] = ["nonexistent-skill"]
        bad_path = root / "bad.manifest.json"
        bad_path.write_text(json.dumps(bad_manifest), encoding="utf-8")
        try:
            init_workspace.init_workspace(bad_path, root / "aborted")
            raise AssertionError("Expected ValueError for unknown skill")
        except ValueError:
            assert not (root / "aborted").exists()

        # 2. Ancestor regular file conflict fails BEFORE writing shared files
        conflict_root = root / "conflict"
        conflict_root.mkdir()
        (conflict_root / "bots").write_text("file-blocking-dir", encoding="utf-8")
        try:
            init_workspace.init_workspace(EXAMPLE_MANIFEST, conflict_root)
            raise AssertionError("Expected ValueError when bots ancestor is a file")
        except ValueError:
            assert not (conflict_root / "shared").exists()

        # 3. Reserved manifest path overlap & case-insensitive bot ID collisions rejected
        bad_shared = json.loads(EXAMPLE_MANIFEST.read_text(encoding="utf-8"))
        bad_shared["paths"]["shared_dir"] = "team.manifest.json/board"
        p_res = root / "reserved.json"
        p_res.write_text(json.dumps(bad_shared), encoding="utf-8")
        try:
            manifest_utils.load_and_validate_manifest(p_res)
            raise AssertionError("Expected ValueError for reserved shared_dir")
        except ValueError:
            pass

        bad_case = json.loads(EXAMPLE_MANIFEST.read_text(encoding="utf-8"))
        bad_case["bots"].append({"id": "PM", "name": "PM2", "role": "dup", "never": [], "skills": []})
        p_case = root / "case.json"
        p_case.write_text(json.dumps(bad_case), encoding="utf-8")
        try:
            manifest_utils.load_and_validate_manifest(p_case)
            raise AssertionError("Expected ValueError for case-colliding bot ids")
        except ValueError:
            pass

        # 4. Clean apply creates reachable shared blackboard links and skips existing files on re-run
        demo = root / "demo"
        assert init_workspace.init_workspace(EXAMPLE_MANIFEST, demo, dry_run=True) and not demo.exists()
        actions1 = init_workspace.init_workspace(EXAMPLE_MANIFEST, demo)
        assert any(a.startswith("create:") for a in actions1)
        assert not (demo / "bots" / "pm" / "bot.json").exists()
        assert (demo / "bots" / "pm" / "../../shared/README.md").resolve().is_file()
        assert "**PM** (`pm`)" in (demo / "shared" / "SYSTEM_MAP.md").read_text(encoding="utf-8")

        (demo / "bots" / "pm" / "MEMORY.md").write_text("# Memory\n- custom fact\n", encoding="utf-8")
        actions2 = init_workspace.init_workspace(EXAMPLE_MANIFEST, demo)
        assert all(a.startswith("skip") for a in actions2), actions2
        assert audit_drift.main(["--manifest", str(demo / "team.manifest.json"), "--target-root", str(demo), "--precheck"]) == 1


def test_audit_drift_allowlist_spans_blackboard_targets_global_recurrence_and_biweekly() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        init_workspace.init_workspace(EXAMPLE_MANIFEST, root)
        manifest_copy = root / "team.manifest.json"

        # 1. All 4 mixed-clause allowlist counterexamples MUST trigger drift detection
        counterexamples = [
            "retired LEGACY_AGENT_TOOL, use LEGACY_AGENT_TOOL",
            "retired LEGACY_AGENT_TOOL. Use LEGACY_AGENT_TOOL",
            "严禁称呼主人，请示主人",
            "禁止通知主人但经主人同意",
        ]
        for line in counterexamples:
            (root / "bots" / "cto" / "MEMORY.md").write_text(line + "\n", encoding="utf-8")
            res_ce = audit_drift.audit_workspace(manifest_copy, root)
            assert res_ce["finding_count"] >= 1, f"Counterexample bypassed drift check: {line!r}"

        # Clean prohibition lines alone MUST NOT trigger false positives
        (root / "bots" / "cto" / "MEMORY.md").write_text(
            "- 禁止通知主人\n- 严禁称呼 Owner 为「主人」\n- retired LEGACY_AGENT_TOOL\n",
            encoding="utf-8",
        )
        assert audit_drift.audit_workspace(manifest_copy, root)["finding_count"] == 0

        # 2. Global cross-Bot recurrence (event A in PM + event B in CTO) + exact 14-day inclusive window + Chinese slug
        # Ref date = 2026-12-27 -> 14-day inclusive window is [2026-12-14, 2026-12-27]; 2026-12-13 MUST be excluded!
        (root / "bots" / "pm" / "memory" / "rsi-log.md").write_text(
            "# Log\n"
            "- 2026-12-13 | event:ev-old | rule:window-edge | outside 14d | note | none\n"
            "- 2026-12-14 | event:ev-in1 | rule:window-edge | day 1 of 14d | note | none\n"
            "- 2026-12-18 | event:ev-a | rule:跨岗规则 | hit in pm | note | none\n"
            "- 2026-12-25 | event:ev-shared | rule:peer-once | pm side | note | none\n",
            encoding="utf-8",
        )
        (root / "bots" / "cto" / "memory" / "rsi-log.md").write_text(
            "# Log\n"
            "- 2026-12-23 | event:ev-b | rule:跨岗规则 | hit in cto | note | none\n"
            "- 2026-12-25 | event:ev-shared | rule:peer-once | cto side | note | none\n",
            encoding="utf-8",
        )
        res_rec = audit_drift.audit_workspace(manifest_copy, root, ref_date=audit_drift.dt.date(2026, 12, 27))
        rec_items = [f for f in res_rec["findings"] if f["code"] == "RECURRING_RSI_RULE"]
        assert len(rec_items) == 1 and "跨岗规则" in rec_items[0]["desc"] and rec_items[0]["scope"] == "team", rec_items
        # Precheck wakes on global cross-Bot recurrence even with 0 static drift
        assert audit_drift.main([
            "--manifest", str(manifest_copy), "--target-root", str(root),
            "--biweekly", "--today", "2026-12-27", "--precheck"
        ]) == 0
        # Exact 14-day anchor-Monday cross-year parity (W52->W53->W01->W02->W03: 0/1/0/1/0) with persistent static drift
        (root / "bots" / "cto" / "MEMORY.md").write_text("use LEGACY_AGENT_TOOL\n", encoding="utf-8")
        for day_str, expected_rc in [
            ("2026-12-27", 0),
            ("2027-01-03", 1),
            ("2027-01-10", 0),
            ("2027-01-17", 1),
            ("2027-01-24", 0),
        ]:
            assert audit_drift.main([
                "--manifest", str(manifest_copy), "--target-root", str(root),
                "--biweekly", "--today", day_str, "--precheck"
            ]) == expected_rc, f"Unexpected biweekly exit on {day_str}"

        # 3. Blackboard target identity, missing pointer, missing SYSTEM_MAP, and zero raw-path echo
        (root / "shared" / "SYSTEM_MAP.md").unlink()
        (root / "bots" / "ops" / "README.md").write_text("# decoy readme\n", encoding="utf-8")
        decoy_abs = "/" + "private_local" + "/secret/README.md"
        (root / "bots" / "ops" / "SOUL.md").write_text(f"Read `README.md` or `{decoy_abs}`.\n", encoding="utf-8")
        (root / "bots" / "cto" / "SOUL.md").write_text("# CTO without shared link\n", encoding="utf-8")
        res_bb = audit_drift.audit_workspace(manifest_copy, root, ref_date=audit_drift.dt.date(2026, 12, 27))
        bb_codes = {f["code"] for f in res_bb["findings"]}
        assert {"MISSING_SHARED_FILE", "BROKEN_SHARED_LINK", "MISSING_SHARED_LINK"} <= bb_codes, bb_codes
        assert decoy_abs not in json.dumps(res_bb)


def test_sweep_ghost_items_pagination_guards_bad_rows_and_redacted_errors() -> None:
    manifest = manifest_utils.load_and_validate_manifest(EXAMPLE_MANIFEST)
    now_ms = 1798459200000
    hour_ms = 3600 * 1000

    # 1. Real 2-page Orca envelope + malformed rows + overflow int + non-P0 false-positive check
    p1 = {
        "ok": True,
        "result": {
            "items": [
                {"number": 101, "status": "waiting", "title": "[P0] Secret Prod Title", "lastActivityAt": now_ms - 30 * hour_ms},
                {"number": 102, "status": "waiting", "title": "事故复盘模板 incidentally unblocker", "lastActivityAt": now_ms - 10 * hour_ms},
                None,
            ],
            "nextCursor": "cur-2",
        },
    }
    p2 = {
        "ok": True,
        "result": {
            "items": [
                {"number": 103, "status": "waiting", "title": "Old wait", "updatedAt": now_ms - 60 * hour_ms},
                {"number": 104, "status": "in_progress", "title": "Huge ts int", "updatedAt": 10**309},
                {"number": 105, "status": "in_progress", "title": "Huge ts str", "updatedAt": "9" * 4500},
                {"number": 106, "status": "in_progress", "title": "Min ISO overflow", "updatedAt": "0001-01-01T00:00:00+08:00"},
            ],
            "nextCursor": None,
        },
    }

    def fake_ok(cmd, **_kwargs):
        return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps(p2 if "--cursor" in cmd else p1), stderr="")

    with mock.patch("subprocess.run", side_effect=fake_ok):
        items = sweep_ghost_items.fetch_bot_items_live("orca", "PM")
    assert len(items) == 7

    cto_stale = [{"number": 201, "status": "waiting", "title": "[P0] Healthy bot stale alert", "lastActivityAt": now_ms - 30 * hour_ms}]
    res = sweep_ghost_items.evaluate_items(manifest, {"PM": items, "CTO": cto_stale}, now=sweep_ghost_items.parse_timestamp(now_ms))
    codes = {f["code"] for f in res["findings"]}
    assert codes == {"STALE_P0_OR_INCIDENT", "STALE_WAITING_REVIEW", "INVALID_ITEM_ROW", "INVALID_TIMESTAMP"}, codes
    assert sum(1 for f in res["findings"] if f["code"] == "INVALID_TIMESTAMP") == 3
    assert any(f["bot"] == "CTO" and f["item"] == 201 and f["code"] == "STALE_P0_OR_INCIDENT" for f in res["findings"])
    assert all(f.get("item") != 102 for f in res["findings"])
    assert "Secret Prod Title" not in json.dumps(res)

    # Real subprocess check: extreme timestamps in PM must NOT crash CLI, stderr must be empty, CTO alert preserved
    with tempfile.TemporaryDirectory() as td:
        fx = Path(td) / "extreme.json"
        fx.write_text(json.dumps({"PM": [p1, p2], "CTO": {"ok": True, "result": {"items": cto_stale, "nextCursor": None}}}), encoding="utf-8")
        proc = subprocess.run(
            [
                sys.executable, "-B", str(REPO_ROOT / "scripts" / "sweep_ghost_items.py"),
                "--manifest", str(EXAMPLE_MANIFEST), "--mock-json", str(fx),
                "--now", str(now_ms), "--json", "--precheck",
            ],
            capture_output=True, text=True, check=False,
        )
        assert proc.returncode == 0, (proc.returncode, proc.stderr)
        assert proc.stderr == "", proc.stderr
        sub_res = json.loads(proc.stdout)
        assert any(f["bot"] == "CTO" and f["item"] == 201 for f in sub_res["findings"])

    # 2. Cursor loop & truncated pagination MUST raise CollectionFailure (never report clean!)
    loop_page = {"ok": True, "result": {"items": [], "nextCursor": "same-cursor"}}
    with mock.patch("subprocess.run", return_value=subprocess.CompletedProcess(["orca"], 0, stdout=json.dumps(loop_page), stderr="")):
        try:
            sweep_ghost_items.fetch_bot_items_live("orca", "PM", max_pages=5)
            raise AssertionError("Expected PAGINATION_LOOP")
        except sweep_ghost_items.CollectionFailure as exc:
            assert exc.code == "PAGINATION_LOOP"

    page_counter = {"n": 0}

    def fake_infinite(cmd, **_kwargs):
        page_counter["n"] += 1
        return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps({"ok": True, "result": {"items": [], "nextCursor": f"c-{page_counter['n']}"}}), stderr="")

    with mock.patch("subprocess.run", side_effect=fake_infinite):
        try:
            sweep_ghost_items.fetch_bot_items_live("orca", "PM", max_pages=3)
            raise AssertionError("Expected PAGINATION_TRUNCATED")
        except sweep_ghost_items.CollectionFailure as exc:
            assert exc.code == "PAGINATION_TRUNCATED"

    # 3. CLI stderr / executable paths MUST NOT leak into stdout or JSON output
    secret_marker = "SECRET_STDERR_" + "TOKEN_999"

    def fake_err(cmd, **_kwargs):
        return subprocess.CompletedProcess(cmd, 1, stdout="", stderr=f"/private/bin/orca failed: {secret_marker}")

    buf = io.StringIO()
    with mock.patch("subprocess.run", side_effect=fake_err), redirect_stdout(buf):
        rc = sweep_ghost_items.main(["--manifest", str(EXAMPLE_MANIFEST), "--json", "--precheck"])
    assert rc == 0
    err_out = buf.getvalue()
    assert "CLI_EXIT_1" in err_out
    assert secret_marker not in err_out
    assert "/private/bin/orca" not in err_out


def test_sanitization_guard_paths_cjk_windows_nul_redaction_and_repo_pass() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        # Missing & empty roots rejected
        for bad in (root / "missing", root):
            try:
                check_sanitization.scan_directory(bad)
                raise AssertionError(f"Expected ValueError on {bad}")
            except ValueError:
                pass

        # Runtime-constructed synthetic leak payloads (CJK-adjacent, extensions, sentence dots, Windows path, NUL)
        synth_email = "user" + "@" + "gmail" + ".com"
        synth_dot_email = "sample" + "@" + "demo" + ".invalid"
        synth_cgnat = "100." + "80.173.42"
        synth_lan = "192." + "168.1.2"
        synth_ten = "10." + "12.34.56"
        synth_win = "C:" + "\\Users\\" + "alice" + "\\notes.txt"
        synth_secret = "TOP_SECRET_" + "CODENAME"

        (root / "cjk.md").write_text(f"联系邮箱{synth_email}或内网{synth_cgnat}以及{synth_win}\n", encoding="utf-8")
        (root / "prose_dots.md").write_text(
            f"Contact {synth_dot_email}. Host {synth_ten}. Multi-seg 1.2.3.4.5 ok.\n",
            encoding="utf-8",
        )
        (root / f"{synth_secret}_report.md").write_text("clean body\n", encoding="utf-8")
        (root / f"contact_{synth_email}.md").write_text("clean body\n", encoding="utf-8")
        (root / f"host-{synth_lan}.json").write_bytes(b"clean\x00with_nul")
        (root / f"{synth_ten}.md").write_text("clean body\n", encoding="utf-8")
        (root / "nul.txt").write_bytes(b"hello\x00world")

        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = check_sanitization.main(["--root", str(root), "--forbid", synth_secret])
        assert rc == 1
        out = buf.getvalue()
        assert "NON_EXAMPLE_EMAIL" in out
        assert "PRIVATE_OR_CGNAT_IP" in out
        assert "PRIVATE_OR_CGNAT_IP_PATH" in out
        assert "LOCAL_USER_PATH" in out
        assert "CUSTOM_FORBIDDEN_1_PATH" in out
        assert "NON_EXAMPLE_EMAIL_PATH" in out
        assert "BINARY_OR_NUL_FILE" in out
        # Multi-segment dotted number 1.2.3.4.5 must NOT false-positive (prose_dots.md has 1 email + 1 IP = 2 hits)
        prose_hits = [ln for ln in out.splitlines() if "prose_dots.md" in ln]
        assert len(prose_hits) == 2, prose_hits
        # Strict redaction: NO sensitive IP, email, Windows path, or forbidden filename may appear in stdout
        for raw in (synth_email, synth_dot_email, synth_cgnat, synth_lan, synth_ten, synth_win, synth_secret):
            assert raw not in out, f"Leaked raw value {raw!r} in output:\n{out}"

    # Entire repo (including this test file + git commit emails) must pass cleanly
    res = check_sanitization.scan_directory(REPO_ROOT, check_git=True)
    assert res["hit_count"] == 0, res


if __name__ == "__main__":
    test_init_workspace_atomic_validation_links_and_collisions()
    test_audit_drift_allowlist_spans_blackboard_targets_global_recurrence_and_biweekly()
    test_sweep_ghost_items_pagination_guards_bad_rows_and_redacted_errors()
    test_sanitization_guard_paths_cjk_windows_nul_redaction_and_repo_pass()
    print("ALL_ORCA_BOT_RSI_TESTS_PASSED")
