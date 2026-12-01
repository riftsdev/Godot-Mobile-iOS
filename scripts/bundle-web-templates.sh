#!/usr/bin/env bash
set -euo pipefail
app="$1"
archive="${GDM_TEMPLATE_ARCHIVE:-$RUNNER_TEMP/Godot_v4.5-stable_export_templates.tpz}"
if [[ ! -f "$archive" ]]; then
  curl --fail --location --retry 3 --output "$archive.part" https://github.com/godotengine/godot-builds/releases/download/4.5-stable/Godot_v4.5-stable_export_templates.tpz
  mv "$archive.part" "$archive"
fi
echo "375d83b661794f91746d2dec9b569a99d4d24f85a70c4ec0068aafb18b551d53  $archive" | shasum -a 256 -c -
for kind in debug release; do
  file="web_nothreads_${kind}.zip"
  unzip -p "$archive" "templates/$file" > "$app/$file"
  unzip -tq "$app/$file"
done
