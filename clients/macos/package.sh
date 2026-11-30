#!/bin/bash
# Build a signed, notarized Greyline Hub installer.
# Command Line Tools are enough (pkgbuild, productbuild, codesign, notarytool).
#
# One-time, with an app-specific password, keychain unlocked:
#   xcrun notarytool store-credentials greyline-notary \
#     --apple-id "you@example.com" \
#     --team-id SY29238BFD
#
# Then, from this directory:
#   ./package.sh
#   ./package.sh --skip-notarize
#
# Identity overrides:
#   DEV_ID_APP, DEV_ID_INSTALLER, NOTARY_PROFILE

set -euo pipefail
cd "$(dirname "$0")"

SKIP_NOTARIZE=0
for arg in "$@"; do
  case "$arg" in
    --skip-notarize) SKIP_NOTARIZE=1 ;;
    -h|--help)
      sed -n '2,20p' "$0"
      exit 0
      ;;
    *)
      echo "Unknown argument: $arg" >&2
      echo "Usage: $0 [--skip-notarize]" >&2
      exit 1
      ;;
  esac
done

DEV_ID_APP="${DEV_ID_APP:-Developer ID Application: James Martin (SY29238BFD)}"
DEV_ID_INSTALLER="${DEV_ID_INSTALLER:-Developer ID Installer: James Martin (SY29238BFD)}"
NOTARY_PROFILE="${NOTARY_PROFILE:-greyline-notary}"

for tool in codesign pkgbuild productbuild security plutil lipo ditto; do
  if ! command -v "$tool" >/dev/null 2>&1; then
    echo "package.sh: $tool is required. Install the Xcode Command Line Tools." >&2
    exit 1
  fi
done

echo "Application identity: $DEV_ID_APP"
echo "Installer identity:   $DEV_ID_INSTALLER"
if ! security find-identity -v | grep -F "$DEV_ID_APP" >/dev/null; then
  echo "package.sh: login keychain has no codesigning identity:" >&2
  echo "  $DEV_ID_APP" >&2
  echo "Unlock the login keychain and confirm the certificate is present." >&2
  exit 1
fi
if ! security find-identity -v | grep -F "$DEV_ID_INSTALLER" >/dev/null; then
  echo "package.sh: login keychain has no installer identity:" >&2
  echo "  $DEV_ID_INSTALLER" >&2
  exit 1
fi

echo "package.sh: building the screen saver"
./build.sh
echo "package.sh: building the GL menu-bar app"
./build-menu.sh

SAVER="build/GreylineHub.saver"
APP="build/Greyline Hub.app"
if [ ! -d "$SAVER" ] || [ ! -d "$APP" ]; then
  echo "package.sh: build did not produce the saver and the app" >&2
  exit 1
fi

VERSION="$(plutil -extract CFBundleShortVersionString raw -o - "$SAVER/Contents/Info.plist")"
BUILD="$(plutil -extract CFBundleVersion raw -o - "$SAVER/Contents/Info.plist")"
echo "package.sh: version ${VERSION} (${BUILD})"

sign_one() {
  echo "codesign $1"
  codesign --force --options runtime --timestamp --sign "$DEV_ID_APP" "$1"
}

# Print matching paths, longest first, so nested code is signed before its parent.
list_deepest() {
  local root="$1"
  shift
  find "$root" "$@" -print | while IFS= read -r f; do
    [ -n "$f" ] || continue
    printf '%08d\t%s\n' "${#f}" "$f"
  done | sort -r | cut -f2-
}

# Sign Mach-O files deepest-first, then nested bundles, then the outer bundle.
sign_bundle() {
  local root="$1"
  local f
  while IFS= read -r f; do
    if file -b "$f" | grep -q 'Mach-O'; then
      sign_one "$f"
    fi
  done < <(list_deepest "$root" -type f)
  while IFS= read -r f; do
    if [ "$f" = "$root" ]; then
      continue
    fi
    sign_one "$f"
  done < <(list_deepest "$root" -type d \( -name '*.framework' -o -name '*.app' -o -name '*.xpc' -o -name '*.bundle' -o -name '*.saver' \))
  sign_one "$root"
  codesign --verify --strict --verbose=2 "$root"
}

echo "package.sh: signing with Developer ID Application"
sign_bundle "$SAVER"
sign_bundle "$APP"
if spctl --assess --type execute -vv "$APP"; then
  echo "package.sh: spctl accepted the app"
