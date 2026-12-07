#!/usr/bin/env python3
"""Discord Bot API helper for a Muse persona bot.

The bot token lives in the registered connection custom.discord-bot and is
never handled here directly: this helper fetches a surrogate from authd and
puts it in the Authorization header; the real credential, which is the whole
"Bot <token>" value, is substituted on egress to discord.com only. Do not
prepend "Bot " in code, because the surrogate swap only works when the
surrogate is the whole header value.
"""
import json
import os
import sys
import urllib.request
import urllib.error

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request, read_response_body

CREDENTIAL = "custom.discord-bot"
ALLOWED_HOSTS = ["discord.com"]
BASE = "https://discord.com/api/v10"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("redirect refused, verify the endpoint")


def call(method, path, body=None):
    url = BASE + path
    data = None
    headers = {"User-Agent": "MuseBot (custom.discord-bot, 1.0)"}
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    # The stored credential already carries the "Bot " scheme prefix; the
    # connector placement puts it verbatim into the Authorization header.
    add_surrogate_to_request(request, CREDENTIAL, allowed_hosts=ALLOWED_HOSTS)
    try:
        with urllib.request.build_opener(NoRedirect()).open(request, timeout=30) as response:
            raw = read_response_body(response)
            return response.status, json.loads(raw.decode("utf-8")) if raw else {}
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")
        return e.code, {"error": raw}


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "me"
    if cmd == "me":
        status, data = call("GET", "/users/@me")
    elif cmd == "guilds":
        status, data = call("GET", "/users/@me/guilds")
    elif cmd == "channels":
        status, data = call("GET", f"/guilds/{sys.argv[2]}/channels")
    elif cmd == "messages":
        limit = sys.argv[3] if len(sys.argv) > 3 else "10"
        status, data = call("GET", f"/channels/{sys.argv[2]}/messages?limit={limit}")
    elif cmd == "post":
        status, data = call("POST", f"/channels/{sys.argv[2]}/messages", {"content": sys.argv[3]})
    elif cmd == "reply":
        status, data = call("POST", f"/channels/{sys.argv[2]}/messages",
                            {"content": sys.argv[4],
                             "message_reference": {"message_id": sys.argv[3]}})
    elif cmd == "typing":
        status, data = call("POST", f"/channels/{sys.argv[2]}/typing")
    elif cmd == "dms":
        status, data = call("GET", "/users/@me/channels")
    elif cmd == "dm":
        status, data = call("POST", "/users/@me/channels", {"recipient_id": sys.argv[2]})
        if status < 300 and data.get("id"):
            chan = data["id"]
            try:
                reg_path = os.path.expanduser("~/hooks/state/discord-bot/dm-channels.json")
                try:
                    with open(reg_path, encoding="utf-8") as f:
                        reg = json.load(f)
                except (FileNotFoundError, json.JSONDecodeError):
                    reg = []
                if not any(r.get("channel_id") == chan for r in reg):
                    reg.append({"channel_id": chan, "recipient_id": sys.argv[2],
                                "recipient": (data.get("recipients") or [{}])[0].get("username", "")})
                    with open(reg_path, "w", encoding="utf-8") as f:
                        json.dump(reg, f, ensure_ascii=False)
            except OSError:
                pass
            status, data = call("POST", f"/channels/{chan}/messages", {"content": sys.argv[3]})
    else:
        print(f"unknown command: {cmd}", file=sys.stderr)
        return 2
    print(json.dumps({"status": status, "data": data}, ensure_ascii=False, indent=1))
    return 0 if status < 300 else 1


if __name__ == "__main__":
    sys.exit(main())
