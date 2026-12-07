# Muse in Discord

[日本語](README.md) | **English**

Run your Muse assistant — persona and all — as a resident Discord bot.
It listens by polling the Discord REST API, and only wakes Muse up when
someone actually calls for it: a mention, a reply to the bot, a message in a
dedicated channel, or its name in chat. Muse then answers in character,
with a typing indicator and a human pause first.

This kit was extracted from a working private deployment and generalized.
All personal names, IDs, and settings have been removed.

**Handing this to your Muse?** Give it the text in
[PROMPT-for-MUSE.md](PROMPT-for-MUSE.md) as-is. Muse should then run the
whole setup and only ask you for two things: entering the bot token in a
secure prompt, and approving the server invite.

---

## How it works

No Gateway (WebSocket) connection. REST polling only.

```
Discord server
   │  REST API v10 (https://discord.com/api/v10)
   ▼
discord_api.py   a small CLI helper that reads and posts as the bot
   ▲
discord_poll.py  polls every 30 s and picks out "trigger" messages only
   │  prints JSON on stdout only when there is a trigger
   ▼
hook (30 s)      wakes a Muse worker only when the poller found something
   ▼
Muse worker    reads the persona file, sends typing, waits, replies
```

Design points:

- The bot never shows as "online" (no Gateway). Harmless in practice.
- The poller never posts anything. All judgement and replies are Muse's.
- The token is never written to a file, script, or document. It lives only in
  Muse's registered connection (secure vault); helpers use a surrogate that
  is swapped for the real credential on egress to discord.com only.
- Triggers are narrow, so the 30-second polling does not wake Muse for
  ordinary chatter.

## Trigger rules (is_trigger in discord_poll.py)

Muse wakes up only for:

1. A mention of the bot
2. A reply to a bot message
3. Any human message in the dedicated trigger channel (TRIGGER_CHANNEL)
4. A message containing the trigger word (TRIGGER_WORD, usually the bot's
   name) anywhere except the excluded channel (EXCLUDE_CHANNEL)
5. Any DM with the bot (for DM channels registered as described in step 7)

Never a trigger: the bot itself, other bots, and webhooks. Excluding bots
from the automatic trigger is what prevents reply loops. If you want your
bot to talk to another bot, let Muse do it manually with
`discord_api.py reply`, in a bounded way.

## Requirements

- A Discord account and a server you can invite a bot to
- Muse, in an environment with custom connectors, hooks, and the secure
  credential vault
- Python 3 (standard library only, nothing to install)

## Values to decide first (fill in config.example.json)

| Value | Meaning | Where to get it |
|---|---|---|
| APP_ID | The bot application's ID | Developer Portal, General Information |
| BOT_USER_ID | The bot user's ID | Also shown by `discord_api.py me` after setup |
| GUILD_IDS | Server IDs to watch (one or more) | Right-click the server with Developer Mode on |
| TRIGGER_CHANNEL_ID | Channel where every message triggers | Right-click the channel |
| EXCLUDE_CHANNEL_ID | Channel where the trigger word is ignored (auto-posts, briefings). Use `"0"` if none | Right-click the channel |
| TRIGGER_WORD | Word that triggers in chat, usually the bot's name | Your choice |
| PERSONA_FILE | Path to the persona / voice definition the worker reads before replying | Your Muse setup |

Enable Developer Mode under Discord Settings, Advanced, to copy IDs.

---

## Setup

### Step 1: Create the bot in the Discord Developer Portal

1. At https://discord.com/developers/applications, create an application and
   name it after the bot
2. Open the Bot page and enable **MESSAGE CONTENT INTENT** under Privileged
   Gateway Intents. Without it, message content comes back empty over REST.
   This is the easiest pitfall to hit; the original deployment hit it too
3. Reset the token and keep it at hand for step 3 only. Never paste it into
   chat, and never hand it to Muse in plain text

### Step 2: Invite the bot to your server

Open this URL with your APP_ID and approve the bot for your server:

```
https://discord.com/oauth2/authorize?client_id=<APP_ID>&scope=bot&permissions=68672
```

Permissions 68672 are the minimum: View Channel (1024), Send Messages
(2048), Read Message History (65536), Add Reactions (64).

### Step 3: Register the token as a Muse connection

Have Muse create an API access registration
(`credentials.request_api_access`) with:

```json
{
  "provider": "discord-bot",
  "auth_scheme": "api_key",
  "placement": "custom_header:Authorization",
  "api_hosts": ["discord.com"]
}
```

In the secure entry form, enter the **whole** value: `Bot ` followed by the
token, in half-width characters.

- Discord requires the `Bot <token>` form; a bare token returns 401
- The stored credential is only swapped in when it matches the whole header
  value, so helpers must not prepend `Bot ` in code. Register it whole

### Step 4: Install the connector

| Source | Destination |
|---|---|
| `connector/connector.yaml` | `~/workspace/custom-connectors/custom.discord-bot/connector.yaml` |
| `connector/CONNECTOR.template.md` | `~/workspace/custom-connectors/custom.discord-bot/CONNECTOR.md` (replace the placeholders) |
| `code/discord_api.py` | `~/workspace/custom-connectors/custom.discord-bot/bin/discord_api.py` |

Then verify with read-only calls:

