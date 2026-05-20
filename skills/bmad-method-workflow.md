---
name: bmad-method-workflow
description: "Enforce BMAD Method as the default execution discipline for project changes. Routes to the correct BMAD skill based on project state."
version: 1.0.0
author: Jonathan @ VELO49
license: MIT
metadata:
  hermes:
    tags: [bmad, methodology, software-development, workflow, project-management]
---

# BMAD Method Workflow for Hermes

## Overview

This skill makes Hermes follow BMAD as the default execution discipline for project changes: orient with `bmad-help`, inspect current artifacts, select the right BMAD skill/workflow, then implement only through the recommended path.

## When to Use

Use this skill whenever:
- The project contains `_bmad/`, `_bmad-output/`, `.agent/skills`, `.agents/skills`, or `.gemini/skills`
- The user asks for any code, architecture, documentation, sprint, or product change in a BMAD project
- The user mentions BMAD, `bmad-help`, epics, stories, sprint planning, PRD, architecture, or code review

## Core Rule

Before changing project files, run the BMAD orientation sequence:

1. **Locate the project root** — verify `_bmad/` or `_bmad-output/` directories exist
2. **Confirm BMAD installation** — check `_bmad/_config/bmad-help.csv`
3. **Read `bmad-help`** — determine current phase and next recommended skill
4. **Read current BMAD artifacts** — inspect only what's needed for the current task
5. **Choose the BMAD workflow** — use the catalog, not memory
6. **Read the specific BMAD skill** — load `SKILL.md` from the project's tool path
7. **State assumptions and success criteria** — before editing code
8. **Implement surgically** — minimal change, preserve project style
9. **Review using BMAD** — run the appropriate review level
10. **Update or preserve BMAD artifacts** — only when the workflow requires it

## Workflow Routing

| Menu Code | Skill | When to Use |
|-----------|-------|-------------|
| SS | bmad-sprint-status | Understand current sprint state and next work |
| CK | bmad-checkpoint-preview | Inspect uncommitted changes before pull/reset |
| QQ | bmad-quick-dev | Small direct change, bug fix, tweak |
| CS | bmad-create-story | Create a story before implementation |
| DS | bmad-dev-story | Implement a prepared story |
| CR | bmad-code-review | Review implemented code before completion |
| CC | bmad-correct-course | Substantial direction change or scope drift |
| ER | bmad-retrospective | End of epic or lesson capture |
| CP | bmad-create-prd | Create Product Requirements Document |
| CA | bmad-create-architecture | Create Architecture Document |
| CE | bmad-create-epics-and-stories | Create Epics and Stories |

## Common Pitfalls

1. **Treating `bmad-help` as a shell command.** It is a BMAD skill/workflow, not a binary.
2. **Skipping project-installed skills.** The project's `.agent/skills` content is the source of truth.
3. **Editing before orientation.** Always inspect artifacts before changing files.
4. **Over-updating artifacts.** BMAD artifacts are project-management state. Only edit when the workflow requires it.
5. **Story dual-Status fields.** Always update both frontmatter `Status:` and body `Status:` plus `sprint-status.yaml` — three locations must agree.

## Response Format

When presenting progress or results, include:
- **BMAD workflow**: selected skill/menu code
- **Artifacts consulted**: key files read
- **Changes made**: concise bullet list
- **Verification**: commands run and outcome
- **Next BMAD step**: e.g., `CR`, `CK`, `SS`, or none