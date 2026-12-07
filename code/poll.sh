#!/usr/bin/env bash
set -euo pipefail
source "$HATCH_HOOK_RUNTIME"

export DRY=0
if [ "${HATCH_HOOK_DRY_RUN:-0}" = "1" ]; then
  export DRY=1
fi

OUT="$(python3 "$HOME/hooks/scripts/discord_poll.py" 2>/tmp/discord_poll.err)" || {
  log "poll_failed" "{\"error\": \"$(tail -c 300 /tmp/discord_poll.err | tr '\n' ' ')\"}"
  silent "poll failed; staying silent this round"
  exit 0
}

if [ -n "$OUT" ]; then
  COUNT="$(printf '%s' "$OUT" | python3 -c 'import json,sys; print(len(json.load(sys.stdin)["triggers"]))')"
  log "triggers_found" "{\"count\": $COUNT}"
  wake "DiscordでBotへの呼びかけが ${COUNT} 件あります" "$OUT"
else
  silent "no new triggers"
fi
