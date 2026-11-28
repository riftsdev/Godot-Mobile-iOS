#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
LIB="$(find "$ROOT/input" -type f -name 'libgodot.ios.editor.arm64.a' -print -quit)"
[[ -n "$LIB" ]] || { echo 'Biblioteca do editor ausente.' >&2; exit 2; }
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
grep -q '__Z39godot_apple_embedded_plugins_initializev
xcrun --sdk iphoneos clang++ -arch arm64 -isysroot "$SDK" -miphoneos-version-min=15.0 -ObjC -Wl,-u,_main "$OUT/plugin-hooks.o" "$LIB" "${flags[@]}" -lz -liconv -lbz2 -lcompression -o "$APP/GodotMobile" 2>&1 | tee "$OUT/link.log"
status=${PIPESTATUS[0]}
set -e
[[ "$status" == 0 ]] || exit "$status"
chmod 755 "$APP/GodotMobile"
# O process_args() oficial lê godot_cmdline do Info.plist.
python3 - "$APP/Info.plist" <<'PY'
import sys, plistlib
info = dict(CFBundleExecutable="GodotMobile", CFBundleIdentifier="org.riftsdev.godotmobile", CFBundleName="Godot Mobile", CFBundleDisplayName="Godot Mobile", CFBundlePackageType="APPL", CFBundleInfoDictionaryVersion="6.0", CFBundleShortVersionString="0.1", CFBundleVersion="4", MinimumOSVersion="15.0", LSRequiresIPhoneOS=True, UIDeviceFamily=[1, 2], UIRequiresFullScreen=True, UILaunchScreen={}, UIFileSharingEnabled=True, LSSupportsOpeningDocumentsInPlace=True, UISupportedInterfaceOrientations=["UIInterfaceOrientationLandscapeLeft", "UIInterfaceOrientationLandscapeRight"], godot_cmdline=["--project-manager", "--rendering-method", "mobile"])
info["UISupportedInterfaceOrientations~ipad"] = info["UISupportedInterfaceOrientations"]
with open(sys.argv[1], "wb") as f:
    plistlib.dump(info, f)
PY
cp "$ROOT/upstream/LICENSE.txt" "$APP/LICENSE-Godot.txt"
cp "$ROOT/upstream/COPYRIGHT.txt" "$APP/COPYRIGHT-Godot.txt"
if [[ -f "$ROOT/upstream/misc/dist/ios_xcode/PrivacyInfo.xcprivacy" ]]; then
  cp "$ROOT/upstream/misc/dist/ios_xcode/PrivacyInfo.xcprivacy" "$APP/"
fi
plutil -lint "$APP/Info.plist"
file "$APP/GodotMobile" | tee "$OUT/binary.txt"
xcrun otool -L "$APP/GodotMobile" | tee "$OUT/dependencies.txt"
# Sem certificado: este pacote ainda precisa ser assinado e testado.
cd "$OUT"
zip -q -r Godot-Mobile-iOS-0.1-unsigned.ipa Payload
 "$OUT/plugin-symbols.txt"
grep -q '__Z41godot_apple_embedded_plugins_deinitializev
xcrun --sdk iphoneos clang++ -arch arm64 -isysroot "$SDK" -miphoneos-version-min=15.0 -ObjC -Wl,-u,_main "$OUT/plugin-hooks.cpp" "$LIB" "${flags[@]}" -lz -liconv -lbz2 -lcompression -o "$APP/GodotMobile" 2>&1 | tee "$OUT/link.log"
status=${PIPESTATUS[0]}
set -e
[[ "$status" == 0 ]] || exit "$status"
chmod 755 "$APP/GodotMobile"
# O process_args() oficial lê godot_cmdline do Info.plist.
python3 - "$APP/Info.plist" <<'PY'
import sys, plistlib
info = dict(CFBundleExecutable="GodotMobile", CFBundleIdentifier="org.riftsdev.godotmobile", CFBundleName="Godot Mobile", CFBundleDisplayName="Godot Mobile", CFBundlePackageType="APPL", CFBundleInfoDictionaryVersion="6.0", CFBundleShortVersionString="0.1", CFBundleVersion="3", MinimumOSVersion="15.0", LSRequiresIPhoneOS=True, UIDeviceFamily=[1, 2], UIRequiresFullScreen=True, UILaunchScreen={}, UIFileSharingEnabled=True, LSSupportsOpeningDocumentsInPlace=True, UISupportedInterfaceOrientations=["UIInterfaceOrientationLandscapeLeft", "UIInterfaceOrientationLandscapeRight"], godot_cmdline=["--project-manager", "--rendering-method", "mobile"])
info["UISupportedInterfaceOrientations~ipad"] = info["UISupportedInterfaceOrientations"]
with open(sys.argv[1], "wb") as f:
    plistlib.dump(info, f)
