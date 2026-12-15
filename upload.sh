#!/bin/bash
# Put a product on TestFlight: upload.sh PRODUCT_FOLDER [SERVER_ADDRESS]
# Only after the owner said yes to this upload. Goes to internal testers only (export.plist).
# The app's record must exist in App Store Connect, and Xcode must be signed in.
set -euo pipefail
: "${APPLE_TEAM_ID:?set APPLE_TEAM_ID to your Apple team ID, e.g. in ~/.zshrc}"
export LANG=en_US.UTF-8
here=$(cd "$(dirname "$0")" && pwd)
export EXPO_PUBLIC_API_URL=${2:-}
[ -z "$(git -C "$1" status --porcelain)" ] || { echo "there is uncommitted work in $1"; exit 1; }
work=$(mktemp -d); trap 'rm -rf "$work"; git -C "$1" worktree prune' EXIT
git -C "$1" worktree add -q --detach "$work/copy" main
cd "$work/copy/app"
npm ci --silent --no-audit --no-fund
if [ -z "$EXPO_PUBLIC_API_URL" ] && [ -d ../server ]; then echo "this product has a server: give its address"; exit 1; fi
npx --no-install expo prebuild --platform ios --clean --no-install
(cd ios && pod install)
scheme=$(basename ios/*.xcworkspace .xcworkspace)
/usr/libexec/PlistBuddy -c "Set CFBundleVersion $(date +%Y%m%d%H%M)" "ios/$scheme/Info.plist"
xcodebuild -workspace ios/*.xcworkspace -scheme "$scheme" -configuration Release -destination 'generic/platform=iOS' \
  -archivePath "$work/app.xcarchive" -allowProvisioningUpdates DEVELOPMENT_TEAM="$APPLE_TEAM_ID" -quiet archive
cp "$here/export.plist" "$work/export.plist"
/usr/libexec/PlistBuddy -c "Add :teamID string $APPLE_TEAM_ID" "$work/export.plist"
xcodebuild -exportArchive -archivePath "$work/app.xcarchive" -exportOptionsPlist "$work/export.plist" \
  -exportPath "$work/export" -allowProvisioningUpdates
