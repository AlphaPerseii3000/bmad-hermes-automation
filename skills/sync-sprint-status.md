---
name: sync-sprint-status
description: "Synchronize BMAD sprint-status.yaml to a Discord thread. Reads the project's sprint-status.yaml, formats it as a readable dashboard, and posts/updates a pinned message in the project's Discord thread."
version: 1.0.0
author: Jonathan @ VELO49
license: MIT
metadata:
  hermes:
    tags: [bmad, sprint, discord, sync, dashboard]
---

# Sync Sprint Status

Synchronize a project's BMAD sprint-status.yaml to a Discord thread, providing an at-a-glance dashboard of epic and story progress.

## Usage

Tell Hermes:
- "Synchronise le sprint-status de [project]"
- "/sync-sprint [project]"
- "Sync sprint status for [project]"

## How It Works

1. **Resolve project** — Match the project name to a key in `PROJECT_MAP`
2. **Run the sync script**:
   ```bash
   python3 ~/.hermes/scripts/sync_sprint_status.py <project_key>
   ```
3. **Report result** — The script prints success or error

### Force New Thread

If the existing thread is broken:
```bash
python3 ~/.hermes/scripts/sync_sprint_status.py <project_key> --force-new-thread
```

## Adding New Projects

Edit `PROJECT_MAP` in `sync_sprint_status.py`:

```python
PROJECT_MAP = {
    "ibc": {"channel": "ivoire-business-club", "label": "IBC — Ivory Business Club"},
    "site-luc": {"channel": "luc-horisberger", "label": "Site Luc Horisberger"},
    # Add new projects here
}
```

## Dashboard Format

The Discord message shows:

```
📊 Sprint Status — IBC — Ivory Business Club
_Dernière synchro: 2026-05-20 11:28 UTC_

### ✅ epic-1 — _done_
`[████████████████░░░░]` 4/5 stories

  ✅ `1-1-auth-system` — _done_
  ✅ `1-2-user-registration` — _done_
  🔄 `1-3-dashboard` — _in-progress_

### 🔄 epic-2 — _in-progress_
`[██████░░░░░░░░░░░░░░]` 2/5 stories
  ...
```

## Features

- **Idempotent** — edits the pinned message on subsequent runs
- **Auto-creates Discord threads** if they don't exist
- **Force new thread** with `--force-new-thread`
- **Rate-limit aware** — handles Discord 429s with retry-after
- **Truncates at 1950 chars** to stay under Discord's 2000-char limit

## Troubleshooting

| Issue | Cause | Fix |
|-------|-------|-----|
| "DISCORD_BOT_TOKEN missing" | Token not in `.env` | Add to `~/.hermes/.env` |
| "Discord channel not found" | Channel name mismatch | Check exact name (lowercase, hyphens) |
| Thread not found | Bot lacks permissions | Add `Create Public Threads` permission |
| Message too long | Sprint status exceeds 2000 chars | Auto-truncates at 1950 |