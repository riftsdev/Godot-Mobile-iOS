#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
LIB="$(find "$ROOT/input" -type f -name 'libgodot.ios.editor.arm64.a' -print -quit)"
[[ -n "$LIB" ]] || { echo 'Biblioteca do editor ausente.' >&2; exit 2; }
source_commit="$(cat "$(dirname "$LIB")/port-commit.txt")"
[[ "$source_commit" == "$(git -C "$ROOT" rev-parse HEAD)" ]] || { echo 'A biblioteca e o empacotador precisam ser do mesmo commit.' >&2; exit 2; }
OUT="$ROOT/package"
APP="$OUT/Payload/GodotMobile.app"
mkdir -p "$APP"
xcrun lipo "$LIB" -verify_arch arm64 2>&1 | tee "$OUT/architecture.txt"
xcrun lipo -info "$LIB" | tee -a "$OUT/architecture.txt"
SDK="$(xcrun --sdk iphoneos --show-sdk-path)"
# Teste de ligação com o entry point e UIApplicationDelegate oficiais
# que já estão contidos na biblioteca. Não recompila a engine.
frameworks=(UIKit Foundation CoreFoundation CoreGraphics QuartzCore Metal MetalFX OpenGLES AudioToolbox AVFoundation CoreAudio CoreAudioKit CoreMedia CoreVideo CoreMotion CoreHaptics CoreText GameController GameKit Security SystemConfiguration Network CFNetwork CoreServices MobileCoreServices UniformTypeIdentifiers VideoToolbox ImageIO Accelerate IOKit Photos StoreKit CoreLocation CoreBluetooth WebKit UserNotifications)
flags=()
for framework in "${frameworks[@]}"; do
  if [[ -d "$SDK/System/Library/Frameworks/$framework.framework" ]]; then
    flags+=(-framework "$framework")
  fi
done
# O exportador oficial fornece esses hooks no aplicativo host.
# Neste primeiro build não há plugins nativos externos a registrar.
cat > "$OUT/plugin-hooks.cpp" <<'CPP'
#include "platform/ios/api/api.h"
// The upstream header declares these functions with C++ linkage.
void godot_apple_embedded_plugins_initialize() {}
void godot_apple_embedded_plugins_deinitialize() {}
// Provide explicit C-linkage aliases as well, for compatibility with hosts
// using a C ABI. Distinct C++ identifiers prevent name conflicts.
extern "C" void init_c() __asm__("_godot_apple_embedded_plugins_initialize");
extern "C" void deinit_c() __asm__("_godot_apple_embedded_plugins_deinitialize");
void init_c() {}
void deinit_c() {}
CPP
# Compile separately, force C++ language, and inspect actual Mach-O symbols.
xcrun --sdk iphoneos clang++ -x c++ -std=c++17 -arch arm64 -isysroot "$SDK" -miphoneos-version-min=15.0 -DIOS_ENABLED -I"$ROOT/upstream" -c "$OUT/plugin-hooks.cpp" -o "$OUT/plugin-hooks.o"
xcrun nm -g "$OUT/plugin-hooks.o" | tee "$OUT/plugin-symbols.txt"
python3 - "$OUT/plugin-symbols.txt" <<'PY'
import sys
from pathlib import Path
symbols = {line.split()[-1] for line in Path(sys.argv[1]).read_text().splitlines() if line.strip()}
expected = {"__Z39godot_apple_embedded_plugins_initializev", "__Z41godot_apple_embedded_plugins_deinitializev"}
missing = expected - symbols
if missing:
    raise SystemExit("Missing C++ symbols: " + ", ".join(sorted(missing)))
