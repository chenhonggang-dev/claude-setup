#!/bin/bash
# macOS banner + alert sound for Claude Code (Stop / Notification hooks).
# Sole notification path: the desktop app's notifications are turned off, so
# this hook posts every banner itself and always plays the same alert sound.
APP="$HOME/Library/Application Support/ClaudeNotify/ClaudeNotify.app/Contents/MacOS/ClaudeNotify"
event="${1:-}"
payload="$(cat 2>/dev/null)"

msg="$(printf '%s' "$payload" | /usr/bin/jq -r '.message // empty' 2>/dev/null)"
cwd="$(printf '%s' "$payload" | /usr/bin/jq -r '.cwd // empty' 2>/dev/null)"
proj="$(basename "${cwd:-$PWD}" 2>/dev/null)"

alert="$(/usr/bin/defaults read -g com.apple.sound.beep.sound 2>/dev/null)"
[ -f "$alert" ] || alert="/System/Library/Sounds/Glass.aiff"

case "$event" in
  Stop)
    subtitle="任务完成 · ${proj:-session}"
    body="会话已结束，等待你的下一步"
    ;;
  Notification)
    subtitle="待审批 · ${proj:-session}"
    body="${msg:-需要你的审批或输入}"
    ;;
  *)
    exit 0
    ;;
esac

"$APP" "Claude Code" "$subtitle" "$body" >/dev/null 2>&1
/usr/bin/afplay "$alert" >/dev/null 2>&1
exit 0
