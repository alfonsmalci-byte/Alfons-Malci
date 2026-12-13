#!/usr/bin/env bash
# Real-tool QA only: signs local scratch copies with fresh disposable certificates.
set -euo pipefail
[[ $# == 2 ]] || { echo "Uso: $0 APK_SIN_FIRMAR ANDROID_BUILD_TOOLS" >&2; exit 2; }
reviewed=$(realpath -- "$1"); b=$(realpath -- "$2")
p=$(realpath -- "$(dirname -- "$0")/pack-luna-signed.py")
qa=$(mktemp -d)
trap 'rm -rf -- "$qa"' EXIT
umask 077
export QA_PASS="$(openssl rand -hex 20)"
keytool -genkeypair -keystore "$qa/test.p12" -storetype PKCS12 -storepass:env QA_PASS -alias qa \
    -keyalg RSA -keysize 3072 -dname 'CN=Luna packaging QA only' -validity 1 >/dev/null 2>&1
"$b/zipalign" -f -P 16 4 "$reviewed" "$qa/aligned.apk"
sign() {
    "$b/apksigner" sign --ks "$qa/test.p12" --ks-key-alias qa --ks-pass env:QA_PASS \
        --v1-signing-enabled false --v4-signing-enabled false --out "$2" "$1"
}
sign "$qa/aligned.apk" "$qa/signed.apk"
cert=$("$b/apksigner" verify --print-certs "$qa/signed.apk" | sed -n 's/^Signer #1 certificate SHA-256 digest: //p')
sha=$(sha256sum -- "$reviewed" | cut -d' ' -f1)
version_code=$("$b/aapt" dump badging "$reviewed" | sed -n "s/^package: .*versionCode='\([0-9][0-9]*\)'.*/\1/p")
[[ $version_code =~ ^[0-9]+$ && $version_code -ge 2 ]]
base=(--reviewed "$reviewed" --reviewed-sha256 "$sha" --signed "$qa/signed.apk" \
      --installed-signer-sha256 "$cert" --installed-version-code "$((version_code-1))" --build-tools "$b")
run(){ python3 "$p" "$@" ; }
mkdir "$qa"/{accepted,repeated,rejected}
report=$(run "${base[@]}" --zip "$qa/accepted/Luna-App.zip")
zip_sha=$(sha256sum "$qa/accepted/Luna-App.zip" | cut -d " " -f 1)
grep -Fx "SHA-256 del ZIP: $zip_sha." <<< "$report"
run "${base[@]}" --zip "$qa/repeated/Luna-App.zip"
cmp "$qa/accepted/Luna-App.zip" "$qa/repeated/Luna-App.zip"
name=$(unzip -Z1 "$qa/accepted/Luna-App.zip")
[[ $name =~ ^Luna-[0-9]+\.[0-9]+(\.[0-9]+)?\.apk$ ]]
unzip -p "$qa/accepted/Luna-App.zip" "$name" > "$qa/extracted.apk"
cmp "$qa/signed.apk" "$qa/extracted.apk"
"$b/apksigner" verify --min-sdk-version 35 --max-sdk-version 35 "$qa/extracted.apk"
reject(){
    if run "${base[@]}" --zip "$qa/rejected/Luna-App.zip" "$@"; then
        echo 'Entrada incorrecta aceptada' >&2; exit 1
    fi
    test ! -e "$qa/rejected/Luna-App.zip"
}
zero=$(printf '%064d' 0)
reject --installed-signer-sha256 "$zero"
reject --installed-version-code "$version_code"
reject --reviewed-sha256 "$zero"
reject --signed "$reviewed"
if report=$(run "${base[@]}" --zip "$qa/accepted/Luna-App.zip")
zip_sha=$(sha256sum "$qa/accepted/Luna-App.zip" | cut -d " " -f 1)
grep -Fx "SHA-256 del ZIP: $zip_sha." <<< "$report"; then exit 1; fi
cmp "$qa/accepted/Luna-App.zip" "$qa/repeated/Luna-App.zip"
cp "$reviewed" "$qa/altered.apk"
python3 - "$qa/altered.apk" <<'PY'
import sys, zipfile
with zipfile.ZipFile(sys.argv[1],"a") as z:
    z.writestr("assets/qa-deliberate-difference.txt","distinct fixture")
PY
"$b/zipalign" -f -P 16 4 "$qa/altered.apk" "$qa/altered-aligned.apk"
sign "$qa/altered-aligned.apk" "$qa/altered-signed.apk"
"$b/apksigner" verify --min-sdk-version 35 --max-sdk-version 35 "$qa/altered-signed.apk"
reject --signed "$qa/altered-signed.apk"
echo 'luna_direct_apk_package_real_tools=PASS'
