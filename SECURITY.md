# Security

## The bot token is the whole credential

- Anyone with the token can act as your bot. Treat it like a password
- Register it only through Muse's secure entry form. Never put it in chat,
  a file, a script, an environment variable, a screenshot, or a commit
- This repository contains no real token and no real IDs. If you fork it for
  your own deployment, keep it that way: replace your IDs with placeholders
  before publishing anything

## If a token leaks

1. Reset the token in the Discord Developer Portal immediately
2. Re-register the Muse connection with the new `Bot <token>` value
3. Check the bot's recent messages in your servers for anything you did not
   ask for

## Design choices that reduce risk

- The invite URL in the README requests the minimum four permissions
- Authenticated requests disable redirects, so the credential cannot be
  carried to another host by a redirect
- Helpers receive a surrogate credential that is only swapped for the real
  value on requests to discord.com

## Reporting

If you find a way this kit could leak a credential or make a bot act
without its owner asking, please open an issue with the details, without
including any real token or ID.
