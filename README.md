# BMAD + Hermes Agent: Automated Methodology Framework

> How I automated the [BMAD Method](https://github.com/bmad-method) inside [Hermes Agent](https://hermes-agent.nousresearch.com) — from AI-native project management to real-time Discord sprint dashboards.

## The Problem

The [BMAD Method](https://github.com/bmad-method) is a structured software development methodology that defines clear phases (Product Brief → PRD → Architecture → Epics → Sprint → Stories → Implementation → Review → Retrospective). It's powerful but **manual**:

- Tracking sprint progress across YAML files and Discord is error-prone
- Context windows fill up during long CS → DS → CR cycles
- Story status drifts between `.md` frontmatter, body, and `sprint-status.yaml`
- Retrospectives require reading dozens of story files manually
- No real-time visibility for stakeholders outside the terminal

## The Solution

I built three layers of automation inside Hermes Agent:

### 1. Skill-Based BMAD Execution (Skills Layer)

Hermes uses **skills** — persistent, loadable instruction sets — to enforce BMAD discipline:

| Skill | Purpose |
|-------|---------|
| `bmad-method-workflow` | Routing engine: inspects project state, selects the right BMAD skill, prevents skipping steps |
| `bmad-orchestrator` | Delegation engine: dispatches fresh `delegate_task` subagents per BMAD step (CS → DS → CR) to avoid context overflow |

**How it works:**

```
User: "Work on story 3.2"
  │
  ├─ Hermes loads bmad-method-workflow skill
  │   ├─ Reads _bmad/_config/bmad-help.csv
  │   ├─ Reads sprint-status.yaml
  │   ├─ Identifies: story 3.2 is "ready-for-dev"
  │   └─ Routes to bmad-dev-story workflow
  │
  └─ Hermes loads bmad-orchestrator skill
      ├─ Dispatches CS subagent (fresh context, no pollution)
      ├─ Gate check: story.md created? Structure valid?
      ├─ Dispatches DS subagent (different context, implements code)
      ├─ Gate check: build passes? Tests green?
      ├─ Dispatches CR subagent (preferably different model)
      └─ Gate check: review passed? → mark done, update sprint-status
```

**Key design decisions:**

- **One subagent per BMAD step** — fresh context, no compaction degradation
- **Strict sequential gates** — DS cannot start until CS passes
- **Revision loops capped at 3** — then escalate to human
- **Orchestrator is state machine, not executor** — it routes and verifies, never writes code
- **CR uses a different model** than DS to reduce reviewer bias (BMAD best practice)

#### Context Budget Discipline

The orchestrator enforces context hygiene:

- **Never reads full artifact content** — only paths and verdicts from subagent summaries
- **Read depth = frontmatter only** — check file existence and structure, not content
- **Warns at 50-70% context** — suggests checkpointing
- **Aborts at >70%** — saves state and stops cleanly before compaction

#### Gate Taxonomy

| Gate | Trigger | On Fail | Recovery |
|------|---------|---------|----------|
| Pre-flight | Missing artifact / unreadable state | Block + report | Fix precondition, retry |
| Revision | Subagent output doesn't meet must-haves | Loop back (max 3) | Subagent fixes → re-check |
| Escalation | 3 revision cycles exhausted | Pause, ask human | Human decides path |
| Abort | Context >70% or critical dependency lost | Stop, checkpoint | Human investigates |

### 2. Sprint Status Synchronization (Automation Layer)

A Python script that reads a project's `sprint-status.yaml` and posts a formatted dashboard to a Discord thread:

```bash
python3 sync_sprint_status.py ibc
```

**Output in Discord:**

```
📊 Sprint Status — IBC — Ivory Business Club
_Dernière synchro: 2026-05-20 11:28 UTC_

### ✅ epic-1 — done
`[████████████████░░░░]` 4/5 stories

  ✅ `1-1-auth-system` — done
  ✅ `1-2-user-registration` — done
  🔄 `1-3-dashboard` — in-progress

### 🔄 epic-2 — in-progress
`[██████░░░░░░░░░░░░░░]` 2/5 stories
  ...
```

**Features:**

- **Idempotent** — edits the pinned message on subsequent runs
- **Auto-creates Discord threads** if they don't exist
- **Force new thread** with `--force-new-thread` flag
- **Rate-limit aware** — handles Discord 429s with retry-after
- **Configurable project map** — add new projects by editing `PROJECT_MAP`

### 3. Cron-Driven Dashboard Updates (Scheduler Layer)

Hermes' built-in cron system runs the sync automatically:

```yaml
# Example: sync sprint status every 2 hours
schedule: "0 */2 * * *"
prompt: "Run sync-sprint-status for ibc project"
skills:
  - sync-sprint-status
```

This gives stakeholders real-time visibility into sprint progress without anyone running commands manually.

## Repository Structure

```
bmad-hermes-automation/
├── README.md                          # This file
├── skills/
│   ├── bmad-method-workflow.md        # Full skill definition
│   ├── bmad-orchestrator.md           # Full orchestration skill
│   └── sync-sprint-status.md          # Discord sync skill
├── scripts/
│   └── sync_sprint_status.py          # Standalone Python script
├── docs/
│   ├── architecture-diagram.md        # How the pieces fit together
│   ├── bmad-cycle.md                  # CS → DS → CR cycle explained
│   ├── gate-taxonomy.md               # Gate-based revision loops
│   └── adapting-this-for-your-project.md  # Setup guide
├── images/
│   └── (diagrams, screenshots)
└── LICENSE
```

## How the BMAD Cycle Works

The core implementation loop follows BMAD's Create Story → Dev Story → Code Review cycle:

### Create Story (CS)

A subagent reads the PRD, architecture, and epic definition, then:
1. Inspects the current codebase for partial implementations
2. Scopes the story as a **delta** (not from-scratch if infrastructure exists)
3. Creates `story-X.Y.md` with acceptance criteria, dev notes, and status
4. Updates `sprint-status.yaml`: `backlog` → `ready-for-dev`

### Dev Story (DS)

A fresh subagent:
1. Reads the story `.md` and related artifacts
2. Implements the acceptance criteria with minimal, surgical changes
3. Runs build + tests
4. Commits changes
5. Updates story status: `ready-for-dev` → `in-progress` → `review`

### Code Review (CR)

A third subagent (preferably a different model):
1. Launches 3 parallel review agents:
   - **Blind Hunter** — reviews diff only, no spec access
   - **Edge Case Hunter** — reviews diff + project read access
   - **Acceptance Auditor** — reviews diff + spec + context docs
2. Triage findings: `decision_needed` / `patch` / `defer` / `dismiss`
3. If PASS → story marked `done`, sprint-status updated
4. If FAIL → back to DS with specific issues

**Revision loops are capped at 3** to prevent infinite cycles. After 3 failures, the orchestrator escalates to the human operator.

## Sprint Status YAML Format

The BMAD `sprint-status.yaml` that drives everything:

```yaml
project_name: My Project
sprint_start_date: 2026-05-20
development_status:
  epic-1: done
    1-1-auth-system: done
    1-2-user-registration: done
    1-3-dashboard: in-progress
  epic-2: in-progress
    2-1-payment-integration: review
    2-2-notification-system: ready-for-dev
    2-3-admin-panel: backlog
  epic-2-retrospective: optional
```

The sync script parses this structure and renders it as a Discord-friendly dashboard with progress bars and status icons.

## Setting Up for Your Project

### Prerequisites

- [Hermes Agent](https://hermes-agent.nousresearch.com) installed and configured
- A Discord bot with `Send Messages`, `Create Public Threads`, and `Pin Messages` permissions
- Python 3.10+ (for the sync script)

### 1. Install BMAD Skills

Copy the skill definitions from `skills/` into your Hermes skills directory:

```bash
# For the BMAD method workflow
cp skills/bmad-method-workflow.md ~/.hermes/skills/software-development/bmad-method-workflow/SKILL.md

# For the orchestrator
cp skills/bmad-orchestrator.md ~/.hermes/skills/software-development/bmad-orchestrator/SKILL.md

# For sprint status sync
cp skills/sync-sprint-status.md ~/.hermes/skills/productivity/sync-sprint-status/SKILL.md
```

### 2. Configure the Sync Script

Edit `scripts/sync_sprint_status.py` and update `PROJECT_MAP`:

```python
PROJECT_MAP = {
    "your-project": {
        "channel": "your-discord-channel-name",
        "label": "Your Project — Display Name",
    },
}
```

### 3. Set Environment Variables

Add to `~/.hermes/.env`:

```env
DISCORD_BOT_TOKEN=your-bot-token-here
DISCORD_HOME_CHANNEL=your-home-channel-id
```

### 4. Set Up Cron Sync

In your Hermes config (`~/.hermes/config.yaml`):

```yaml
quick_commands:
  sync-sprint:
    type: alias
    target: "queue Synchronise le sprint-status"
    description: "Sync BMAD sprint status to Discord thread"
```

Or use Hermes' built-in cron system for automatic syncs.

### 5. Install BMAD in Your Project

```bash
cd your-project
npx bmad-method@latest install --directory . --modules bmm --tools claude-code --yes
```

## Lessons Learned

### What Worked Well

- **Subagent isolation** — each BMAD step gets a fresh context window, preventing the degradation that kills long AI sessions
- **Gate-based revision** — forcing PASS/FAIL gates with 3-revision caps prevents endless loops
- **Discord sync** — stakeholders get real-time visibility without learning to read YAML
- **Skill persistence** — Hermes skills survive across sessions, so the methodology knowledge doesn't evaporate

### What Didn't

- **Subagent sandbox routing** — some delegate_task invocations route to Composio's remote sandbox instead of the local filesystem. Mitigation: verify with `git status` after every DS return
- **Status regression** — CR subagents can regress story status (e.g., `done` → `review`). Mitigation: always verify status after CR
- **YAML corruption** — subagents editing `sprint-status.yaml` can break indentation. Mitigation: parse-check after every edit
- **Patch failures** — DS subagents' `patch` calls can silently fail. Mitigation: `git diff --stat HEAD` verification after every DS

### Tips for Adopters

1. **Start with `bmad-method-workflow` only** — add the orchestrator when your projects exceed single-session context capacity
2. **Use different models for DS and CR** — same-model review catches fewer bugs
3. **Keep the orchestrator lean** — it should never read full artifact content, only paths and verdicts
4. **Cap revision loops at 3** — after that, escalate to human. Infinite loops burn context
5. **Always commit between steps** — DS should commit, CR reviews the diff. No commit = no diff to review
6. **Verify status in 3 places** — story `.md` frontmatter, story `.md` body, and `sprint-status.yaml`. They drift apart silently

## Architecture Overview

```
┌─────────────────────────────────────────────────────────┐
│                    Hermes Agent                          │
│                                                          │
│  ┌──────────────────┐    ┌──────────────────────────┐   │
│  │ bmad-method-     │    │  bmad-orchestrator        │   │
│  │ workflow skill   │    │  (state machine)          │   │
│  │                  │    │                            │   │
│  │ • Route to BMAD  │    │  • Dispatch CS subagent    │   │
│  │   skill          │───▶│  • Gate: PASS/FAIL?        │   │
│  │ • Read catalog   │    │  • Dispatch DS subagent    │   │
│  │ • Orient user    │    │  • Gate: PASS/FAIL?        │   │
│  └──────────────────┘    │  • Dispatch CR subagent   │   │
│                          │  • Gate: PASS → Done      │   │
│  ┌──────────────────┐    │  • Revision loop (max 3)  │   │
│  │ sync-sprint-     │    └──────────────────────────┘   │
│  │ status skill     │                                    │
│  │                  │    ┌──────────────────────────┐   │
│  │ • Parse YAML    │    │  Cron Scheduler           │   │
│  │ • Format msg    │    │                            │   │
│  │ • Post Discord  │◀───│  "Every 2h: sync sprint"  │   │
│  └──────────────────┘    └──────────────────────────┘   │
│                                                          │
└─────────────────────────────────────────────────────────┘
         │                              │
         ▼                              ▼
┌─────────────────┐          ┌─────────────────────┐
│  Project Repo    │          │  Discord Server      │
│                 │          │                      │
│  _bmad-output/  │          │  #channel            │
│  ├ sprint-      │  sync    │   └─ 🧵 Sprint-status│
│  │  status.yaml │─────────▶│      (pinned msg)    │
│  ├ story-1.md   │          │                      │
│  ├ story-2.md   │          └─────────────────────┘
│  └ ...          │
└─────────────────┘
```

## Related Projects

- [BMAD Method](https://github.com/bmad-method) — The underlying methodology
- [Hermes Agent](https://hermes-agent.nousresearch.com) — The AI agent framework
- [Antigravity IDE](https://antigravity.dev) — BMAD-native IDE with skill support

## License

MIT — Use, adapt, and share freely. If this helps you automate BMAD in your workflow, I'd love to hear about it.

---

Built by [Jonathan](https://github.com/AlphaPerseii3000) for [VELO49](https://velo49.ch) and [IBC](https://ivoirebusinessclub.com) projects.