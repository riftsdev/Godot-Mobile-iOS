#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TARGET="${1:-editor}"
case "$TARGET" in editor|template_debug) ;; *) echo 'Use editor ou template_debug' >&2; exit 2;; esac
if [[ "$(uname -s)" != Darwin ]]; then echo 'Requer macOS com Xcode e SDK iOS.' >&2; exit 2; fi
REF=4.5-stable
SRC="$ROOT/work/godot"
OUT="$ROOT/out/$TARGET"
mkdir -p "$OUT" "$ROOT/work"
if [[ ! -d "$SRC/.git" ]]; then
  git clone --depth 1 --branch "$REF" https://github.com/godotengine/godot.git "$SRC"
fi
if [[ "$(git -C "$SRC" describe --tags --exact-match HEAD 2>/dev/null || true)" != "$REF" ]]; then
  echo "Fonte diferente de $REF; use uma cópia limpa." >&2; exit 2
fi
if [[ "$TARGET" == editor ]]; then
  python3 "$ROOT/scripts/patch-ios-keyboard.py" "$SRC" | tee "$OUT/patches.txt"
  python3 "$ROOT/scripts/patch-ios-storage.py" "$SRC" | tee -a "$OUT/patches.txt"
  python3 "$ROOT/scripts/patch-ios-editor-launch.py" "$SRC" | tee -a "$OUT/patches.txt"
  python3 "$ROOT/scripts/patch-ios-play.py" "$SRC" | tee -a "$OUT/patches.txt"
  python3 "$ROOT/scripts/patch-ios-editor-mobile.py" "$SRC" | tee -a "$OUT/patches.txt"
  python3 "$ROOT/scripts/patch-ios-files.py" "$SRC" | tee -a "$OUT/patches.txt"
  python3 "$ROOT/scripts/patch-ios-instant-preview.py" "$SRC" | tee -a "$OUT/patches.txt"
  python3 "$ROOT/scripts/patch-ios-embedded-preview.py" "$SRC" | tee -a "$OUT/patches.txt"
  python3 "$ROOT/scripts/patch-ios-creation-export.py" "$SRC" | tee -a "$OUT/patches.txt"
  bash "$ROOT/scripts/apply-evolution.sh" "$SRC"
fi
cd "$SRC"
{ git rev-parse HEAD; xcodebuild -version; xcrun --sdk iphoneos --show-sdk-version; python3 --version; scons --version; } 2>&1 | tee "$OUT/environment.txt"
# Metal nativo; sem Vulkan/MoltenVK para reduzir dependências iniciais.
# Não força generate_bundle: a embalagem oficial é para templates, não o editor.
set +e
scons platform=ios arch=arm64 target="$TARGET" metal=yes vulkan=no optimize=size debug_symbols=no -j"${JOBS:-3}" 2>&1 | tee "$OUT/build.log"
status=${PIPESTATUS[0]}
set -e
printf '%s\n' "$status" > "$OUT/exit-code.txt"
if [[ "$status" != 0 ]]; then
  echo 'Compilação falhou; consulte build.log.' >&2
  exit "$status"
fi
find bin -maxdepth 1 -type f -name "libgodot.ios.${TARGET}.arm64*.a" -exec cp {} "$OUT/" \;
if ! compgen -G "$OUT/libgodot*.a" >/dev/null; then
  echo 'Nenhuma biblioteca esperada encontrada.' >&2; exit 3
fi
for f in "$OUT"/*.a; do file "$f"; xcrun lipo -info "$f"; done | tee "$OUT/binaries.txt"

git -C "$ROOT" rev-parse HEAD > "$OUT/port-commit.txt"
