#!/bin/bash
# Build the actual Rift executable with a compile-time, probe-only entry point.
set -euo pipefail
cd "$(dirname "$0")/.."
rev=${1:---check}
[[ "$rev" == --check || "$rev" =~ ^[1-9][0-9]*$ ]] || exit 2
target=${CARGO_TARGET_DIR:-"$PWD/target"}
[[ "$target" == /* ]] || { echo "Use an absolute CARGO_TARGET_DIR"; exit 2; }
export CARGO_TARGET_DIR="$target"
app="$target/lab/Rift Lab.app"
if [[ "$rev" == --check ]]; then
    # Check the granted build before touching its signature.
    rev=$(plutil -extract CFBundleVersion raw "$app/Contents/Info.plist")
else
    # Avoid silently replacing a certificate-signed app with an ad hoc build.
    if [[ -z "${RIFT_LAB_IDENTITY:-}" && -d "$app" ]]; then
        signature=$(codesign -dv "$app" 2>&1)
        if [[ "$signature" != *"Signature=adhoc"* ]]; then
            echo "Set RIFT_LAB_IDENTITY to the same signing identity before rebuilding." >&2
            exit 1
        fi
    fi
    export RIFT_LAB_PROBE="$rev"
    cargo +stable build --locked --bin rift
    mkdir -p "$app/Contents/MacOS"
    cp "$target/debug/rift" "$app/Contents/MacOS/RiftLab"
    cat > "$app/Contents/Info.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<plist version="1.0"><dict>
<key>CFBundleExecutable</key><string>RiftLab</string>
<key>CFBundleIdentifier</key><string>io.github.danfbfern.riftlab</string>
<key>CFBundleName</key><string>Rift Lab</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleVersion</key><string>$rev</string>
<key>LSUIElement</key><true/>
</dict></plist>
PLIST
    plutil -lint "$app/Contents/Info.plist"
    codesign --force --timestamp=none --sign "${RIFT_LAB_IDENTITY:--}" "$app"
fi
codesign --verify --strict "$app"
codesign -d -r- --verbose=3 "$app" 2>&1 | grep -E '^(Identifier|CDHash|# designated|Signature|Authority)'
report=$(mktemp /tmp/rift-lab.XXXXXXXX)
trap 'rm -f "$report"' EXIT
open -n -W --stdout "$report" "$app" --args --lab-probe
grep -E "^probe=$rev accessibility=(true|false)$" "$report"
