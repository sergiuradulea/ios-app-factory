#!/bin/bash
# Each worktree gets its own simulator, with no window. FOLDER is a product or a worktree.
#   sim.sh build FOLDER        build the native app, or reuse it if nothing native changed
#   sim.sh start FOLDER PORT   its own simulator with the app running from this folder's code
#   sim.sh open  FOLDER LINK   go to a screen or state, like myapp://items?state=empty
#   sim.sh shot  FOLDER FILE   save a screenshot
#   sim.sh stop  FOLDER        stop the app's server and delete the simulator
# DEVICE picks the phone (default "iPhone 18 Pro"). API_PORT says where the app's server runs.
set -euo pipefail
export LANG=en_US.UTF-8
cmd=$1 root=$(cd "$2" && pwd -P)
app="$root/app"
cache="$HOME/Library/Caches/ios-app-factory"
name="factory-$(basename "$root")-$(printf %s "$root" | shasum | cut -c1-8)"
run="$cache/run/$name"
mkdir -p "$cache/builds" "$cache/run"

build() {
  cd "$app"
  local hash out
  hash=$(npx --no-install fingerprint fingerprint:generate --platform ios 2>/dev/null | python3 -I -c 'import json,sys; print(json.load(sys.stdin)["hash"])')
  out="$cache/builds/$hash"
  if [ ! -d "$out" ]; then
    # One native build at a time: each one uses the whole Mac.
    lockf -k "$cache/build.lock" "$0" _build "$root" "$out" >&2
  fi
  echo "$out"/*.app
}

case $cmd in
  build) build ;;
  _build)
    out=$3
    [ -d "$out" ] && exit 0
    cd "$app"
    work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
    npx --no-install expo prebuild --platform ios --clean --no-install >"$work/log" 2>&1 &&
      (cd ios && pod install) >>"$work/log" 2>&1 &&
      xcodebuild -workspace ios/*.xcworkspace -scheme "$(basename ios/*.xcworkspace .xcworkspace)" \
        -configuration Debug -sdk iphonesimulator -destination 'generic/platform=iOS Simulator' \
        -derivedDataPath "$work/dd" ARCHS=arm64 CODE_SIGNING_ALLOWED=NO -quiet build >>"$work/log" 2>&1 ||
      { echo "the native build failed:"; grep -E "error|Error|ERR" "$work/log" | tail -20; tail -15 "$work/log"; exit 1; }
    mkdir -p "$work/out"
    cp -R "$work"/dd/Build/Products/Debug-iphonesimulator/*.app "$work/out/"
    mv "$work/out" "$out" ;;
  start)
    port=$3
    "$0" stop "$root"
    built=$(build)
    bundle=$(/usr/libexec/PlistBuddy -c 'Print CFBundleIdentifier' "$built/Info.plist")
    mkdir -p "$run"
    id=$(xcrun simctl create "$name" "${DEVICE:-iPhone 18 Pro}")
    echo "$id" >"$run/id"
    xcrun simctl boot "$id"
    xcrun simctl bootstatus "$id" >/dev/null
    xcrun simctl install "$id" "$built"
    xcrun simctl spawn "$id" defaults write "$bundle" EXDevMenuIsOnboardingFinished -bool YES
    for key in EXDevMenuShowsAtLaunch EXDevMenuShowFloatingActionButton; do
      xcrun simctl spawn "$id" defaults write "$bundle" $key -bool NO
    done
    # Otherwise iOS asks before opening every link.
    for scheme in $(/usr/libexec/PlistBuddy -c 'Print CFBundleURLTypes' "$built/Info.plist" | grep -oE '^ {12}[A-Za-z][A-Za-z0-9.+-]*$'); do
      xcrun simctl spawn "$id" defaults write com.apple.launchservices.schemeapproval \
        "com.apple.CoreSimulator.CoreSimulatorBridge-->$scheme" -string "$bundle"
    done
    cd "$app"
    EXPO_PUBLIC_API_URL="http://localhost:${API_PORT:-8000}" CI=1 nohup node_modules/.bin/expo start \
      --dev-client --port "$port" >"$run/metro.log" 2>&1 </dev/null &
    echo $! >"$run/pid"
    for _ in $(seq 60); do curl -sf "localhost:$port/status" >/dev/null && break; sleep 1; done
    curl -sf "localhost:$port/status" >/dev/null || { echo "the app's server didn't start:"; tail -20 "$run/metro.log"; exit 1; }
    xcrun simctl launch "$id" "$bundle" --initialUrl "http://localhost:$port" >/dev/null
    for _ in $(seq 120); do grep -q "Bundled" "$run/metro.log" && break; sleep 1; done
    sleep 2
    grep -iE "error|unable to resolve" "$run/metro.log" || true
    echo "simulator $id, app $bundle, log $run/metro.log" ;;
  open) xcrun simctl openurl "$(cat "$run/id")" "$3"; sleep 2 ;;
  shot) xcrun simctl io "$(cat "$run/id")" screenshot "$3" >/dev/null 2>&1; echo "$3" ;;
  stop)
    [ -d "$run" ] || exit 0
    if [ -f "$run/pid" ]; then kill "$(cat "$run/pid")" 2>/dev/null || true; fi
    if [ -f "$run/id" ]; then xcrun simctl shutdown "$(cat "$run/id")" 2>/dev/null || true; xcrun simctl delete "$(cat "$run/id")" || true; fi
    rm -rf "$run" ;;
  *) sed -n '2,9p' "$0"; exit 2 ;;
esac
