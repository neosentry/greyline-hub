#!/bin/bash
# Remove Greyline Hub from this Mac: the per-user saver, the GL menu-bar app,
# the LaunchAgent, the system payload, and any stale system-wide saver.
# Leaves logs and ~/Library/Application Support/GreylineHub/config.json unless
# you pass --all.

set -u

ALL=0
if [ "${1:-}" = "--all" ]; then
  ALL=1
fi

USER_HOME="${HOME}"
LABEL="com.greylinehub.server"
UID_NUM="$(id -u)"
TARGET="gui/${UID_NUM}/${LABEL}"
PLIST="${USER_HOME}/Library/LaunchAgents/${LABEL}.plist"

echo "Stopping ${LABEL}"
launchctl bootout "$TARGET" >/dev/null 2>&1 || true
rm -f "$PLIST"

echo "Removing the per-user screen saver and GL app"
rm -rf "${USER_HOME}/Library/Screen Savers/GreylineHub.saver"
rm -rf "${USER_HOME}/Applications/Greyline Hub.app"
killall legacyScreenSaver 2>/dev/null || true

echo "Removing the system payload and any stale system-wide saver (sudo)"
sudo rm -rf "/Library/Screen Savers/GreylineHub.saver"
sudo rm -rf "/Library/Application Support/GreylineHub"

if [ "$ALL" -eq 1 ]; then
  echo "Removing the per-user server copy, including config.json"
  rm -rf "${USER_HOME}/Library/Application Support/GreylineHub"
else
  echo "Left ${USER_HOME}/Library/Application Support/GreylineHub (config and logs stay)."
  echo "Pass --all to remove that folder too."
fi

echo "Logs, if you still want them, are in ${USER_HOME}/Library/Logs/GreylineHub.log"
echo "Done."
