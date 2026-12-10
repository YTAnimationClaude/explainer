#!/bin/bash
# Save the ElevenLabs API key into .env at the repo root (not committed).
# The key is typed or pasted hidden, so it never shows on screen or in a chat.
# Usage: bash tools/save_key.sh
set -e
cd "$(dirname "$0")/.."
git check-ignore -q .env || { echo ".env is not ignored by git; refusing to write a key into it."; exit 1; }
printf 'Paste your ElevenLabs API key, then press Enter (it stays hidden): '
IFS= read -rs key
echo
key="$(printf '%s' "$key" | tr -d '[:space:]')"
[ -n "$key" ] || { echo "Nothing entered; no change made."; exit 1; }
umask 077
printf 'ELEVENLABS_API_KEY=%s\n' "$key" > .env
chmod 600 .env
echo "Saved (${#key} characters). You can go back to the chat and say it is done."
