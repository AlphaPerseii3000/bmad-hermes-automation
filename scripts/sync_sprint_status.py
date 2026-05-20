#!/usr/bin/env python3
"""Synchronize BMAD sprint-status.yaml to a Discord thread.

Usage:
    python3 sync_sprint_status.py <project_key> [--force-new-thread]

Project keys map to Discord channels via PROJECT_MAP below.
Creates a thread named "Sprint-status" in the target channel and pins
the status message. On subsequent runs, the pinned message is edited.

With --force-new-thread, close the old thread and create a fresh one.
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

HOME = Path.home() / ".hermes"
ENV_PATH = HOME / ".env"
STATE_PATH = HOME / "discord_sprint_status.json"
API = "https://discord.com/api/v10"
THREAD_NAME = "Sprint-status"

# ── Project → Discord channel mapping ────────────────────────────────
PROJECT_MAP: dict[str, dict] = {
    "ibc": {
        "channel": "ivoire-business-club",
        "label": "IBC — Ivory Business Club",
    },
    "site-luc": {
        "channel": "luc-horisberger",
        "label": "Site Luc Horisberger",
    },
}

PROJECTS_DIR = Path.home() / "projects"
SPRINT_STATUS_REL = "_bmad-output/implementation-artifacts/sprint-status.yaml"


# ── Environment helpers ──────────────────────────────────────────────
def load_env_var(name: str) -> str | None:
    val = os.getenv(name)
    if val:
        return val
    if not ENV_PATH.exists():
        return None
    for line in ENV_PATH.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        if key.strip() == name:
            return value.strip().strip('"').strip("'") or None
    return None


# ── Discord API helpers ──────────────────────────────────────────────
def api(method: str, path: str, token: str, data: dict | None = None):
    body = None if data is None else json.dumps(data).encode("utf-8")
    req = urllib.request.Request(
        API + path,
        data=body,
        method=method,
        headers={
            "Authorization": f"Bot {token}",
            "Content-Type": "application/json",
            "User-Agent": "HermesSprintSync/1.0",
        },
    )
    while True:
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read().decode("utf-8")
                return json.loads(raw) if raw else None
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8", errors="replace")
            if exc.code == 429:
                try:
                    retry_after = float(json.loads(raw).get("retry_after", 1))
                except Exception:
                    retry_after = 1
                time.sleep(retry_after)
                continue
            raise RuntimeError(f"Discord API {method} {path} failed: HTTP {exc.code} {raw}") from exc


def find_channel_by_name(guild_id: str, channel_name: str, token: str) -> dict | None:
    channels = api("GET", f"/guilds/{guild_id}/channels", token)
    return next((c for c in channels if c.get("name") == channel_name and c.get("type") in (0, 5)), None)


def find_or_create_thread(channel_id: str, thread_name: str, guild_id: str, token: str) -> dict:
    """Find an active/public thread by name in a channel, or create one."""
    # List active threads visible to the bot in the channel
    # Use /channels/{id}/threads/archived/public to also check archived
    # First, try listing public archived threads (which also returns active ones the bot can see)
    try:
        archived = api("GET", f"/channels/{channel_id}/threads/archived/public", token)
        if archived and isinstance(archived, dict):
            for t in archived.get("threads", []):
                if t.get("name", "").lower().strip() == thread_name.lower().strip():
                    # Unarchive if needed
                    if t.get("archived"):
                        api("PATCH", f"/channels/{t['id']}", token, {"archived": False, "locked": False})
                    return t
    except RuntimeError:
        pass

    # Not found — create a thread by sending a message first, then threading it
    # Discord requires a message to create a public thread from
    initial_msg = api("POST", f"/channels/{channel_id}/messages", token, {
        "content": f"🧵 **Thread Sprint-status** — Mis à jour automatiquement via /sync-sprint"
    })
    thread = api("POST", f"/channels/{channel_id}/messages/{initial_msg['id']}/threads", token, {
        "name": thread_name,
        "auto_archive_duration": 10080,  # 7 days
    })
    return thread


# ── Sprint status parsing ────────────────────────────────────────────
def parse_sprint_status(yaml_path: Path) -> dict:
    """Parse sprint-status.yaml into structured data."""
    content = yaml_path.read_text(encoding="utf-8")
    dev_status = {}
    meta = {}

    in_dev_status = False
    for line in content.splitlines():
        stripped = line.strip()
        if stripped.startswith("#") or not stripped:
            continue
        if stripped == "development_status:":
            in_dev_status = True
            continue
        if in_dev_status:
            # Only parse indented lines under development_status
            if line and not line[0].isspace() and not stripped.startswith("-"):
                # We've left the dev_status block
                in_dev_status = False
                continue
            if ":" in stripped:
                key, val = stripped.split(":", 1)
                dev_status[key.strip()] = val.strip()
        else:
            if ":" in stripped:
                key, val = stripped.split(":", 1)
                meta[key.strip()] = val.strip()

    return {"meta": meta, "development_status": dev_status}


def format_sprint_message(project_key: str, sprint_data: dict) -> str:
    """Format sprint status as a Discord-friendly Markdown message."""
    info = PROJECT_MAP.get(project_key, {})
    label = info.get("label", project_key)
    dev_status = sprint_data["development_status"]

    now = datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M %Z")

    STATUS_ICONS = {
        "done": "✅",
        "in-progress": "🔄",
        "review": "🔎",
        "ready-for-dev": "📋",
        "backlog": "⬜",
        "optional": "⚪",
    }

    # Group stories by epic
    epics: dict[str, list[tuple[str, str]]] = {}
    epic_order: list[str] = []
    current_epic = None

    for key, status in dev_status.items():
        if key.startswith("epic-"):
            current_epic = key
            epic_order.append(key)
            epics[key] = {"status": status, "stories": []}
        elif current_epic and key.startswith(current_epic.replace("epic-", "") + "-"):
            epics[current_epic]["stories"].append((key, status))
        elif current_epic:
            # retrospective or other entries under this epic
            epics[current_epic]["stories"].append((key, status))

    lines = [
        f"📊 **Sprint Status — {label}**",
        f"_Dernière synchro: {now}_",
        "",
    ]

    for epic_key in epic_order:
        epic_info = epics[epic_key]
        epic_status = epic_info["status"]
        stories = epic_info["stories"]
        icon = STATUS_ICONS.get(epic_status, "❓")

        # Extract epic number
        epic_num = epic_key.replace("epic-", "")

        done_count = sum(1 for _, s in stories if s == "done")
        total = len(stories)
        bar_len = min(total, 20)
        filled = int(bar_len * done_count / total) if total else 0
        progress_bar = "█" * filled + "░" * (bar_len - filled)

        lines.append(f"### {icon} **{epic_key}** — _{epic_status}_")
        lines.append(f"`[{progress_bar}]` {done_count}/{total} stories")
        lines.append("")

        for story_key, story_status in stories:
            s_icon = STATUS_ICONS.get(story_status, "❓")
            lines.append(f"  {s_icon} `{story_key}` — _{story_status}_")

        lines.append("")

    lines.append("_Automatisé via /sync-sprint_")
    content = "\n".join(lines)

    if len(content) > 1950:
        content = content[:1940] + "\n\n…tronqué."
    return content


# ── Main sync logic ──────────────────────────────────────────────────
def sync_project(project_key: str, force_new_thread: bool = False) -> int:
    if project_key not in PROJECT_MAP:
        print(f"Unknown project: {project_key}. Available: {', '.join(PROJECT_MAP.keys())}", file=sys.stderr)
        return 1

    project_dir = PROJECTS_DIR / project_key
    sprint_path = project_dir / SPRINT_STATUS_REL
    if not sprint_path.exists():
        print(f"sprint-status.yaml not found at {sprint_path}", file=sys.stderr)
        return 1

    token = load_env_var("DISCORD_BOT_TOKEN")
    home_channel_id = load_env_var("DISCORD_HOME_CHANNEL")
    if not token:
        print("DISCORD_BOT_TOKEN missing", file=sys.stderr)
        return 1
    if not home_channel_id:
        print("DISCORD_HOME_CHANNEL missing", file=sys.stderr)
        return 1

    # Get guild from home channel
    home_channel = api("GET", f"/channels/{home_channel_id}", token)
    guild_id = home_channel.get("guild_id")
    if not guild_id:
        print("Home channel is not a guild channel", file=sys.stderr)
        return 1

    # Find target channel
    channel_name = PROJECT_MAP[project_key]["channel"]
    target_channel = find_channel_by_name(guild_id, channel_name, token)
    if not target_channel:
        print(f"Discord channel #{channel_name} not found in guild", file=sys.stderr)
        return 1

    channel_id = target_channel["id"]

    # Parse and format sprint status
    sprint_data = parse_sprint_status(sprint_path)
    content = format_sprint_message(project_key, sprint_data)

    # Load state
    state = {}
    if STATE_PATH.exists():
        try:
            state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass

    project_state = state.get(project_key, {})

    # Find or create thread
    if force_new_thread:
        thread_id = None
    else:
        thread = find_or_create_thread(channel_id, THREAD_NAME, guild_id, token)
        thread_id = thread["id"] if thread else None

    if not thread_id:
        # Force create new thread
        initial_msg = api("POST", f"/channels/{channel_id}/messages", token, {
            "content": f"🧵 **Thread Sprint-status** — Mis à jour automatiquement via /sync-sprint"
        })
        thread = api("POST", f"/channels/{channel_id}/messages/{initial_msg['id']}/threads", token, {
            "name": THREAD_NAME,
            "auto_archive_duration": 10080,
        })
        thread_id = thread["id"]

    # Find existing pinned message or create one
    existing_msg_id = project_state.get("message_id") if project_state.get("thread_id") == thread_id else None

    if existing_msg_id:
        try:
            api("PATCH", f"/channels/{thread_id}/messages/{existing_msg_id}", token, {"content": content})
            message_id = existing_msg_id
        except RuntimeError:
            msg = api("POST", f"/channels/{thread_id}/messages", token, {"content": content})
            message_id = msg["id"]
    else:
        msg = api("POST", f"/channels/{thread_id}/messages", token, {"content": content})
        message_id = msg["id"]
        try:
            api("PUT", f"/channels/{thread_id}/pins/{message_id}", token)
        except RuntimeError:
            pass  # Pinning may fail if already pinned

    # Save state
    state[project_key] = {
        "thread_id": thread_id,
        "channel_id": channel_id,
        "message_id": message_id,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    tmp = STATE_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(STATE_PATH)

    print(f"✅ Sprint status synced to #{channel_name} → thread '{THREAD_NAME}' (msg {message_id})")
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(f"Usage: {sys.argv[0]} <project_key> [--force-new-thread]", file=sys.stderr)
        print(f"Available projects: {', '.join(PROJECT_MAP.keys())}", file=sys.stderr)
        raise SystemExit(1)

    project_key = sys.argv[1]
    force_new = "--force-new-thread" in sys.argv
    raise SystemExit(sync_project(project_key, force_new_thread=force_new))