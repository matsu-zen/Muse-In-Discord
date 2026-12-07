# Worked example (all values are fictional)

A filled-in example so you can see the shape of a finished configuration.
Every ID below is made up. Never copy them; use your own.

## Values

- Bot display name: Aria (example)
- Bot user ID: `123456789012345678`
- Servers watched: `234567890123456789` (a private home server),
  `345678901234567890` (a small community server)
- Trigger channel: `456789012345678901` (#aria)
- Excluded channel: `567890123456789012` (#briefings, where scheduled
  summaries are posted by another tool)
- Trigger word: `Aria`
- Poll interval: 30 seconds
- Persona file: `~/workspace/persona.md` in the owner's Muse setup
- Hook delivery: a side chat created for this bot

## Field notes from the original deployment

These are the pitfalls the original (private) deployment actually hit,
generalized so you can skip them:

- Token registration failed with 401 twice: once because the stored value
  was the bare token without the `Bot ` prefix, and once because a client
  secret was entered instead of the bot token. Registering the whole
  `Bot <token>` value fixed it
- Message bodies read as empty until MESSAGE CONTENT INTENT was enabled in
  the Developer Portal
- The bot's DM list could not be fetched at all, which is why the
  dm-channels.json registry exists
- At first, bot messages were excluded from triggers entirely. Later the
  owner allowed manual, bounded replies to other bots for productive
  exchanges, while the automatic trigger still excludes bots to prevent
  loops

## What "done" looked like

- Mentions, replies, the trigger channel, and DMs all answered in character
  within about a minute
- Scheduled briefing posts in the excluded channel never woke the bot
- Restarts never re-answered old messages