print("C++ plugin symbols verified.")
PY
set +e
xcrun --sdk iphoneos clang++ -arch arm64 -isysroot "$SDK" -miphoneos-version-min=15.0 -ObjC -Wl,-u,_main "$OUT/plugin-hooks.o" "$LIB" "${flags[@]}" -lz -liconv -lbz2 -lcompression -o "$APP/GodotMobile" 2>&1 | tee "$OUT/link.log"
status=${PIPESTATUS[0]}
set -e
[[ "$status" == 0 ]] || exit "$status"
chmod 755 "$APP/GodotMobile"
# O process_args() oficial lê godot_cmdline do Info.plist.
python3 - "$APP/Info.plist" <<'PY'
import sys, plistlib
info = dict(CFBundleExecutable="GodotMobile", CFBundleIdentifier="org.riftsdev.godotmobile", CFBundleName="Godot Mobile", CFBundleDisplayName="Godot Mobile", CFBundlePackageType="APPL", CFBundleInfoDictionaryVersion="6.0", CFBundleShortVersionString="0.5", CFBundleVersion="15", MinimumOSVersion="15.0", LSRequiresIPhoneOS=True, UIDeviceFamily=[1, 2], UIRequiresFullScreen=True, UILaunchScreen={}, UIFileSharingEnabled=True, LSSupportsOpeningDocumentsInPlace=True, UISupportedInterfaceOrientations=["UIInterfaceOrientationLandscapeLeft", "UIInterfaceOrientationLandscapeRight"], godot_cmdline=["--project-manager", "--rendering-method", "mobile"])
info["UISupportedInterfaceOrientations~ipad"] = info["UISupportedInterfaceOrientations"]
# Experimental local game testing: declare Game Mode support.
info["LSSupportsGameMode"] = True
info["UIApplicationSupportsIndirectInputEvents"] = True
# Loose PNG app icons, supported for sideloaded bundles.
info["CFBundleIcons"] = {"CFBundlePrimaryIcon": {"CFBundleIconFiles": ["AppIcon60x60"], "UIPrerenderedIcon": True}}
info["CFBundleIcons~ipad"] = {"CFBundlePrimaryIcon": {"CFBundleIconFiles": ["AppIcon60x60", "AppIcon76x76", "AppIcon83.5x83.5"], "UIPrerenderedIcon": True}}
info.update(CFBundleSupportedPlatforms=["iPhoneOS"], DTPlatformName="iphoneos", CFBundleDevelopmentRegion="en", UIRequiredDeviceCapabilities=["arm64"], UIStatusBarHidden=True, NSCameraUsageDescription="Camera for project testing.", NSMicrophoneUsageDescription="Microphone for project testing.", NSPhotoLibraryUsageDescription="Import project assets.")
with open(sys.argv[1], "wb") as f:
    plistlib.dump(info, f)
PY
cp "$ROOT/ios/player.html" "$APP/player.html"
bash "$ROOT/scripts/bundle-web-templates.sh" "$APP"
cp "$ROOT/upstream/LICENSE.txt" "$APP/LICENSE-Godot.txt"
cp "$ROOT/upstream/COPYRIGHT.txt" "$APP/COPYRIGHT-Godot.txt"
if [[ -f "$ROOT/upstream/misc/dist/ios_xcode/PrivacyInfo.xcprivacy" ]]; then
  cp "$ROOT/upstream/misc/dist/ios_xcode/PrivacyInfo.xcprivacy" "$APP/"
fi
# Use the selected Godot Mobile artwork. Generate opaque PNGs at iOS icon sizes.
ICON="$ROOT/assets/GodotMobileIcon.jpg"
test -f "$ICON"
sips -s format png -z 120 120 "$ICON" --out "$APP/AppIcon60x60@2x.png"
sips -s format png -z 180 180 "$ICON" --out "$APP/AppIcon60x60@3x.png"
sips -s format png -z 76 76 "$ICON" --out "$APP/AppIcon76x76.png"
sips -s format png -z 152 152 "$ICON" --out "$APP/AppIcon76x76@2x.png"
sips -s format png -z 167 167 "$ICON" --out "$APP/AppIcon83.5x83.5@2x.png"
sips -g pixelWidth -g pixelHeight "$APP"/AppIcon*.png | tee "$OUT/icons.txt"
plutil -lint "$APP/Info.plist"
file "$APP/GodotMobile" | tee "$OUT/binary.txt"
xcrun otool -L "$APP/GodotMobile" | tee "$OUT/dependencies.txt"
# Assinatura ad hoc local: fornece uma assinatura estrutural para o AltStore
# substituir pela assinatura de desenvolvimento do usuário. Não autoriza instalação.
codesign --force --sign - --timestamp=none "$APP" 2>&1 | tee "$OUT/codesign.txt"
codesign --verify --strict --verbose=2 "$APP" 2>&1 | tee -a "$OUT/codesign.txt"
codesign -d --verbose=4 "$APP" 2>&1 | tee -a "$OUT/codesign.txt"
cd "$OUT"
zip -q -r Godot-Mobile-iOS-0.5-experimental-resign.ipa Payload
unzip -tq Godot-Mobile-iOS-0.5-experimental-resign.ipa | tee "$OUT/archive.txt"

