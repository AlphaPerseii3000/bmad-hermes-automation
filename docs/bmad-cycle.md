# The BMAD Cycle: CS → DS → CR

## Overview

The BMAD Method defines a structured implementation cycle for each story:

```
Create Story (CS) → Dev Story (DS) → Code Review (CR)
                        ↑                  │
                        └── FAIL (max 3) ───┘
```

Each step is executed by a **fresh subagent** with its own context window, preventing the compaction degradation that kills long AI sessions.

## Create Story (CS)

**Purpose:** Define what needs to be built before building it.

The CS subagent:

1. **Reads artifacts:** PRD, architecture, epics, and any existing codebase
2. **Audits existing code:** Checks if partial implementations already exist (delta scoping)
3. **Writes `story-X.Y.md`:**
   - Acceptance criteria (numbered, testable)
   - Dev notes (implementation hints, constraints)
   - Status: `ready-for-dev`
4. **Updates `sprint-status.yaml`:** `backlog` → `ready-for-dev`

**Key principle: Scope as delta, not from-scratch.** When infrastructure already exists, the story should document what's already done and scope only the remaining gap.

```markdown
# Example: story-3.2-payment-integration.md (CS output)

## Status: ready-for-dev

## Acceptance Criteria
1. User can initiate bank transfer payment for a premium subscription
2. Payment status is tracked in the database with `BANK_TRANSFER` provider
3. Admin dashboard shows pending bank transfers for manual verification
4. Non-admin users cannot access verification endpoints

## Dev Notes
- Use existing `PaymentProvider` enum (add `BANK_TRANSFER` value)
- Extend `/api/payments` endpoint, do NOT create new route
- Reuse `PremiumAccessBlockedPanel` for gating
```

## Dev Story (DS)

**Purpose:** Implement the story's acceptance criteria with minimal, surgical changes.

The DS subagent:

1. **Reads the story `.md`** and related artifacts (architecture, PRD)
2. **Implements code** following the acceptance criteria precisely
3. **Runs build + tests** to verify correctness
4. **Commits changes** with descriptive messages
5. **Updates status:** `ready-for-dev` → `in-progress` → `review`

**Key principles:**

- **Minimal code for the requested change** — no speculative flexibility
- **No unrelated refactors** — every changed line must trace back to the story
- **Preserve project style** — match existing patterns, imports, naming

**Common pitfalls:**

- DS subagents using `&&` in JSX (forbidden in Next.js 16 strict mode — use ternaries)
- DS subagents leaving `{{placeholder}}` markers unfilled
- DS subagents forgetting to commit between steps
- Patch calls silently failing ("hunk not found") — always verify with `git diff --stat HEAD`

## Code Review (CR)

**Purpose:** Adversarial review by a different model to catch issues the implementer missed.

The CR subagent:

1. **Reads the diff** (`git diff HEAD` or `git diff main...HEAD`)
2. **Launches 3 parallel review agents:**
   - **Blind Hunter** — reviews diff only, no spec access
   - **Edge Case Hunter** — reviews diff + project read access
   - **Acceptance Auditor** — reviews diff + spec + context docs
3. **Triages findings:**
   - `decision_needed` — requires human input
   - `patch` — should be fixed immediately
   - `defer` — acknowledged but not blocking
   - `dismiss` — false positive or already handled
4. **Updates story status:** `review` → `done` (or back to `in-progress` for fixes)

**Key pitfall:** CR subagents can **regress status fields** — changing `review` back to `in-progress` or `done` back to `review`. Always verify status after CR.

## Revision Loops

When CR returns FAIL:

```
Revision Loop (max 3):
  DS subagent ──▶ CR subagent ──▶ FAIL?
                                  │
                      Yes ────▶ DS subagent (with review feedback)
                                  │
                                  └──▶ CR subagent ──▶ FAIL?
                                                          │
                                              Yes ──▶ DS (3rd attempt)
                                                          │
                                                          └──▶ CR ──▶ still FAIL?
                                                                          │
                                                              Escalate to human ──▶ 🛑
```

After 3 failed revision cycles, the orchestrator stops and reports to the human operator with:
- What was attempted
- What specific issues persist
- What the human should decide

## Quick Dev Path

For small, well-understood changes that don't need a full story:

```
Quick Dev (QQ) ──▶ Code Review (CR) ──▶ Done
```

This skips the CS step entirely — the developer acts as their own story writer.