else
  echo "package.sh: spctl has not accepted the app yet (normal before notarization)."
fi

REPO="$(cd ../.. && pwd)"
STAGE="dist-pkg/stage"
PAYLOAD="$STAGE/payload"
SCRIPTS="$STAGE/scripts"
RESOURCES="$STAGE/resources"
COMPONENT="$STAGE/GreylineHub-component.pkg"
rm -rf "$STAGE"
mkdir -p "$PAYLOAD" "$SCRIPTS" "$RESOURCES" "dist-pkg"

echo "package.sh: assembling the server payload"
cp -f "$REPO/greyline-hub" "$PAYLOAD/greyline-hub"
chmod 755 "$PAYLOAD/greyline-hub"
ditto "$REPO/greyline_hub" "$PAYLOAD/greyline_hub"
find "$PAYLOAD/greyline_hub" -type d -name '__pycache__' -exec rm -rf {} + 2>/dev/null || true
find "$PAYLOAD/greyline_hub" -type f -name '*.pyc' -delete
cp -f "$REPO/config.example.json" "$PAYLOAD/config.example.json"
ditto "$SAVER" "$PAYLOAD/GreylineHub.saver"
ditto "$APP" "$PAYLOAD/Greyline Hub.app"
cp -f "pkg/install-user.sh" "$PAYLOAD/install-user.sh"
chmod 755 "$PAYLOAD/install-user.sh"
cp -f "pkg/scripts/postinstall" "$SCRIPTS/postinstall"
chmod 755 "$SCRIPTS/postinstall"
cp -f pkg/resources/welcome.html pkg/resources/readme.html "$RESOURCES/"

HOST_ARCH="$(lipo -archs "$SAVER/Contents/MacOS/GreylineHub" | tr ' ' ',')"
cat > "$STAGE/distribution.xml" <<EOF
<?xml version="1.0" encoding="utf-8"?>
<installer-gui-script minSpecVersion="2">
    <title>Greyline Hub ${VERSION}</title>
    <welcome file="welcome.html" mime-type="text/html"/>
    <readme file="readme.html" mime-type="text/html"/>
    <options customize="never" require-scripts="true" hostArchitectures="${HOST_ARCH}"/>
    <domains enable_localSystem="true"/>
    <installation-check script="installCheck();"/>
    <script><![CDATA[
function installCheck() {
    if (system.compareVersions(system.version.ProductVersion, "14.0") < 0) {
        my.result.message = "Greyline Hub requires macOS 14 or later.";
        my.result.type = "Fatal";
        return false;
    }
    return true;
}
]]></script>
    <choices-outline>
        <line choice="hub"/>
    </choices-outline>
    <choice id="hub" title="Greyline Hub" description="Screen saver, GL menu-bar app, and local server.">
        <pkg-ref id="com.greylinehub.pkg"/>
    </choice>
    <pkg-ref id="com.greylinehub.pkg" version="${VERSION}" onConclusion="none">GreylineHub-component.pkg</pkg-ref>
</installer-gui-script>
EOF

echo "package.sh: pkgbuild"
pkgbuild \
  --root "$PAYLOAD" \
  --identifier com.greylinehub.pkg \
  --version "$VERSION" \
  --install-location "/Library/Application Support/GreylineHub" \
  --scripts "$SCRIPTS" \
  --ownership recommended \
  "$COMPONENT"

OUT="dist-pkg/GreylineHub-${VERSION}.pkg"
echo "package.sh: productbuild"
productbuild \
  --distribution "$STAGE/distribution.xml" \
  --package-path "$STAGE" \
  --resources "$RESOURCES" \
  --sign "$DEV_ID_INSTALLER" \
  "$OUT"

echo "package.sh: signed $OUT"
pkgutil --check-signature "$OUT"

if [ "$SKIP_NOTARIZE" -eq 1 ]; then
  echo "package.sh: --skip-notarize set. Not submitted to Apple."
  echo "package.sh: wrote $OUT"
  exit 0
fi

echo "package.sh: notarizing with keychain profile ${NOTARY_PROFILE}"
xcrun notarytool submit "$OUT" --keychain-profile "$NOTARY_PROFILE" --wait
xcrun stapler staple "$OUT"
spctl -a -vv -t install "$OUT"
echo "package.sh: notarized and stapled $OUT"
