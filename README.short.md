# BMAD + Hermes Agent Automation

> How I automated the [BMAD Method](https://github.com/bmad-method) inside [Hermes Agent](https://hermes-agent.nousresearch.com) — from AI-native project management to real-time Discord sprint dashboards.

**⚠️ This repo is a showcase and reference implementation.** It documents the architecture, skills, and scripts I use to automate BMAD workflows with Hermes. The actual implementation lives in your Hermes skills directory and your project's BMAD config.

## What's Inside

- **`skills/`** — Hermes skill definitions (the brains)
  - `bmad-method-workflow.md` — Routing engine that inspects project state and selects the right BMAD skill
  - `bmad-orchestrator.md` — Delegation engine that dispatches fresh subagents per BMAD step
  - `sync-sprint-status.md` — Discord sprint dashboard sync
- **`scripts/`** — Standalone Python script for syncing sprint status to Discord
  - `sync_sprint_status.py` — No Hermes dependency; works standalone
- **`docs/`** — Deep dives
  - `architecture-diagram.md` — How the pieces fit together
  - `bmad-cycle.md` — The CS → DS → CR cycle explained
  - `gate-taxonomy.md` — Gate-based revision loops
  - `adapting-this-for-your-project.md` — Setup guide

## Quick Links

- 📖 [Full README](README.md)
- 🏗️ [Architecture](docs/architecture-diagram.md)
- 🔄 [BMAD Cycle (CS → DS → CR)](docs/bmad-cycle.md)
- 🚦 [Gate Taxonomy](docs/gate-taxonomy.md)
- 🛠️ [Setup Guide](docs/adapting-this-for-your-project.md)

## The Problem

BMAD is powerful but manual: context windows fill up during long implementation cycles, story status drifts between files, and stakeholders have no real-time visibility into sprint progress.

## The Solution

Three layers of automation inside Hermes:

1. **Skills Layer** — Persistent instruction sets that enforce BMAD discipline and route to the right workflow
2. **Orchestrator Layer** — Subagent delegation with context isolation and gate-based revision loops
3. **Automation Layer** — Python script + Discord API for real-time sprint dashboards

## License

MIT — Use, adapt, and share freely.