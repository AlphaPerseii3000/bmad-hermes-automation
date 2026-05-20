# Adapting This for Your Project

## Quick Start

### 1. Prerequisites

- [Hermes Agent](https://hermes-agent.nousresearch.com) installed and configured
- A Discord server with a bot that has:
  - `Send Messages` permission
  - `Create Public Threads` permission
  - `Pin Messages` permission
- Python 3.10+ (for the sync script)
- A project using [BMAD Method](https://github.com/bmad-method) v6.5+

### 2. Install BMAD in Your Project

```bash
cd your-project
npx bmad-method@latest install --directory . --modules bmm --tools claude-code --yes
```

This creates the `_bmad/` directory structure with skills and config.

### 3. Copy Skills to Hermes

```bash
HERMES_SKILLS=~/.hermes/skills

# BMAD Method Workflow skill
mkdir -p "$HERMES_SKILLS/software-development/bmad-method-workflow"
cp skills/bmad-method-workflow.md "$HERMES_SKILLS/software-development/bmad-method-workflow/SKILL.md"

# BMAD Orchestrator skill
mkdir -p "$HERMES_SKILLS/software-development/bmad-orchestrator"
cp skills/bmad-orchestrator.md "$HERMES_SKILLS/software-development/bmad-orchestrator/SKILL.md"

# Sprint Status Sync skill
mkdir -p "$HERMES_SKILLS/productivity/sync-sprint-status"
cp skills/sync-sprint-status.md "$HERMES_SKILLS/productivity/sync-sprint-status/SKILL.md"
```

### 4. Configure the Sync Script

Edit `scripts/sync_sprint_status.py` and update the `PROJECT_MAP`:

```python
PROJECT_MAP = {
    "your-project": {
        "channel": "your-discord-channel-name",
        "label": "Your Project — Display Name",
    },
}
```

Copy it to Hermes' scripts directory:

```bash
cp scripts/sync_sprint_status.py ~/.hermes/scripts/
```

### 5. Set Up Discord Bot

1. Create a Discord Application at [Discord Developer Portal](https://discord.com/developers/applications)
2. Create a Bot user with the following permissions:
   - Send Messages
   - Create Public Threads
   - Pin Messages
   - Read Message History
3. Copy the bot token
4. Add the bot to your server using the OAuth2 URL generator
5. Set the environment variables:

```bash
# Add to ~/.hermes/.env
DISCORD_BOT_TOKEN=your-bot-token-here
DISCORD_HOME_CHANNEL=your-home-channel-id
```

### 6. Create Your Sprint

Follow BMAD's workflow to generate your planning artifacts:

```bash
# After running through BMAD phases (Product Brief → PRD → Architecture → Epics)
# You should have:
_your-project/
├── _bmad-output/
│   ├── planning-artifacts/
│   │   ├── prd.md
│   │   ├── architecture.md
│   │   └── epics.md
│   └── implementation-artifacts/
│       └── sprint-status.yaml
```

### 7. Test the Sync

```bash
python3 ~/.hermes/scripts/sync_sprint_status.py your-project
```

You should see:

```
✅ Sprint status synced to #your-channel → thread 'Sprint-status' (msg 1234567890)
```

### 8. Set Up Automatic Sync (Optional)

Add a cron job in your Hermes config:

```yaml
# ~/.hermes/config.yaml
cron:
  - name: sync-ibc-sprint
    schedule: "0 */2 * * *"  # Every 2 hours
    prompt: "Run sync-sprint-status for your-project"
```

Or use the quick command:

```yaml
# ~/.hermes/config.yaml
quick_commands:
  sync-sprint:
    type: alias
    target: "queue Synchronise le sprint-status"
    description: "Sync BMAD sprint status to Discord thread"
```

## Customization

### Adding Status Icons

Edit `STATUS_ICONS` in `sync_sprint_status.py`:

```python
STATUS_ICONS = {
    "done": "✅",
    "in-progress": "🔄",
    "review": "🔎",
    "ready-for-dev": "📋",
    "backlog": "⬜",
    "optional": "⚪",
    "blocked": "🚫",      # Add your own
    "cancelled": "❌",      # Add your own
}
```

### Changing Thread Name

Edit `THREAD_NAME` in `sync_sprint status.py`:

```python
THREAD_NAME = "Sprint-status"  # Change to "Project-Status", "Board", etc.
```

### Multiple Projects

Add more entries to `PROJECT_MAP`:

```python
PROJECT_MAP = {
    "ibc": {
        "channel": "ivoire-business-club",
        "label": "IBC — Ivory Business Club",
    },
    "site-luc": {
        "channel": "luc-horisberger",
        "label": "Site Luc Horisberger",
    },
    "my-new-project": {
        "channel": "project-discussions",
        "label": "My New Project",
    },
}
```

### Custom Sprint Status Paths

Edit `SPRINT_STATUS_REL` if your project uses a different path:

```python
SPRINT_STATUS_REL = "_bmad-output/implementation-artifacts/sprint-status.yaml"
# Or for older BMAD versions:
# SPRINT_STATUS_REL = "_bmad-output/sprint-artifacts/sprint-status.yaml"
```

## Workflow Without Hermes

The `sync_sprint_status.py` script works **standalone** — you don't need Hermes Agent to use it. The only requirements are:

1. Python 3.10+
2. A Discord bot token
3. A `sprint-status.yaml` file

You can run it manually, via cron, or via any CI/CD system:

```bash
# Manual
python3 sync_sprint_status.py my-project

# Force new thread
python3 sync_sprint_status.py my-project --force-new-thread

# Cron (every 2 hours)
0 */2 * * * /usr/bin/python3 /path/to/sync_sprint_status.py my-project
```

## Troubleshooting

| Issue | Cause | Fix |
|-------|-------|-----|
| "DISCORD_BOT_TOKEN missing" | Token not in `.env` or environment | Add to `~/.hermes/.env` or export |
| "Discord channel #xyz not found" | Channel name mismatch | Check exact channel name (lowercase, hyphens) |
| "Thread not found" | Bot lacks thread permissions | Add `Create Public Threads` permission |
| "Message too long" | Sprint status exceeds 2000 chars | Script auto-truncates at 1950 chars |
| YAML parse errors in sprint-status | Corrupted indentation | Check for consistent 2-space indentation |
| Status regression after CR | CR subagent overwrites fields | Always verify 3 locations: frontmatter, body, sprint-status |

## Extending the Framework

### Adding New BMAD Skills

1. Create a SKILL.md in `~/.hermes/skills/<category>/<skill-name>/`
2. Follow the Hermes skill format (YAML frontmatter + markdown body)
3. Include triggers (when to use), steps, and pitfalls
4. Reference it from `bmad-method-workflow`'s routing table

### Integrating with Other Chat Platforms

The sync script uses Discord's API directly. To adapt for:

- **Slack:** Replace the Discord API calls with Slack's `chat.postMessage` and `chat.update`
- **Microsoft Teams:** Use Teams' adaptive cards via Graph API
- **Telegram:** Use Telegram Bot API's `sendMessage` with `message_id` for edits

### Adding CI/CD Hooks

```yaml
# .github/workflows/sync-sprint.yml
name: Sync Sprint Status
on:
  push:
    paths:
      - '_bmad-output/implementation-artifacts/sprint-status.yaml'
jobs:
  sync:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: python3 scripts/sync_sprint_status.py ${{ vars.PROJECT_KEY }}
        env:
          DISCORD_BOT_TOKEN: ${{ secrets.DISCORD_BOT_TOKEN }}
          DISCORD_HOME_CHANNEL: ${{ secrets.DISCORD_HOME_CHANNEL }}
```