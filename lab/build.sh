#!/bin/bash
set -euo pipefail
: "${RIFT_LAB_IDENTITY:?Set RIFT_LAB_IDENTITY to your Apple Development identity}"
target=${CARGO_TARGET_DIR:-"$PWD/target"}
unset RIFT_LAB_PROBE
cargo +stable build --release --locked --bin rift
mkdir -p "$HOME/Applications"
app="$HOME/Applications/Rift Lab.app"
stage=$(mktemp -d "$HOME/Applications/.rift-build.XXXXXX")
trap 'rm -rf "$stage"' EXIT
bundle="$stage/Rift Lab.app"
mkdir -p "$bundle/Contents/MacOS"
cp "$target/release/rift" "$bundle/Contents/MacOS/RiftLab"
cat > "$bundle/Contents/Info.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<plist version="1.0"><dict>
<key>CFBundleExecutable</key><string>RiftLab</string>
<key>CFBundleIdentifier</key><string>io.github.danfbfern.riftlab</string>
<key>CFBundleName</key><string>Rift Lab</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleVersion</key><string>$(date +%Y%m%d%H%M%S)</string>
<key>LSUIElement</key><true/>
</dict></plist>
PLIST
codesign --force --timestamp=none --sign "$RIFT_LAB_IDENTITY" "$bundle"
codesign --verify --strict "$bundle"
if [[ -e "$app" || -L "$app" ]]; then
    [[ ! -L "$app" && "$(plutil -extract CFBundleIdentifier raw "$app/Contents/Info.plist")" == io.github.danfbfern.riftlab ]]
    mv "$app" "$stage/previous.app"
fi
if ! mv "$bundle" "$app"; then
    if [[ -d "$stage/previous.app" ]]; then mv "$stage/previous.app" "$app"; fi
    exit 1
fi
echo "Installed $app"
