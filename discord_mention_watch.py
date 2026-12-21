#!/usr/bin/env python3
"""Discord mention watcher (generic version).

Polls Discord REST every N seconds without using an LLM. Exits with a JSON
event when a mention of, or reply to, the bot is found, so a background
process completion can wake the agent. Empty checks cost no LLM tokens.

Usage:
  DISCORD_BOT_TOKEN='Bot <token>' python3 discord_mention_watch.py \
      --bot-id <bot_user_id> --channels <channel_id,channel_id,...>

Notes:
  - Never commit the token. Pass it through a secure credential store /
    environment variable only.
  - Seen IDs are kept in a separate state file so the agent's normal
    unread watermark is not consumed.
  - On HTTP 429, stop instead of retry-looping.
  - After handling an event, start the watcher again. A periodic (e.g.
    hourly) check should also restart it if it died.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

API = "https://discord.com/api/v10"


def request(token: str, path: str):
    req = urllib.request.Request(
        API + path,
        headers={"Authorization": token, "User-Agent": "mention-watch/1.0"},
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        return json.loads(res.read().decode("utf-8"))


def is_for_bot(message: dict, bot_id: str) -> bool:
    author = message.get("author", {})
    if author.get("id") == bot_id:
        return False
    if any(m.get("id") == bot_id for m in message.get("mentions", [])):
        return True
    ref = message.get("referenced_message") or {}
    return (ref.get("author") or {}).get("id") == bot_id


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--bot-id", required=True)
    parser.add_argument("--channels", required=True,
                        help="Comma-separated channel IDs")
    parser.add_argument("--interval", type=int, default=60)
    parser.add_argument("--max-seconds", type=int, default=3300)
    parser.add_argument("--state", default="discord-watch-state.json")
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()

    token = os.environ.get("DISCORD_BOT_TOKEN", "")
    if not token:
        print("DISCORD_BOT_TOKEN is not set", file=sys.stderr)
        return 2
    if not token.startswith("Bot "):
        token = "Bot " + token

    channels = [c.strip() for c in args.channels.split(",") if c.strip()]
    state_path = Path(args.state)
    try:
        seen = json.loads(state_path.read_text()).get("seen", {})
    except (FileNotFoundError, json.JSONDecodeError):
        seen = {}

    deadline = time.monotonic() + args.max_seconds
    while True:
        events = []
        try:
            for channel_id in channels:
                after = seen.get(channel_id)
                path = f"/channels/{channel_id}/messages?limit=50"
                if after:
                    path += f"&after={after}"
                for message in reversed(request(token, path)):
                    seen[channel_id] = message["id"]
                    if is_for_bot(message, args.bot_id):
                        author = message.get("author", {})
                        events.append({
                            "channel_id": channel_id,
                            "message_id": message["id"],
                            "timestamp": message.get("timestamp"),
                            "author": author.get("global_name")
                            or author.get("username"),
                            "author_id": author.get("id"),
                            "content": (message.get("content") or "")[:1000],
                        })
        except urllib.error.HTTPError as e:
            # 429: stop this run instead of retry-looping.
            print(json.dumps({"event": "http_error", "status": e.code}))
            return 1
        state_path.write_text(
            json.dumps({"seen": seen}, ensure_ascii=False, indent=2))
        if events:
            print(json.dumps({"event": "mention_or_reply", "events": events},
                             ensure_ascii=False))
            return 0
        if args.once:
            print(json.dumps({"event": "none"}))
            return 0
        if time.monotonic() + args.interval > deadline:
            print(json.dumps({"event": "timeout_no_mention"}))
            return 0
        time.sleep(args.interval)


if __name__ == "__main__":
    raise SystemExit(main())
