#!/bin/bash
# Print how the installed Greyline Hub saver is built and signed.
# Usage: ./diagnose.sh [path/to/GreylineHub.saver]
# Paste the whole output if the screen stays blank and no log file appears.

set -u
SAVER="${1:-${HOME}/Library/Screen Savers/GreylineHub.saver}"
BIN="${SAVER}/Contents/MacOS/GreylineHub"
PLIST="${SAVER}/Contents/Info.plist"

section() {
  printf '\n===== %s =====\n' "$1"
}

bundle_version() {
  local plist="$1/Contents/Info.plist"
  local short build
  if [ ! -f "$plist" ]; then
    echo "no Info.plist"
    return
  fi
  short="$(plutil -extract CFBundleShortVersionString raw -o - "$plist" 2>/dev/null || true)"
  build="$(plutil -extract CFBundleVersion raw -o - "$plist" 2>/dev/null || true)"
  [ -n "$short" ] || short="?"
  [ -n "$build" ] || build="?"
  echo "${short} (${build})"
}

report_copy() {
  local path="$1"
  local label="$2"
  echo "-- ${label} --"
  echo "$path"
  if [ -d "$path" ]; then
    echo "present  version $(bundle_version "$path")"
    ls -ld "$path" 2>/dev/null || true
  else
    echo "not installed"
  fi
}

section "installed copies"
report_copy "${HOME}/Library/Screen Savers/GreylineHub.saver" "home (per user)"
report_copy "/Library/Screen Savers/GreylineHub.saver" "system (all users)"
if [ -d "/Library/Screen Savers/GreylineHub.saver" ]; then
  echo "WallpaperAgent loads the system-wide bundle before the one in your home folder."
  echo "Remove it with:"
  echo "  sudo rm -rf /Library/Screen\\ Savers/GreylineHub.saver"
fi

section "path"
printf '%s\n' "$SAVER"
if [ ! -d "$SAVER" ]; then
  echo "saver bundle not found"
  echo "usage: $0 [path/to/GreylineHub.saver]"
  exit 1
fi

section "Info.plist"
if [ -f "$PLIST" ]; then
  # plutil prints the principal class, version, and minimum OS.
  plutil -p "$PLIST" 2>/dev/null || cat "$PLIST"
else
  echo "missing $PLIST"
fi

section "binary"
if [ ! -f "$BIN" ]; then
  echo "missing $BIN"
else
  file "$BIN" 2>/dev/null || true
  echo "-- lipo -archs --"
  lipo -archs "$BIN" 2>&1 || true
  echo "-- uname -m --"
  uname -m
  echo "-- otool -L (linked libraries) --"
  otool -L "$BIN" 2>&1 || true
  echo "-- LC_RPATH --"
  otool -l "$BIN" 2>/dev/null | awk '/LC_RPATH/{p=1} p && /path /{print; p=0}' || true
  echo "-- GreylineHubView symbol --"
  nm -gU "$BIN" 2>/dev/null | grep GreylineHub || echo "no GreylineHub symbol exported"
fi

section "codesign -dv --verbose=4 (bundle)"
codesign -dv --verbose=4 "$SAVER" 2>&1 || true

section "codesign --verify (bundle)"
codesign --verify --verbose=4 "$SAVER" 2>&1 || true

section "codesign --verify (binary)"
if [ -f "$BIN" ]; then
  codesign --verify --verbose=4 "$BIN" 2>&1 || true
fi

section "host"
sw_vers 2>/dev/null || true
echo "If lipo does not list the same architecture as uname -m, the saver cannot load."
echo "If otool shows @rpath/libswift*.dylib and that path is not on the saver, dyld fails before any log line."
echo "A constructor log in /tmp/GreylineHub-saver.log means the binary did load."

section "unified log (last 5 minutes)"
echo "Lines from subsystem com.greylinehub.screensaver, plus any message containing greyline."
if command -v log >/dev/null 2>&1; then
  log show --last 5m --style compact \
    --predicate 'subsystem == "com.greylinehub.screensaver" OR eventMessage CONTAINS[c] "greyline"' \
    2>&1 | tail -n 250
else
  echo "log(1) is not available"
fi

section "log sizes"
log_size() {
  if [ -f "$1" ]; then
    wc -c < "$1" | awk -v path="$1" '{print $1, path}'
  else
    echo "missing $1"
  fi
}
for f in \
  "${HOME}/Library/Logs/GreylineHub.log" \
  "${HOME}/Library/Logs/GreylineHub.log.1" \
  "${HOME}/Library/Logs/GreylineHub.log.2" \
  "${HOME}/Library/Logs/GreylineHub.log.3" \
  "${HOME}/Library/Logs/GreylineHub.stderr.log" \
  "${HOME}/Library/Logs/GreylineHub-saver.log" \
  "${HOME}/Library/Logs/GreylineHub-saver.log.1" \
  "${HOME}/Library/Containers/com.apple.ScreenSaver.Engine.legacyScreenSaver/Data/Library/Logs/GreylineHub-saver.log" \
  "${HOME}/Library/Containers/com.apple.ScreenSaver.Engine.legacyScreenSaver/Data/Library/Logs/GreylineHub-saver.log.1" \
  /tmp/GreylineHub-saver.log \
  /tmp/GreylineHub-saver.log.1
do
  log_size "$f"
done
echo "Server log rotates near 1 MB and keeps 3 backups (logging.max_bytes, logging.backups, logging.file)."
echo "Saver logs rotate near 256 KB and keep one previous file named .1."
echo "LaunchAgent crash output is GreylineHub.stderr.log and is trimmed near 1 MB at startup."

section "saver log files"
for f in \
  "${HOME}/Library/Logs/GreylineHub-saver.log" \
  "${HOME}/Library/Containers/com.apple.ScreenSaver.Engine.legacyScreenSaver/Data/Library/Logs/GreylineHub-saver.log" \
  /tmp/GreylineHub-saver.log
do
  if [ -f "$f" ]; then
    echo "-- $f --"
    tail -n 40 "$f"
  else
    echo "missing $f"
  fi
done
