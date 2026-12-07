#!/usr/bin/env python3
"""Poll Discord for messages that should wake the bot.

A lightweight script polls the REST API, filters for
triggers (mentions of the bot, replies to the bot, any human message in the
trigger channel, and the trigger word outside the excluded channel), and prints
the triggers as JSON on stdout. It never posts anything itself.

State (last seen message id per channel) lives in
~/hooks/state/discord-bot/state.json. With --init it only records the
current latest ids and prints nothing. With DRY=1 in the environment it
detects but does not advance state.
"""
import json
import os
import sys
import urllib.parse

sys.path.insert(0, os.path.expanduser("~/workspace/custom-connectors/custom.discord-bot/bin"))
import discord_api  # noqa: E402

GUILD_IDS = ["REPLACE_ME_GUILD_ID_1"]  # 対象サーバーIDをすべて列挙する。複数可
BOT_ID = "REPLACE_ME_BOT_USER_ID"  # BotのユーザーID
TRIGGER_WORD = "REPLACE_ME_TRIGGER_WORD"  # 例: Botの名前。本文に含まれるとトリガーになる
TRIGGER_CHANNEL = "REPLACE_ME_TRIGGER_CHANNEL_ID"  # このチャンネルの発言は全件がトリガーになる専用チャンネル
EXCLUDE_CHANNEL = "REPLACE_ME_EXCLUDE_CHANNEL_ID"  # 名前が含まれてもトリガーにしないチャンネル。不要なら "0"
STATE_PATH = os.path.expanduser("~/hooks/state/discord-bot/state.json")


def load_state():
    try:
        with open(STATE_PATH, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {"channels": {}, "last_seen": {}}


def save_state(state):
    tmp = STATE_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False)
    os.replace(tmp, STATE_PATH)


def text_channels():
    out = []
    for gid in GUILD_IDS:
        status, data = discord_api.call("GET", f"/guilds/{gid}/channels")
        if status != 200:
            raise RuntimeError(f"channels fetch failed: {status}")
        out += [c for c in data if c.get("type") in (0, 5)]
    return out


def fetch_after(channel_id, after_id):
    q = urllib.parse.urlencode({"limit": 50, "after": after_id})
    status, data = discord_api.call("GET", f"/channels/{channel_id}/messages?{q}")
    if status != 200:
        raise RuntimeError(f"messages fetch failed for {channel_id}: {status}")
    return data


def latest_id(channel_id):
    status, data = discord_api.call("GET", f"/channels/{channel_id}/messages?limit=1")
    if status != 200:
        raise RuntimeError(f"latest fetch failed for {channel_id}: {status}")
    return data[0]["id"] if data else "0"


def dm_channels():
    # Bots cannot list their DM channels via GET /users/@me/channels (it
    # returns []), so DM channels are tracked in a registry file that the
    # discord_api.py `dm` command appends to whenever it opens a DM.
    reg_path = os.path.expanduser("~/hooks/state/discord-bot/dm-channels.json")
    try:
        with open(reg_path, encoding="utf-8") as f:
            reg = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return []
    return [{"id": r["channel_id"], "name": "DM:" + (r.get("recipient") or "?"), "dm": True}
            for r in reg if r.get("channel_id")]


def is_trigger(msg, channel_id, is_dm=False):
    author = msg.get("author", {})
    if author.get("id") == BOT_ID or author.get("bot") or msg.get("webhook_id"):
        return False
    content = msg.get("content", "")
    if is_dm:
        return True
    mentioned = any(u.get("id") == BOT_ID for u in msg.get("mentions", []))
    ref = msg.get("referenced_message") or {}
    reply_to_bot = (ref.get("author") or {}).get("id") == BOT_ID
    if mentioned or reply_to_bot:
        return True
    if channel_id == TRIGGER_CHANNEL:
        return True
    if channel_id != EXCLUDE_CHANNEL and TRIGGER_WORD in content:
        return True
    return False


def main():
    init = "--init" in sys.argv
    dry = os.environ.get("DRY") == "1"
    state = load_state()
    channels = text_channels()
    channels += dm_channels()
    state["channels"] = {c["id"]: c["name"] for c in channels}
    triggers = []
    for c in channels:
        cid = c["id"]
        last = state["last_seen"].get(cid)
        if last is None:
            state["last_seen"][cid] = latest_id(cid)
            continue
        msgs = fetch_after(cid, last)
        if not msgs:
            continue
        newest = max(int(m["id"]) for m in msgs)
        if not init and not dry:
            state["last_seen"][cid] = str(newest)
        elif init:
            state["last_seen"][cid] = str(newest)
        for m in sorted(msgs, key=lambda x: int(x["id"])):
            if is_trigger(m, cid, bool(c.get("dm"))):
                triggers.append({
                    "channel_id": cid,
                    "channel_name": c["name"],
                    "message_id": m["id"],
                    "author": m.get("author", {}).get("username", ""),
                    "author_id": m.get("author", {}).get("id", ""),
                    "content": m.get("content", "")[:500],
                })
    if init or not dry:
        save_state(state)
    if triggers and not init:
        print(json.dumps({"triggers": triggers}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
