#!/bin/bash
# Install Greyline Hub for the logged-in user. The pkg postinstall runs this
# as that user. It can also be run by hand after a login:
#   /Library/Application\ Support/GreylineHub/install-user.sh

set -u

if [ "$#" -eq 0 ]; then
  SUPPORT="/Library/Application Support/GreylineHub"
  USER_HOME="${HOME}"
elif [ "$#" -eq 2 ]; then
  SUPPORT="$1"
  USER_HOME="$2"
else
  echo "usage: $0 [support-dir home-dir]" >&2
  exit 1
fi
LABEL="com.greylinehub.server"
DEST="${USER_HOME}/Library/Application Support/GreylineHub"
SAVER_DST="${USER_HOME}/Library/Screen Savers/GreylineHub.saver"
APP_DST="${USER_HOME}/Applications/Greyline Hub.app"
AGENTS="${USER_HOME}/Library/LaunchAgents"
LOG_DIR="${USER_HOME}/Library/Logs"
PLIST="${AGENTS}/${LABEL}.plist"
STDERR_LOG="${LOG_DIR}/GreylineHub.stderr.log"

if [ ! -d "$SUPPORT/greyline_hub" ] || [ ! -f "$SUPPORT/greyline-hub" ]; then
  echo "Greyline Hub payload is incomplete at: $SUPPORT" >&2
  exit 1
fi

mkdir -p \
  "${USER_HOME}/Library/Screen Savers" \
  "${USER_HOME}/Applications" \
  "$AGENTS" \
  "$LOG_DIR" \
  "$DEST"

copy_tree() {
  rm -rf "$2"
  ditto "$1" "$2"
}

copy_tree "$SUPPORT/greyline_hub" "$DEST/greyline_hub"
cp -f "$SUPPORT/greyline-hub" "$DEST/greyline-hub"
chmod 755 "$DEST/greyline-hub"
cp -f "$SUPPORT/config.example.json" "$DEST/config.example.json"
if [ ! -f "$DEST/config.json" ]; then
  cp -f "$SUPPORT/config.example.json" "$DEST/config.json"
  echo "Created $DEST/config.json from the example."
fi

copy_tree "$SUPPORT/GreylineHub.saver" "$SAVER_DST"
xattr -dr com.apple.quarantine "$SAVER_DST" 2>/dev/null || true
copy_tree "$SUPPORT/Greyline Hub.app" "$APP_DST"
xattr -dr com.apple.quarantine "$APP_DST" 2>/dev/null || true

if [ -x /opt/homebrew/bin/python3 ]; then
  PYTHON="/opt/homebrew/bin/python3"
elif [ -x /usr/local/bin/python3 ]; then
  PYTHON="/usr/local/bin/python3"
elif [ -x /usr/bin/python3 ]; then
  PYTHON="/usr/bin/python3"
else
  PYTHON=""
fi

if [ -z "$PYTHON" ]; then
  echo "warning: python3 was not found." >&2
  echo "Install Homebrew python3, or use the system python.org installer," >&2
  echo "then run this script again, as your user:" >&2
  echo "  $SUPPORT/install-user.sh" >&2
  echo "The screen saver and the GL menu-bar app are installed. The server is not." >&2
  exit 0
fi

if ! "$PYTHON" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 9) else 1)'; then
  echo "warning: $PYTHON is older than Python 3.9. Greyline Hub needs 3.9 or newer." >&2
  "$PYTHON" --version >&2 || true
  exit 0
fi

cat > "$PLIST" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>${LABEL}</string>
  <key>ProgramArguments</key>
  <array>
    <string>${PYTHON}</string>
    <string>${DEST}/greyline-hub</string>
  </array>
  <key>WorkingDirectory</key>
  <string>${DEST}</string>
  <key>RunAtLoad</key>
  <true/>
  <key>KeepAlive</key>
  <true/>
  <key>StandardOutPath</key>
  <string>${STDERR_LOG}</string>
  <key>StandardErrorPath</key>
  <string>${STDERR_LOG}</string>
</dict>
</plist>
EOF
chmod 644 "$PLIST"

UID_NUM="$(id -u)"
DOMAIN="gui/${UID_NUM}"
TARGET="${DOMAIN}/${LABEL}"
if launchctl print "$DOMAIN" >/dev/null 2>&1; then
  launchctl bootout "$TARGET" >/dev/null 2>&1 || true
  sleep 0.5
  launchctl bootstrap "$DOMAIN" "$PLIST"
  launchctl enable "$TARGET" >/dev/null 2>&1 || true
  launchctl kickstart -k "$TARGET" >/dev/null 2>&1 || true
  echo "LaunchAgent ${LABEL} is loaded. Log: ${LOG_DIR}/GreylineHub.log"
else
  echo "No graphical login session yet. ${PLIST} will load at the next login."
fi

killall legacyScreenSaver 2>/dev/null || true
echo "Screen saver: ${SAVER_DST}"
echo "Menu-bar app: ${APP_DST} (look for GL)"
echo "Server files: ${DEST}"
