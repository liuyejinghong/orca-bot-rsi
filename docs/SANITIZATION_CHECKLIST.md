# Pre-Publish Sanitization Checklist

`scripts/check_sanitization.py` provides an automated baseline guard, **not** an absolute proof of zero leakage. Every public release must pass **both** the automated scan and the manual checklist below.

## 1. Automated Checks (`scripts/check_sanitization.py --root . --check-git`)
- Rejects non-existent or empty scan roots.
- Flags compiled bytecode (`__pycache__/`, `*.pyc`, `*.pyo`) and unexpected binary/non-UTF-8 files (which can silently embed local absolute paths).
- Flags private key headers, common API token formats, local user directory paths, valid RFC1918 private + CGNAT IPv4 addresses, non-example email addresses, and custom out-of-repo `--forbid` strings (matching both file contents and filenames; raw values are redacted from output).
- Verifies `git log` author and committer emails use public/noreply domains (preventing personal email leaks in commit metadata).

## 2. Mandatory Manual Checks (Cannot Be Automated Generically)
1. **Business & Domain Identifiers**: Confirm no product names, private repo names, customer/revenue figures, internal strategy names, or project codenames remain (pass private terms via `--forbid` from outside the repo, never commit a private forbid list).
2. **Operational Fingerprints**: Replace exact internal counts (e.g., exact Bot counts, exact line counts of private skills, exact server names) with generic ranges or examples.
3. **Model & Harness Naming**: Refer to model tiers by capability role (`flagship reasoning`, `fast multimodal`, `high-throughput text`, `frontier escalation`) rather than private/unreleased identifiers.
4. **Clean Public History**: Always create the first public commit from a verified file allowlist with a public/noreply git identity and tracked `.gitignore` (deleting a leaked file in a later commit does NOT remove it from git history).
