#!/usr/bin/env bash
# Run only in a private environment, never in the public build workflow.
set -euo pipefail
umask 077
if [[ $# != 6 ]]; then
  echo "Uso: sign-existing-key.sh APK_SIN_FIRMAR SHA256_APK ALMACEN ALIAS HUELLA_CERTIFICADO APK_SALIDA" >&2
  exit 2
fi
input=$1; digest=${2,,}; ks=$3; alias=$4; cert=${5,,}; output=$6
[[ -f $input && -f $ks && ! -e $output && ! -L $output ]]
[[ $digest =~ ^[a-f0-9]{64}$ && $cert =~ ^[a-f0-9]{64}$ ]]
tools=${ANDROID_BUILD_TOOLS:?Indica el directorio privado de tus Android Build Tools}
[[ -x $tools/apksigner && -x $tools/zipalign && -x $tools/aapt ]]
printf '%s  %s\n' "$digest" "$input" | sha256sum --status -c -
pkg=$("$tools/aapt" dump badging "$input" | sed -n '1p')
[[ $pkg == "package: name='org.luna.autonoma'"* ]]
if "$tools/aapt" dump permissions "$input" | grep -F 'android.permission.INTERNET'; then
  echo "El APK declara red; no corresponde a esta edición sin conexión." >&2
  exit 1
fi
# If a build is already signed, do not overwrite or migrate its identity.
if "$tools/apksigner" verify "$input" >/dev/null 2>&1; then
  echo "El APK de entrada ya está firmado." >&2
  exit 1
fi
outdir=$(dirname -- "$output")
tmp=$(mktemp -d -- "$outdir/.luna-sign.XXXXXX")
trap 'rm -rf -- "$tmp"' EXIT
"$tools/zipalign" -f -P 16 4 "$input" "$tmp/aligned.apk"
# apksigner asks for the password interactively; never pass it as an argument or log it.
"$tools/apksigner" sign --ks "$ks" --ks-key-alias "$alias" --v2-signing-enabled true --out "$tmp/signed.apk" "$tmp/aligned.apk"
"$tools/zipalign" -c -P 16 4 "$tmp/signed.apk"
report=$("$tools/apksigner" verify --verbose --print-certs "$tmp/signed.apk")
grep -qF "Verified using v2 scheme (APK Signature Scheme v2): true" <<<"$report"
# Refuse to release a different identity even if the APK signature is valid.
mapfile -t identities < <(sed -nE 's/^Signer #[0-9]+ certificate SHA-256 digest: ([[:xdigit:]]+)$/\1/p; s/^V[0-9]+ Signer: certificate SHA-256 digest: ([[:xdigit:]]+)$/\1/p' <<<"$report" | tr '[:upper:]' '[:lower:]' | sort -u)
[[ ${#identities[@]} == 1 && ${identities[0]} == "$cert" ]]
[[ $("$tools/aapt" dump badging "$tmp/signed.apk" | sed -n '1p') == "$pkg" ]]
# A hard link does not overwrite an existing destination (also guards a concurrent run).
ln -- "$tmp/signed.apk" "$output"
printf '%s\n' "$pkg" "SHA-256 certificado: $cert"
sha256sum -- "$output"
