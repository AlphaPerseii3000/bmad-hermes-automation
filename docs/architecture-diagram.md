# Architecture Diagram

## How the Pieces Fit Together

```
                         ┌─────────────────────────────────────┐
                         │          User / Operator            │
                         │   "Work on story 3.2"               │
                         └──────────────┬──────────────────────┘
                                        │
                                        ▼
┌───────────────────────────────────────────────────────────────────────┐
│                        Hermes Agent                                   │
│                                                                       │
│   1. SKILL LOADING                                                    │
│   ┌─────────────────────────────────────────────┐                    │
│   │ bmad-method-workflow SKILL.md is loaded      │                    │
│   │                                               │                    │
│   │ • Reads _bmad/_config/bmad-help.csv          │                    │
│   │ • Reads sprint-status.yaml                   │                    │
│   │ • Identifies story 3.2 status                │                    │
│   │ • Routes to appropriate BMAD skill            │                    │
│   └───────────────────┬─────────────────────────┘                    │
│                         │                                             │
│                         ▼                                             │
│   2. ORCHESTRATION                                                   │
│   ┌─────────────────────────────────────────────┐                    │
│   │ bmad-orchestrator SKILL.md is loaded          │                    │
│   │                                               │                    │
│   │ ┌───────────┐  ┌───────────┐  ┌───────────┐ │                    │
│   │ │ CS Agent   │→│ DS Agent   │→│ CR Agent   │ │                    │
│   │ │ (fresh     │  │ (fresh     │  │ (different │ │                    │
│   │ │  context)  │  │  context)  │  │  model)   │ │                    │
│   │ └─────┬─────┘  └─────┬─────┘  └─────┬─────┘ │                    │
│   │       │               │               │       │                    │
│   │   GATE: PASS?    GATE: PASS?    GATE: PASS?  │                    │
│   │       │               │               │       │                    │
│   │   (max 3          (max 3          (max 3     │                    │
│   │    retries)        retries)        retries)   │                    │
│   │       │               │               │       │                    │
│   │       └───────────────┼───────────────┘      │                    │
│   │                       │                       │                    │
│   │                       ▼                       │                    │
│   │              ┌─────────────────┐              │                    │
│   │              │ Mark story DONE │              │                    │
│   │              │ Update sprint-  │              │                    │
│   │              │ status.yaml     │              │                    │
│   │              └────────┬────────┘              │                    │
│   └───────────────────────┼──────────────────────┘                    │
│                           │                                           │
│   3. AUTOMATION SYNC     │                                            │
│   ┌───────────────────────┼──────────────────────┐                    │
│   │ sync-sprint-status    │                       │                    │
│   │                       ▼                       │                    │
│   │   Parse sprint-status.yaml                    │                    │
│   │   Format as Dashboard Markdown                │                    │
│   │   POST/PATCH to Discord API                   │                    │
│   └───────────────────────────────────────────────┘                    │
│                                                                       │
└───────────────────────────────────────────────────────────────────────┘
                          │                    │
              ┌───────────┘                    └───────────┐
              ▼                                            ▼
   ┌─────────────────────┐                    ┌─────────────────────┐
   │   Project Repo       │                    │   Discord Server    │
   │                      │                    │                      │
   │   _bmad-output/      │                    │   #project-channel  │
   │   ├ sprint-status    │   ─── sync ───▶   │    └─ 🧵 Thread     │
   │   │  .yaml           │                    │       📊 Dashboard  │
   │   ├ story-1.md       │                    │       (pinned)       │
   │   ├ story-2.md       │                    │                      │
   │   └ ...              │                    └─────────────────────┘
   └─────────────────────┘


CRON TRIGGER (optional)
─────────────────────────
  Hermes Cron:
    schedule: "0 */2 * * *"
    prompt: "Run sync-sprint-status for ibc"
    │
    └──▶ sync-sprint-status skill
         └──▶ sync_sprint_status.py
              └──▶ Discord API (POST/PATCH)
```

## Data Flow

### Sprint Status → Discord

```
sprint-status.yaml          sync_sprint_status.py          Discord Thread
─────────────────           ─────────────────────          ──────────────
development_status:         ┌─────────────────────┐        ┌──────────────┐
  epic-1: done              │ Parse YAML           │        │ 📊 Dashboard │
    1-1: done        ──▶    │ Format as Markdown   │  ──▶   │ (pinned msg) │
    1-2: in-progress        │ POST/PATCH to API    │        │              │
  epic-2: in-progress       │ Handle 429 retries   │        └──────────────┘
    2-1: review             └─────────────────────┘
```

### Subagent Delegation Flow

```
Orchestrator (lightweight state)
│
├── dispatch CS ──▶ Subagent A (full context, reads PRD/arch/epics)
│   ├── Creates story-X.Y.md
│   └── Returns: { verdict: PASS, artifacts_created: [...], blockers: [] }
│
├── GATE CHECK ──▶ story.md exists? Structure valid?
│
├── dispatch DS ──▶ Subagent B (fresh context, reads story.md)
│   ├── Implements code
│   ├── Runs tests
│   ├── Commits changes
│   └── Returns: { verdict: PASS, files_modified: [...], test_results: "green" }
│
├── GATE CHECK ──▶ Build passes? Tests green?
│
└── dispatch CR ──▶ Subagent C (different model, reads diff + spec)
    ├── Blind Hunter: diff-only review
    ├── Edge Case Hunter: diff + project context
    ├── Acceptance Auditor: diff + spec + artifacts
    └── Returns: { verdict: PASS/FAIL, findings: [...] }
        │
        ├── PASS ──▶ Mark done, update sprint-status
        └── FAIL ──▶ Back to DS (loop, max 3)
```