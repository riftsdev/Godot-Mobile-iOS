#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
src="$(cd "$1" && pwd)"
patch="$root/ios/evolution.patch"
if git -C "$src" apply --check "$patch"; then
  git -C "$src" apply "$patch"
else
  git -C "$src" apply --reverse --check "$patch"
fi
cp "$root/ios/player.mm" "$src/platform/ios/gdm_player.mm"
cp "$root/ios/game_view.inc" "$src/editor/run/gdm_game_view.inc"
cp "$root/ios/quick_open.inc" "$src/drivers/apple_embedded/gdm_project_browser.inc"
cp "$root/ios/pointer.inc" "$src/drivers/apple_embedded/gdm_pointer.inc"
