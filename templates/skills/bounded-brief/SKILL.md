---
name: bounded-brief
description: Write a concise Bounded Build Brief (~300 Chinese chars / ~150-250 English words) before handing any feature or engineering task to CTO/Builders.
---

# Bounded Build Brief (6 Mandatory Elements)

0. **Research First & External-Funnel First (for commercial / user-facing features)**: Before proposing pricing, onboarding, or core UX paradigms, gather primary public evidence from `>= 5` real competitors (optional for pure internal tools). For commercial products, ship external storefront/signup/trial paths first and iterate core internals during the acquisition ramp.
1. **Why & Who**: 1–2 sentences stating the concrete user pain, target device/role, and cost of doing nothing (backed by real data/logs).
2. **Minimal V1 Loop, L1 Configurability & Non-Goals**:
   - Define the smallest complete value loop;
   - **Explicitly separate L1 Configurability**: business-volatile parameters (prices, tiers, quotas, thresholds, flags) MUST live in DB/manifest config — never hardcoded across frontend & backend;
   - List explicit **Non-Goals** (and anti-overengineering fences for reviewers).
3. **Evals-as-Specs**: 3–5 plain-language, directly verifiable acceptance criteria (reused directly during Pre-Delivery UX QA).
4. **Kill Criteria**: Observable post-launch or pre-build signals that trigger cutting, downgrading, or freezing scope.
5. **Role-Local Priority (`P0 / P1 / P2`)**: State priority honestly and hand off to engineering for technical pushback & scheduling before Owner sign-off.
