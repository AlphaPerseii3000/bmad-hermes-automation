---
name: bmad-orchestrator
description: "Orchestrate BMAD workflow phases via delegate_task subagents with strict sequential execution, context budget discipline, and gate-based revision loops."
version: 1.0.0
author: Jonathan @ VELO49
license: MIT
metadata:
  hermes:
    tags: [bmad, orchestration, subagent, delegation, workflow, context-management]
---

# BMAD Orchestrator

## Overview

Execute BMAD workflows by dispatching fresh `delegate_task` subagents per BMAD step, with **strict sequential ordering** — each step must PASS before the next starts. The orchestrator keeps **minimal context** while subagents carry the heavy lifting.

Solves the fundamental problem: in long BMAD sessions, context fills → compaction → workflow degrades → steps get skipped.

## When to Use

- Running the BMAD implementation loop (CS → DS → CR) for one or more stories
- Executing multi-phase BMAD workflows that span many steps
- When the user asks to "build from A to Z" or execute an entire epic

## Core Principles

1. **One subagent per BMAD step** — fresh context, no pollution from prior steps
2. **Strict sequential gates** — DS cannot start until CS passes
3. **Orchestrator reads frontmatter only** — never inline full artifacts
4. **Revision loops bounded at 3** — then escalate to human
5. **Different model for CR** — reduce reviewer bias per BMAD recommendation
6. **Orchestrator is state machine, not executor** — it routes and verifies; it never writes code

## Implementation Loop

```
bmad-sprint-planning → initializes sprint-status.yaml
  │
  ▼ ─── STORY LOOP ───────────────────────────┐
  │                                              │
  [Pre-flight] sprint-status lisible?            │
  [Pre-flight] story courante identifiée?        │
       │                                         │
       ▼                                         │
  delegate_task: bmad-create-story (CS)          │
       │                                         │
  [Revision] story.md créée? Structure OK?        │
  (max 3 cycles → Escalation)                    │
       │ PASS                                    │
       ▼                                         │
  delegate_task: bmad-dev-story (DS)             │
       │                                         │
  [Revision] code implémenté? Tests passent?      │
  (max 3 cycles → Escalation)                    │
       │ PASS                                    │
       ▼                                         │
  delegate_task: bmad-code-review (CR)           │
  ⚠️ Prefer different model from DS               │
       │                                         │
  [Revision] review PASS?                         │
  ├─ PASS → story marquée Done                   │
  │         reste stories? ── oui ──│            │
  │                                 │            │
  └─ FAIL (retour DS) ──── oui ────┘            │
       (max 3 cycles → Escalation)               │
                                                 │
  └── non ── bmad-retrospective (ER) ────────────┘
```

## Gate Types

| Gate | Trigger | On Fail | Recovery |
|------|---------|---------|----------|
| Pre-flight | Missing artifact / unreadable state | Block + report | Fix precondition, retry |
| Revision | Subagent output doesn't meet must-haves | Loop back (max 3) | Fix → re-check |
| Escalation | 3 revision cycles exhausted | Pause, ask human | Human decides |
| Abort | Context >70% or critical dependency lost | Stop, checkpoint | Human restarts |

## Subagent Response Contract

Every subagent MUST return:

1. **verdict**: `PASS` or `FAIL`
2. **summary**: 2-3 sentences on what was done
3. **artifacts_created**: list of file paths created/modified
4. **artifacts_read**: list of key files read (for auditability)
5. **blockers**: anything preventing completion (empty if none)
6. **next_bmad_step**: what the orchestrator should dispatch next

## Handling Review Failures

When CR returns FAIL:

1. Log the failure reason
2. Dispatch a new DS subagent with: same goal + review feedback context
3. After DS finishes, dispatch CR again (same or different model)
4. Repeat max 3 times
5. On 3rd failure → **Escalate to human**

## Sprint Status Updates

The orchestrator normally does NOT directly edit `sprint-status.yaml`:
- CS subagent creates/updates the story `.md` file
- DS subagent may update story status per its SKILL.md
- After CR PASS, orchestrator dispatches a lightweight subagent to mark `done`

**Exception:** Small artifact-only updates (creating a cleanup story entry) can be done directly by the orchestrator.

## Context Budget Discipline

1. Never read full artifact content — only paths and verdicts
2. Read depth = frontmatter only — check existence and structure
3. Delegate heavy work — orchestrator routes, doesn't execute
4. Warn at 50-70% context — suggest checkpointing
5. Abort at >70% context — save state and stop cleanly

## Common Pitfalls

1. **Parallelizing dependent BMAD steps.** DS depends on CS; CR depends on DS. Never parallelize.
2. **Inlining artifact content.** Pass paths to subagents, never content.
3. **Skipping Pre-flight gates.** Always verify sprint-status.yaml is readable.
4. **Using same model for DS and CR.** Different models reduce reviewer bias.
5. **Unbounded revision loops.** Always cap at 3.
6. **Orchestrator executing code.** If it starts writing implementation, context explodes. Delegate.
7. **Forgetting to commit between steps.** Each DS should commit its work.
8. **Not handling subagent interruption.** If user sends new message, children are cancelled.