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
badge=$("$tools/aapt" dump badging "$input")
pkg=$(sed -n '1p' <<<"$badge")
[[ $pkg == "package: name='org.luna.autonoma'"* ]]
permissions=$("$tools/aapt" dump permissions "$input")
if grep -Fq 'android.permission.INTERNET' <<<"$permissions"; then
  if [[ ${LUNA_RELEASE_NETWORK_POLICY:-offline} != reviewed-hybrid ]]; then
    echo "La revisión declara red. Firma bloqueada salvo revisión y autorización de la edición híbrida." >&2
    exit 1
  fi
  if grep -Eq 'android.permission.(MANAGE_EXTERNAL_STORAGE|QUERY_ALL_PACKAGES|REQUEST_INSTALL_PACKAGES|READ_CONTACTS|SEND_SMS|ACCESS_FINE_LOCATION)' <<<"$permissions"; then
    echo "La edición híbrida solicita un permiso inesperado." >&2
    exit 1
  fi
fi
# If a build is already signed, do not overwrite or migrate its identity.
if "$tools/apksigner" verify "$input" >/dev/null 2>&1; then
  echo "El APK de entrada ya está firmado." >&2
  exit 1
fi
outdir=$(dirname -- "$output")
tmp=$(mktemp -d -- "$outdir/.luna-sign.XXXXXX")
trap 'rm -rf -- "$tmp"' EXIT
alignment=4
sign_options=()
case ${LUNA_RELEASE_ASSET_POLICY:-standard} in
  standard) ;;
  direct-reviewed)
    # The reviewed candidate contains the pinned GGUF. Leave the normal signing path unchanged.
    [[ $badge != *application-debuggable* ]]
    [[ $(grep -Fx "native-code: 'arm64-v8a'" <<<"$badge") ]]
    script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
    validator="$script_dir/../android-cognitive-asset-qa/apk_zip_slice.py"
    help=$("$tools/apksigner" sign --help)
    grep -Fq -- '--alignment-preserved' <<<"$help"
    python3 "$validator" "$input" >/dev/null
    alignment=64
    sign_options=(--alignment-preserved true --v1-signing-enabled false --v4-signing-enabled false)
    ;;
  *) echo "Política de preparación del APK desconocida." >&2; exit 2 ;;
esac
"$tools/zipalign" -f -P 16 "$alignment" "$input" "$tmp/aligned.apk"
if [[ $alignment == 64 ]]; then
  start=$(python3 "$validator" "$tmp/aligned.apk")
  [[ $start =~ ^[0-9]+$ && $((start % 64)) == 0 ]]
fi
# apksigner asks for the password interactively; never pass it as an argument or log it.
"$tools/apksigner" sign --ks "$ks" --ks-key-alias "$alias" --v2-signing-enabled true "${sign_options[@]}" --out "$tmp/signed.apk" "$tmp/aligned.apk"
"$tools/zipalign" -c -P 16 "$alignment" "$tmp/signed.apk"
if [[ $alignment == 64 ]]; then
  [[ $(python3 "$validator" "$tmp/signed.apk") == "$start" ]]
  printf 'Offset GGUF verificado tras firma: %s\n' "$start"
fi
report=$("$tools/apksigner" verify --verbose --print-certs "$tmp/signed.apk")
grep -Eq "^Verified using v[23] scheme .*: true$" <<<"$report"
# Refuse to release a different identity even if the APK signature is valid.
mapfile -t identities < <(sed -nE 's/^Signer #[0-9]+ certificate SHA-256 digest: ([[:xdigit:]]+)$/\1/p; s/^V[0-9]+ Signer: certificate SHA-256 digest: ([[:xdigit:]]+)$/\1/p' <<<"$report" | tr '[:upper:]' '[:lower:]' | sort -u)
[[ ${#identities[@]} == 1 && ${identities[0]} == "$cert" ]]
[[ $("$tools/aapt" dump badging "$tmp/signed.apk" | sed -n '1p') == "$pkg" ]]
# A hard link does not overwrite an existing destination (also guards a concurrent run).
ln -- "$tmp/signed.apk" "$output"
printf '%s\n' "$pkg" "SHA-256 certificado: $cert"
sha256sum -- "$output"
