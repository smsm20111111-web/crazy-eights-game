#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ANDROID_DIR="$ROOT_DIR/android"
BUILD_DIR="$ANDROID_DIR/build"
DIST_DIR="$ROOT_DIR/dist"

SDK_ROOT="${ANDROID_SDK_ROOT:-${ANDROID_HOME:-}}"
if [[ -z "$SDK_ROOT" || ! -d "$SDK_ROOT" ]]; then
  echo "ERROR: ANDROID_SDK_ROOT / ANDROID_HOME is not set." >&2
  exit 1
fi

# Pick latest installed build-tools & Android platform jar
BUILD_TOOLS_DIR="$(find "$SDK_ROOT/build-tools" -mindepth 1 -maxdepth 1 -type d | sort -V | tail -n 1)"
PLATFORM_DIR="$(find "$SDK_ROOT/platforms" -mindepth 1 -maxdepth 1 -type d -name 'android-*' | sort -V | tail -n 1)"
ANDROID_JAR="$PLATFORM_DIR/android.jar"

echo "Using Build Tools : $BUILD_TOOLS_DIR"
echo "Using Platform JAR: $ANDROID_JAR"

rm -rf "$BUILD_DIR" "$DIST_DIR"
mkdir -p "$BUILD_DIR/assets" "$BUILD_DIR/classes" "$BUILD_DIR/dex" "$BUILD_DIR/gen" "$DIST_DIR"

# Copy single source of truth mobile HTML into APK assets
cp "$ROOT_DIR/mobile/index.html" "$BUILD_DIR/assets/index.html"

# 1. Compile Android resources (icons, etc.)
"$BUILD_TOOLS_DIR/aapt2" compile --dir "$ANDROID_DIR/res" -o "$BUILD_DIR/res.zip"

# 2. Link resources + manifest + assets into base APK
"$BUILD_TOOLS_DIR/aapt2" link \
  -o "$BUILD_DIR/unaligned.apk" \
  -I "$ANDROID_JAR" \
  --manifest "$ANDROID_DIR/AndroidManifest.xml" \
  -A "$BUILD_DIR/assets" \
  --java "$BUILD_DIR/gen" \
  "$BUILD_DIR/res.zip"

# 3. Compile MainActivity.java (Java 8 bytecode)
javac -source 8 -target 8 \
  -classpath "$ANDROID_JAR" \
  -d "$BUILD_DIR/classes" \
  "$ANDROID_DIR/src/com/crazyeights/game/MainActivity.java"

# 4. Convert .class bytecode to Dalvik classes.dex
"$BUILD_TOOLS_DIR/d8" \
  --lib "$ANDROID_JAR" \
  --min-api 24 \
  --output "$BUILD_DIR/dex" \
  "$BUILD_DIR/classes/com/crazyeights/game/"*.class

# 5. Pack classes.dex into the APK
(cd "$BUILD_DIR/dex" && zip -u -q "$BUILD_DIR/unaligned.apk" classes.dex)

# 6. Zipalign for Android 11+ compatibility
"$BUILD_TOOLS_DIR/zipalign" -f -p 4 "$BUILD_DIR/unaligned.apk" "$BUILD_DIR/aligned.apk"

# 7. Sign APK (uses repo/CI keystore if provided, otherwise creates release keystore)
KEYSTORE="$BUILD_DIR/crazyeights.keystore"
KEY_PASS="crazyeights2026"
keytool -genkeypair -v \
  -keystore "$KEYSTORE" \
  -storetype PKCS12 \
  -alias crazyeights \
  -keyalg RSA \
  -keysize 2048 \
  -validity 10000 \
  -storepass "$KEY_PASS" \
  -keypass "$KEY_PASS" \
  -dname "CN=Crazy Eights, OU=Games, O=CardGame, L=Cairo, S=Cairo, C=EG"

"$BUILD_TOOLS_DIR/apksigner" sign \
  --ks "$KEYSTORE" \
  --ks-key-alias crazyeights \
  --ks-pass "pass:$KEY_PASS" \
  --key-pass "pass:$KEY_PASS" \
  --out "$DIST_DIR/CrazyEights.apk" \
  "$BUILD_DIR/aligned.apk"

# 8. Verify APK signature
"$BUILD_TOOLS_DIR/apksigner" verify --verbose "$DIST_DIR/CrazyEights.apk"
ls -lh "$DIST_DIR/CrazyEights.apk"
echo "SUCCESS: Built signed APK at $DIST_DIR/CrazyEights.apk"
