# Gate Taxonomy

## Overview

The BMAD orchestrator uses a strict gate system to enforce quality at every step. Each checkpoint maps to one of four gate types.

## Gate Types

| Gate | Trigger | On Fail | Recovery |
|------|---------|---------|----------|
| **Pre-flight** | Missing artifact / unreadable state | Block + report | Fix precondition, retry |
| **Revision** | Subagent output doesn't meet must-haves | Loop back (max 3) | Subagent fixes → re-check |
| **Escalation** | 3 revision cycles exhausted | Pause, ask human | Human decides path |
| **Abort** | Context >70% or critical dependency lost | Stop, checkpoint | Human investigates, restart |

## Pre-flight Gates

Pre-flight checks run **before** dispatching any subagent. They verify:

1. **Project root exists** and contains `_bmad/` or `_bmad-output/`
2. **Sprint-status is readable** — valid YAML, expected structure
3. **Current story is identified** — which story to work on next
4. **Required artifacts exist** — PRD, architecture, epics for the current phase

If any pre-flight check fails, the orchestrator blocks and reports the issue. No subagent is dispatched until the precondition is met.

## Revision Gates

After each subagent returns, the orchestrator checks:

### CS (Create Story) Revision Gate
- [ ] `story-X.Y.md` file exists
- [ ] Frontmatter has required fields (Status, Epic, Priority)
- [ ] Acceptance criteria are numbered and testable
- [ ] No `{{placeholder}}` markers remain
- [ ] Sprint-status entry created: `backlog` → `ready-for-dev`

### DS (Dev Story) Revision Gate
- [ ] Build passes (`npm run build` or equivalent)
- [ ] Tests pass (`npx vitest run` or equivalent)
- [ ] `git diff --stat HEAD` shows expected file changes
- [ ] No `{{placeholder}}` markers in story .md
- [ ] Story status updated: `in-progress` → `review`
- [ ] Sprint-status updated to match

### CR (Code Review) Revision Gate
- [ ] Review finding classification (decision_needed / patch / defer / dismiss)
- [ ] All `patch`-level findings addressed or explicitly deferred
- [ ] No status regression in story .md or sprint-status.yaml
- [ ] If PASS → status advanced to `done`

## Escalation

After 3 failed revision cycles for any step:

1. **Orchestrator pauses** the workflow
2. **Reports to human** with:
   - What was attempted (which story, which step)
   - What specific issues persist (exact error messages, failing tests)
   - What the human should decide (fix manually? adjust scope? mark as tech debt?)
3. **Waits for human input** before resuming

This prevents infinite loops that burn context without making progress.

## Abort

The orchestrator monitors its own context budget:

- **50% context** — Warning: suggest checkpointing current progress
- **70% context** — Abort: save state, report progress, stop cleanly

On abort, the orchestrator:
1. Saves a checkpoint noting which story and step it was on
2. Reports what was completed and what remains
3. Does NOT attempt any further delegations

The human can resume from the checkpoint in a new session.

## Context Budget Discipline

Rules for keeping the orchestrator lean:

1. **Never read full artifact content** — only paths and verdicts from subagent summaries
2. **Read depth = frontmatter only** — check existence and structure, not content
3. **Delegate heavy work** — orchestrator routes, it doesn't execute
4. **Never write code** — if the orchestrator starts writing implementation code, context explodes

The orchestrator acts as a **state machine**: it tracks where in the workflow we are, verifies structural pass/fail, and dispatches the next step. All heavy lifting happens in isolated subagent contexts.