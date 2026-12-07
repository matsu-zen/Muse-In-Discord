# Discord Bot Resident for Muse

## Read the kit first

- Read `README.md` at the root of the repository that holds this skill before you run any command.

- Follow the README steps in order and treat its troubleshooting table as the first place to look when a step fails.

- Ask the user only for the secure token entry and the server invite approval, and never ask them to paste a token in chat.

## Register the credential

- Create the API access registration with provider `discord-bot`, scheme `api_key`, placement `custom_header:Authorization` and host `discord.com`.

- Tell the user to enter the whole header value, `Bot ` followed by the bot token, in half width characters.

- Prove the connection with a harmless read, `discord_api.py me`, before you change anything else.

## Install the pieces

- Place `connector.yaml` and the filled connector template under `~/workspace/custom-connectors/custom.discord-bot/`.

- Place `discord_api.py` under that connector's `bin/` folder and compile it with `python3 -m py_compile` before you call it.

- Place `discord_poll.py` and `poll.sh` under `~/hooks/scripts/`, replace the five constants at the top of the poll script with the user's own IDs and trigger word, then run the poll script once with `--init`.

- Register the hook from `hook-definition.example.json` with a 30 second interval and a 120 second timeout, dry run it once, and enable it only after the dry run stays silent with no triggers.

## Reply as the persona

- Read the persona file named in the hook prompt before every reply so the voice stays stable over long runs.

- Read the last 10 messages of the target channel when context is needed before you reply.

- Send the typing indicator first, wait 3 to 5 seconds, then post with the `reply` command of `discord_api.py`.

- Skip a message when a reply would be out of place, such as a note addressed to someone else that only contains the trigger word, and report that you skipped it.

- Escalate money, publication and promises to other people to the user instead of deciding them in Discord.

## Verify and report

- Work through the checklist in step 8 of the README and report each item as passed or failed.

- Read the channel again before you retry a failed post, because the first post may have completed.

- Report the standing limits with the result, including the offline presence and the delay of up to about 30 seconds.

## Available connectors

- [Discord Bot](~/workspace/custom-connectors/custom.discord-bot/CONNECTOR.md) for reading and posting as the bot through the Discord REST API.

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Use a Gateway based bot only when the user needs the bot to show as online or needs reaction and presence events, and explain that it needs a continuously running process instead of polling.
