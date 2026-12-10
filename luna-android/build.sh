#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"
: "${ANDROID_SDK_ROOT:?Android SDK 35 and Build Tools 35.0.0 are required}"
: "${LLAMA_DIR:?Set LLAMA_DIR to a llama.cpp checkout at bc091a4dc585af25c438c8473285a8cfec5c7695}"
: "${LUNA_KEYSTORE:?Set the path to the release PKCS12 keystore}"
: "${LUNA_PASS_FILE:?Set the path to a private password file outside the repository}"

if [[ $(git -C "$LLAMA_DIR" rev-parse HEAD) != bc091a4dc585af25c438c8473285a8cfec5c7695 ]] ||
   [[ -n $(git -C "$LLAMA_DIR" status --porcelain --untracked-files=no) ]]; then
    echo "Use a clean checkout of the pinned llama.cpp revision." >&2
    exit 1
fi

tools="$ANDROID_SDK_ROOT/build-tools/35.0.0"
ndk="$ANDROID_SDK_ROOT/ndk/28.2.13676358"
platform="$ANDROID_SDK_ROOT/platforms/android-35/android.jar"
cmake_bin=${CMAKE:-cmake}
java_home=${JAVA_HOME:+$JAVA_HOME/bin/}
output=${LUNA_BUILD_DIR:-"$PWD/build"}
mkdir -p "$output"
output=$(realpath "$output")
temp=$(mktemp -d "$output/package.XXXXXXXX")
trap 'rm -rf "$temp"' EXIT
mkdir -p "$temp/classes" "$temp/dex" "$temp/assets"
cp "$LLAMA_DIR/LICENSE" "$temp/assets/llama.cpp-LICENSE.txt"

for abi in arm64-v8a x86_64; do
    "$cmake_bin" -S src/native -B "$output/native-$abi" -DLLAMA_DIR="$LLAMA_DIR" \
        -DCMAKE_TOOLCHAIN_FILE="$ndk/build/cmake/android.toolchain.cmake" -DANDROID_ABI="$abi" \
        -DANDROID_PLATFORM=android-29 -DANDROID_STL=c++_static -DCMAKE_BUILD_TYPE=Release
    "$cmake_bin" --build "$output/native-$abi" --target luna --parallel "${LUNA_BUILD_JOBS:-3}"
    mkdir -p "$temp/lib/$abi"
    "$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/llvm-strip" --strip-unneeded \
        -o "$temp/lib/$abi/libluna.so" "$output/native-$abi/libluna.so"
done

mapfile -d '' -t sources < <(find src/java -name '*.java' -print0)
"${java_home}javac" -encoding UTF-8 -source 17 -target 17 -classpath "$platform" -d "$temp/classes" "${sources[@]}"
(cd "$temp/classes" && zip -qr "$temp/classes.jar" .)
"$tools/d8" --release --lib "$platform" --min-api 35 --output "$temp/dex" "$temp/classes.jar"
"$tools/aapt2" compile --dir src/res -o "$temp/res.zip"
"$tools/aapt2" link -I "$platform" --manifest src/AndroidManifest.xml -o "$temp/app-unsigned.apk" "$temp/res.zip"
cp "$temp/dex/"*.dex "$temp/"
(cd "$temp" && zip -qr app-unsigned.apk ./*.dex lib assets)
"$tools/zipalign" -P 16 -f 4 "$temp/app-unsigned.apk" "$temp/app-aligned.apk"
"$tools/apksigner" sign --ks "$LUNA_KEYSTORE" --ks-key-alias luna --ks-pass "file:$LUNA_PASS_FILE" \
    --v4-signing-enabled false --out "$temp/LUNA-AI-AUTONOMA.apk" "$temp/app-aligned.apk"
"$tools/apksigner" verify --verbose --print-certs "$temp/LUNA-AI-AUTONOMA.apk"
"$tools/zipalign" -c -P 16 4 "$temp/LUNA-AI-AUTONOMA.apk"
mv "$temp/LUNA-AI-AUTONOMA.apk" "$output/"
(cd "$output" && sha256sum LUNA-AI-AUTONOMA.apk > LUNA-AI-AUTONOMA.apk.sha256)
