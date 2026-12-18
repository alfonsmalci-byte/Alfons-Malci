#!/usr/bin/env bash
# Private operator only. Never run on CI or upload this operation's inputs/outputs.
set -euo pipefail
umask 077
die() { printf '%s\n' "$*" >&2; exit 1; }
[[ $# == 5 ]] || die 'Uso privado: APK_REVISADO APK_BASE ALMACEN ALIAS DIRECTORIO_PRIVADO'
[[ -z ${CI:-} && -z ${GITHUB_ACTIONS:-} && -t 0 ]] || die 'Se requiere una sesión privada interactiva.'
readonly unsigned_sha=96693da5bdc97a3a9cf3724affbfa0389d80e7f14cb5ee50254315d836d20c0b
readonly unsigned_bytes=513458790
readonly baseline_sha=9c7fc448d0672289224deb488c7802ba811b719e8505ce158c7f11be88951e8d
readonly original_cert=32e93418e0026ebf80b5a80dced3cb7a165d47b91a1e19b4b99f38697ae5bc88
readonly next_code=6
readonly dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
input=$(realpath -e -- "$1"); baseline=$(realpath -e -- "$2")
keystore=$(realpath -e -- "$3"); alias=$4; out_dir=$(realpath -e -- "$5")
[[ -n $alias && -f $input && -f $baseline && -f $keystore ]] || die 'Faltan las entradas privadas.'
[[ -d $out_dir && $(stat -c '%u:%a' -- "$out_dir") == "$(id -u):700" ]] ||
  die 'El directorio de salida debe ser privado (0700) y propio.'
out="$out_dir/Luna.apk"
[[ ! -e $out && ! -L $out ]] || die 'Ya existe Luna.apk; no se reemplazará.'
tools=$(realpath -e -- "${ANDROID_BUILD_TOOLS:?Indica los Android Build Tools de la sesión privada}")
export ANDROID_BUILD_TOOLS="$tools"
[[ -x $tools/apksigner && -x $tools/zipalign && -x $tools/aapt ]] || die 'Build Tools incompletas.'
hash() { sha256sum < "$1" | cut -d' ' -f1; }
[[ $(stat -c %s -- "$input") == "$unsigned_bytes" && $(hash "$input") == "$unsigned_sha" ]] ||
  die 'La compilación sin firmar no es la que fue revisada.'
[[ $(stat -c %s -- "$baseline") -le 67108864 && $(hash "$baseline") == "$baseline_sha" ]] ||
  die 'El APK de referencia no es el que fue revisado.'

stage=$(mktemp -d -- "$out_dir/.luna-transaction.XXXXXXXX")
trap 'rm -rf -- "$stage"' EXIT
cp --reflink=auto -- "$input" "$stage/reviewed.apk"
cp --reflink=auto -- "$baseline" "$stage/baseline.apk"
[[ $(stat -c %s -- "$stage/reviewed.apk") == "$unsigned_bytes" &&
   $(hash "$stage/reviewed.apk") == "$unsigned_sha" &&
   $(hash "$stage/baseline.apk") == "$baseline_sha" ]] || die 'Cambió una entrada durante la copia.'

# Verify the historical trust anchor before the first key operation.
python3 -I - "$dir/verify-luna-signed-pair.py" "$tools" "$stage/baseline.apk" "$original_cert" <<'PY'
import pathlib, runpy, sys
helper = runpy.run_path(sys.argv[1])
tools, baseline = map(pathlib.Path, sys.argv[2:4])
if helper["metadata"](tools, baseline)[0] != 3 or helper["certificate"](tools, baseline) != sys.argv[4]:
    sys.exit("Referencia de firma original no válida.")
PY
python3 -I "$dir/check_luna_elf_pages.py" "$stage/reviewed.apk"
signed="$stage/signed.apk"
LUNA_RELEASE_ASSET_POLICY=direct-reviewed LUNA_RELEASE_NETWORK_POLICY=reviewed-hybrid \
  bash "$dir/luna-autonoma-sign.sh" "$stage/reviewed.apk" "$unsigned_sha" \
    "$keystore" "$alias" "$original_cert" "$signed"
candidate_sha=$(hash "$signed")
python3 -I "$dir/verify-luna-signed-pair.py" --tools "$tools" --baseline "$stage/baseline.apk" \
  --candidate "$signed" --certificate-sha256 "$original_cert" --candidate-sha256 "$candidate_sha" \
  --reviewed-unsigned "$stage/reviewed.apk" --reviewed-unsigned-sha256 "$unsigned_sha" \
  --candidate-version "$next_code"
python3 -I "$dir/check_luna_elf_pages.py" "$signed"
[[ $(hash "$signed") == "$candidate_sha" ]] || die 'Cambió la salida durante las verificaciones.'
# Commit the result only after all checks; do not overwrite even across two operators.
ln -T -- "$signed" "$out"
printf 'APK verificado en privado (no publicado): %s\n' "$candidate_sha"
