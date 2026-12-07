# Give this text to your Muse

```
Read README.md at the root of this repository from start to finish, then
follow steps 1 to 8 in order and set me up as a resident Discord bot.

Rules while you work:
- Only ask me for two things:
  (1) entering the bot token in the secure entry form
      (the whole value is "Bot " followed by the token), and
  (2) opening the invite URL and approving the bot for my server.
- Never ask me to paste the token into chat.
- Get the IDs you need (server, channels, bot) by asking me following the
  table in config.example.json, or from the read-only results of
  discord_api.py.
- At the end of each step, verify with the matching items of the
  step 8 checklist before moving on.
- If you hit a 401, a 403, or empty message text, stop and fix it using the
  troubleshooting table in the README before going further.
- When you are done, report the checklist results briefly, plus the standing
  limits (the bot shows offline, replies can take up to about 30 seconds).
```

## Notes for the human

- Turning on Developer Mode in Discord first makes handing over IDs faster
- Create one dedicated channel for talking to the bot. Every message in the
  trigger channel wakes Muse, so keep it separate from busy chat channels
- Use the excluded channel for automated briefings and other bots' scheduled
  posts, so they never wake your Muse by accident
