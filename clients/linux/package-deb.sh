#!/bin/bash
# Build greyline-hub_<version>_all.deb with dpkg-deb. No debhelper.
# Usage: ./package-deb.sh
# Output: clients/linux/deb-out/greyline-hub_<version>_all.deb

set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../.." && pwd)"
PACK="$HERE/packaging"
OUT="$HERE/deb-out"
VERSION="$(python3 -c 'import sys; sys.path.insert(0, sys.argv[1]); from greyline_hub import __version__; print(__version__)' "$REPO")"
PKG="greyline-hub_${VERSION}_all"
STAGE="$OUT/stage-${VERSION}"

rm -rf "$STAGE"
mkdir -p \
  "$STAGE/DEBIAN" \
  "$STAGE/usr/bin" \
  "$STAGE/usr/lib/greyline-hub" \
  "$STAGE/usr/lib/systemd/user" \
  "$STAGE/usr/share/applications" \
  "$STAGE/etc/xdg/autostart" \
  "$STAGE/usr/share/icons/hicolor/scalable/apps" \
  "$STAGE/usr/share/doc/greyline-hub"

install -m 0755 "$PACK/usr-bin-greyline-hub" "$STAGE/usr/bin/greyline-hub"
install -m 0755 "$PACK/greyline-hub-xscreensaver" "$STAGE/usr/bin/greyline-hub-xscreensaver"
cp -a "$REPO/greyline_hub" "$STAGE/usr/lib/greyline-hub/greyline_hub"
find "$STAGE/usr/lib/greyline-hub" -type d -name '__pycache__' -exec rm -rf {} + 2>/dev/null || true
find "$STAGE/usr/lib/greyline-hub" -type f -name '*.pyc' -delete
install -m 0644 "$REPO/config.example.json" "$STAGE/usr/lib/greyline-hub/config.example.json"
install -m 0644 "$PACK/greyline-hub.service" "$STAGE/usr/lib/systemd/user/greyline-hub.service"
install -m 0644 "$PACK/greyline-hub-idle.service" "$STAGE/usr/lib/systemd/user/greyline-hub-idle.service"
install -m 0644 "$PACK/greyline-hub.desktop" "$STAGE/usr/share/applications/greyline-hub.desktop"
install -m 0644 "$PACK/greyline-hub-autostart.desktop" "$STAGE/etc/xdg/autostart/greyline-hub.desktop"
install -m 0644 "$PACK/greyline-hub.svg" "$STAGE/usr/share/icons/hicolor/scalable/apps/greyline-hub.svg"
install -m 0644 "$PACK/copyright" "$STAGE/usr/share/doc/greyline-hub/copyright"
if [ -f "$REPO/README.md" ]; then
  install -m 0644 "$REPO/README.md" "$STAGE/usr/share/doc/greyline-hub/README.md"
fi
cat > "$STAGE/usr/share/doc/greyline-hub/changelog.Debian" <<EOF
greyline-hub (${VERSION}) unstable; urgency=medium

  * Package Greyline Hub for Ubuntu and Debian user sessions.

 -- Greyline Hub <greyline@localhost>  $(date -R)
EOF
gzip -n -9 -f "$STAGE/usr/share/doc/greyline-hub/changelog.Debian"

install -m 0755 "$PACK/postinst" "$STAGE/DEBIAN/postinst"
install -m 0755 "$PACK/prerm" "$STAGE/DEBIAN/prerm"
install -m 0755 "$PACK/postrm" "$STAGE/DEBIAN/postrm"

# md5sums cover the data archive, not DEBIAN/.
(
  cd "$STAGE"
  find usr etc -type f -print0 | sort -z | xargs -0 md5sum
) > "$STAGE/DEBIAN/md5sums"
chmod 0644 "$STAGE/DEBIAN/md5sums"

INSTALLED_SIZE="$(du -sk "$STAGE" | awk '{print $1}')"
cat > "$STAGE/DEBIAN/control" <<EOF
Package: greyline-hub
Version: ${VERSION}
Section: hamradio
Priority: optional
Architecture: all
Maintainer: Greyline Hub <greyline@localhost>
Installed-Size: ${INSTALLED_SIZE}
Depends: python3 (>= 3.10)
Recommends: python3-gi, gir1.2-gtk-4.0, gir1.2-webkit-6.0, libglib2.0-bin
Suggests: xprintidle, gir1.2-ayatanaappindicator3-0.1, xscreensaver, xdg-utils
Homepage: https://github.com/neosentry/greyline-hub
Description: personal amateur-radio dashboard and idle screen
 Greyline Hub collects space weather and DX spots once, then shows them
 on a fullscreen idle window. The server is a systemd user unit. Settings
 for each account are created in ~/.config/greyline-hub the first time
 that account starts the server.
EOF

DEB="$OUT/${PKG}.deb"
mkdir -p "$OUT"
if dpkg-deb --help 2>/dev/null | grep -q root-owner-group; then
  dpkg-deb --root-owner-group --build "$STAGE" "$DEB"
else
  dpkg-deb --build "$STAGE" "$DEB"
fi
rm -rf "$STAGE"
echo "Built $DEB"