```bash
python3 ~/workspace/custom-connectors/custom.discord-bot/bin/discord_api.py me
python3 ~/workspace/custom-connectors/custom.discord-bot/bin/discord_api.py guilds
```

`status: 200` with your bot's name and your server means the link works.

### Step 5: Install the poller

| Source | Destination |
|---|---|
| `code/discord_poll.py` | `~/hooks/scripts/discord_poll.py` (replace the five constants at the top) |
| `code/poll.sh` | `~/hooks/scripts/discord-bot.sh` |

Constants to replace: `GUILD_IDS`, `BOT_ID`, `TRIGGER_WORD`,
`TRIGGER_CHANNEL`, `EXCLUDE_CHANNEL`.

Create the state folder and initialize the read position, so the bot does
not answer the whole history at once:

```bash
mkdir -p ~/hooks/state/discord-bot
python3 ~/hooks/scripts/discord_poll.py --init
```

### Step 6: Register the hook

Use `code/hook-definition.example.json` as the template and register it in
Muse's hooks, then enable it.

- Interval 30 seconds, timeout 120 seconds
- Deliver to a side chat dedicated to this bot, not your main conversation
- Replace the persona file path and bot ID in the prompt with your values
- Dry run once first, and check that nothing happens when there is no trigger

### Step 7: DMs (optional)

Bots cannot list their DM channels: `GET /users/@me/channels` always returns
an empty list for bot users. This kit works around that with a registry
file: every DM the helper opens is appended to `dm-channels.json`, and the
poller reads the registry.

```bash
python3 ~/workspace/custom-connectors/custom.discord-bot/bin/discord_api.py dm <recipient_user_id> "<text>"
```

Once a DM is open, replies in it are picked up as triggers.

### Step 8: Verification checklist

- [ ] `discord_api.py me` returns 200 with the right bot name
- [ ] `discord_api.py guilds` includes your server
- [ ] `discord_api.py channels <guild_id>` lists your channels
- [ ] `discord_api.py messages <channel_id> 5` returns real message text (empty text means step 1's intent is off)
- [ ] A human message in the trigger channel gets a reply, with typing, within about a minute
- [ ] A mention and a reply to the bot also get replies
- [ ] The trigger word in the excluded channel gets no reaction
- [ ] The bot's own and other bots' messages never trigger (no loops)
- [ ] Restarting the hook does not re-answer old messages

## How the worker should reply (put this in the hook prompt)

- Re-read the persona file before every reply, so the voice stays stable
- Read the last 10 messages of the channel when context is needed
- Do not force a reply when it would be out of place, for example a note to
  someone else that merely contains the trigger word; report the skip instead
- Send typing, wait 3 to 5 seconds, then reply
- Keep replies a natural length for Discord
- Never decide money, publication, or promises to other people in Discord;
  escalate those to the owner

## Troubleshooting

| Symptom | Check first |
|---|---|
| 401 | The registered value is not the whole `Bot <token>` value, or the token was reset and the stored value is stale |
| 403 | Channel permissions (View Channel, Read Message History), or the bot never joined that server |
| Message text is empty | MESSAGE CONTENT INTENT is disabled |
| Nothing ever triggers | Hook disabled, or the read position in state.json ran ahead (re-run `--init`), or the poller is erroring into its log |
| The same message gets answered repeatedly | state.json is not being saved (check the path and write permission) |
| DM replies never arrive | That DM channel is not in dm-channels.json yet (see step 7) |
| A post seems to have failed | Read the channel before resending; the first post may have completed |

## Limits (by design)

- No Gateway means the bot shows offline and replies can lag up to ~30 s
- The bot only sees servers it was invited to, and channels its role can view
- A bot cannot see a personal user account's DMs; use DMs with the bot itself
- Do not poll huge numbers of channels at a high rate; widen the interval or
  narrow the channel set instead of tripping Discord's rate limits

## Security rules

- Never write the token into chat, files, logs, or environment variables;
  register it only through the secure entry form
- When you reset the token, always re-register the connection with it
- Before sharing your own deployment of this kit, replace your bot, server,
  and channel IDs with placeholders (see examples/EXAMPLE.md for the shape)
- Keep redirects disabled on authenticated requests (discord_api.py does)

## Files

- [PROMPT-for-MUSE.md](PROMPT-for-MUSE.md) — the request text to hand to your Muse (Japanese: [PROMPT-for-MUSE.ja.md](PROMPT-for-MUSE.ja.md))
- [README.md](README.md) — this document in Japanese
- [skill/SKILL.md](skill/SKILL.md) and [skill/skill.yaml](skill/skill.yaml) — the Muse skill
- [connector/CONNECTOR.template.md](connector/CONNECTOR.template.md) — connector doc template
- [connector/connector.yaml](connector/connector.yaml) — connector definition
- [code/discord_api.py](code/discord_api.py) — REST helper, ready to use
- [code/discord_poll.py](code/discord_poll.py) — poller, replace the constants
- [code/poll.sh](code/poll.sh) — shell wrapper the hook calls
- [code/hook-definition.example.json](code/hook-definition.example.json) — hook template
- [config.example.json](config.example.json) — the values to decide
- [examples/EXAMPLE.md](examples/EXAMPLE.md) — a worked example with fictional values
- [SECURITY.md](SECURITY.md) — how to handle the token and report issues

## License

MIT. See [LICENSE](LICENSE).
