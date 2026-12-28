---
name: pre-delivery-ux-qa
description: Mandatory read-only Pre-Delivery UX QA gate for any UI or user-facing change before merging to main.
---

# Pre-Delivery Read-Only UX QA Checklist

> Iron Rule: **NO PASS WITHOUT FRESH VERIFICATION EVIDENCE.** Reuse the original requirement Item for QA tracking; never open a separate QA Item.

1. **Strict Read-Only Workspace Verification**: Inspect an isolated clean dev worktree; record `git rev-parse HEAD`, `git status --short`, staged/unstaged diff stats, and untracked file list before and after QA so zero files or caches are added/modified inside the workspace.
2. **Real State & End-to-End Wiring**: Verify interactive flows against demo/staging data or test environments (never pollute live production accounts), checking real backend/state mutations and race-safe cancellation on rapid switches.
3. **Copy, Pricing & Error Alignment**: Frontend button states must match backend enums; zero raw internal error codes, zero unreleased vaporware promises, zero private-domain/PII leaks.
4. **High-Res Multi-Viewport Visual Inspection**: Inspect **every affected route** at desktop and narrow mobile (`375px–390px`) in both light and dark modes with high-res screenshots (never trust text assertions alone). Check 7 frequent defects: glass-on-glass muddiness, bottom-bar text clipping, hard-cut horizontal scroll pills, vertical 1-char text squeeze, duplicate refresh buttons, orphan single-char wrapping, and destructive actions on primary mobile bars.
5. **Boundary & Scope Guard**: Check empty, anonymous, loading, and error states; verify `git diff --stat` stays strictly inside brief boundaries.
6. **Blocker / High vs Minor Grading**: Reject for 1 fast fix ONLY on `Blocker` / `High` (broken core flow, wrong pricing/security, clipped/hidden key UI, scope breach). Pass with short notes on `Minor` polish items.