PY
cp "$ROOT/upstream/LICENSE.txt" "$APP/LICENSE-Godot.txt"
cp "$ROOT/upstream/COPYRIGHT.txt" "$APP/COPYRIGHT-Godot.txt"
if [[ -f "$ROOT/upstream/misc/dist/ios_xcode/PrivacyInfo.xcprivacy" ]]; then
  cp "$ROOT/upstream/misc/dist/ios_xcode/PrivacyInfo.xcprivacy" "$APP/"
fi
plutil -lint "$APP/Info.plist"
file "$APP/GodotMobile" | tee "$OUT/binary.txt"
xcrun otool -L "$APP/GodotMobile" | tee "$OUT/dependencies.txt"
# Sem certificado: este pacote ainda precisa ser assinado e testado.
cd "$OUT"
zip -q -r Godot-Mobile-iOS-0.1-unsigned.ipa Payload
 "$OUT/plugin-symbols.txt"
set +e
xcrun --sdk iphoneos clang++ -arch arm64 -isysroot "$SDK" -miphoneos-version-min=15.0 -ObjC -Wl,-u,_main "$OUT/plugin-hooks.cpp" "$LIB" "${flags[@]}" -lz -liconv -lbz2 -lcompression -o "$APP/GodotMobile" 2>&1 | tee "$OUT/link.log"
status=${PIPESTATUS[0]}
set -e
[[ "$status" == 0 ]] || exit "$status"
chmod 755 "$APP/GodotMobile"
# O process_args() oficial lê godot_cmdline do Info.plist.
python3 - "$APP/Info.plist" <<'PY'
import sys, plistlib
info = dict(CFBundleExecutable="GodotMobile", CFBundleIdentifier="org.riftsdev.godotmobile", CFBundleName="Godot Mobile", CFBundleDisplayName="Godot Mobile", CFBundlePackageType="APPL", CFBundleInfoDictionaryVersion="6.0", CFBundleShortVersionString="0.1", CFBundleVersion="3", MinimumOSVersion="15.0", LSRequiresIPhoneOS=True, UIDeviceFamily=[1, 2], UIRequiresFullScreen=True, UILaunchScreen={}, UIFileSharingEnabled=True, LSSupportsOpeningDocumentsInPlace=True, UISupportedInterfaceOrientations=["UIInterfaceOrientationLandscapeLeft", "UIInterfaceOrientationLandscapeRight"], godot_cmdline=["--project-manager", "--rendering-method", "mobile"])
info["UISupportedInterfaceOrientations~ipad"] = info["UISupportedInterfaceOrientations"]
with open(sys.argv[1], "wb") as f:
    plistlib.dump(info, f)
PY
cp "$ROOT/upstream/LICENSE.txt" "$APP/LICENSE-Godot.txt"
cp "$ROOT/upstream/COPYRIGHT.txt" "$APP/COPYRIGHT-Godot.txt"
if [[ -f "$ROOT/upstream/misc/dist/ios_xcode/PrivacyInfo.xcprivacy" ]]; then
  cp "$ROOT/upstream/misc/dist/ios_xcode/PrivacyInfo.xcprivacy" "$APP/"
fi
plutil -lint "$APP/Info.plist"
file "$APP/GodotMobile" | tee "$OUT/binary.txt"
xcrun otool -L "$APP/GodotMobile" | tee "$OUT/dependencies.txt"
# Sem certificado: este pacote ainda precisa ser assinado e testado.
cd "$OUT"
zip -q -r Godot-Mobile-iOS-0.1-unsigned.ipa Payload
