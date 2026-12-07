# Discord Bot

- `custom.discord-bot` connects Muse to a Discord bot (user id `REPLACE_ME_BOT_USER_ID`, username `REPLACE_ME_BOT_NAME`) through the Discord REST API v10. It authenticates with the registered `api_key` credential and calls only `discord.com`.

- The credential stored in the connection is the complete Authorization header value, `Bot ` followed by the bot token. Helpers place it verbatim into the `Authorization` header. A raw token without the `Bot ` prefix is rejected by Discord with 401.

- Helpers live in `~/workspace/custom-connectors/custom.discord-bot/bin/`. `discord_api.py` reads the bot identity and guilds, lists channels, reads messages, posts messages and replies, and sends the typing indicator.

## Connect

- The connection was registered with `credentials.request_api_access` and these details. Reuse them to reconnect:

```json
{
  "provider": "discord-bot",
  "auth_scheme": "api_key",
  "placement": "custom_header:Authorization",
  "api_hosts": ["discord.com"]
}
```

- Before the first change in a conversation, prove access with a harmless read:

```text
python3 ~/workspace/custom-connectors/custom.discord-bot/bin/discord_api.py me
```

## Credentials

- The registered connection holds the credential. Helpers import `/opt/muse/skills/custom-connector-setup/bin/dynamic_credentials.py`, which returns an `hsurr:` surrogate and places it where the provider reads the key. Muse swaps in the real credential only on an approved request to a registered host.

- The swap replaces the surrogate only when it is the whole header value. Embedding the surrogate inside a larger string such as `Bot <surrogate>` is not swapped and goes out unauthenticated.

- Never put a key, token, password or cookie in this doc, a helper, a command argument, an environment variable or a log. Never ask the user to paste one in chat.

- Keep redirects disabled on authenticated requests.

- On a 401 or 403, check the request first. Confirm that the helper attached the credential, that the host is registered and that the placement and scopes match.

- Only when a request that carried the credential is still rejected, call `credentials.request_api_access` with the details above and `"reconnect": true`. When reconnecting, the user enters `Bot ` plus the current token, with half-width characters, after resetting the token in the Developer Portal.

## Read the bot identity and guilds

```text
python3 ~/workspace/custom-connectors/custom.discord-bot/bin/discord_api.py me
python3 ~/workspace/custom-connectors/custom.discord-bot/bin/discord_api.py guilds
```

- The output is `{"status": 200, "data": ...}`.

## List channels and read messages

```text
python3 ~/workspace/custom-connectors/custom.discord-bot/bin/discord_api.py channels <guild_id>
python3 ~/workspace/custom-connectors/custom.discord-bot/bin/discord_api.py messages <channel_id> <limit>
```

- List the bot's own DM channels with `dms`. The bot cannot see a personal user account's DMs. Note: for bot users `GET /users/@me/channels` returns an empty list, so DM channels are tracked in a registry file at `~/hooks/state/discord-bot/dm-channels.json`; the `dm` command appends each channel it opens, and the resident poll reads the registry.

```text
python3 ~/workspace/custom-connectors/custom.discord-bot/bin/discord_api.py dms
python3 ~/workspace/custom-connectors/custom.discord-bot/bin/discord_api.py dm <recipient_user_id> "<text>"
```

## Post a message or a reply

```text
python3 ~/workspace/custom-connectors/custom.discord-bot/bin/discord_api.py post <channel_id> "<text>"
python3 ~/workspace/custom-connectors/custom.discord-bot/bin/discord_api.py reply <channel_id> <message_id> "<text>"
python3 ~/workspace/custom-connectors/custom.discord-bot/bin/discord_api.py typing <channel_id>
```

- Send the typing indicator first, wait a few seconds, then post.

## Resident replies

- A hook named `discord-bot` polls every 30 seconds with `~/hooks/scripts/discord_poll.py`. It wakes a worker only for triggers: a mention of the bot, a reply to the bot, any human message in the trigger channel, or the trigger word outside the excluded channel. Bot and webhook messages never trigger, which prevents reply loops.

- Poller state lives in `~/hooks/state/discord-bot/state.json`.

## Recover from errors

- A 401 with a freshly reset token means the stored value is stale or malformed. Reconnect with the full `Bot ` plus token value as described under Credentials.

- After a failed or timed-out post, read the channel's recent messages before trying again, because the first post may have completed.

## Limits

- The bot has no Gateway connection, so it never shows as online and receives no real-time events. All reading is REST polling.

- The bot can only see guilds it has been invited to, and only channels its role may view.

## Related skills

- Use `muse.skill_search` to find other skills and `muse.connector_search` to find other connectors.
