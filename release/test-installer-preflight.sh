#!/usr/bin/env bash
# Linux-only: targeted diagnostics with mocked Android calls, never a phone or a real key.
set -euo pipefail
export LC_ALL=C
release_dir=$(cd -- "$(dirname -- "$0")" && pwd)
d=$(mktemp -d)
trap 'rm -rf -- "$d"' EXIT
export HOME=$d/home PREFIX=$d/prefix MOCK_ROOT=$d PATH=$d/bin:$PATH
unset LUNA_SIGNING_IDENTITY
mkdir -p "$d/bin" "$d/apk" "$HOME/.ssh" "$HOME/storage/downloads" "$PREFIX/bin" "$PREFIX/share/java"
touch "$HOME/.ssh/test_firma" "$HOME/storage/downloads/Actualizar-Luna.zip" \
  "$HOME/storage/downloads/Luna-Respaldo-Firma-Cifrado.zip" "$d/apk/base.apk" "$PREFIX/share/java/apksigner.jar"
sed -e 's/@KEY_BASENAME@/test_firma/g' -e 's/@TARGET_CODE@/3/g' \
  -e 's/@TARGET_NAME@/1.2.0/g' -e 's/@APK_BYTES@/1000/g' -e 's/@APK_SHA@/unused/g' \
  "$release_dir/actualizar-luna.template.sh" >"$d/install.sh"
export TEST_CERT
TEST_CERT=$(sed -n 's/^cert=//p' "$d/install.sh")
bash -n "$d/install.sh"
cat >"$d/bin/pm" <<'MOCK'
#!/usr/bin/env bash
[[ $* == 'path org.luna.autonoma' ]] || exit 99
case $CASE in
  query) printf 'PRIVATE-FAILURE-SENTINEL\n' >&2; exit 1 ;;
  empty) exit 0 ;;
  malformed) printf 'package:relative/base.apk\n' ;;
  ambiguous) printf 'package:%s/apk/base.apk\npackage:%s/other/base.apk\n' "$MOCK_ROOT" "$MOCK_ROOT" ;;
  unreadable) printf 'package:%s/absent/base.apk\n' "$MOCK_ROOT" ;;
  *) printf 'package:%s/apk/base.apk\npackage:%s/apk/split.apk\n' "$MOCK_ROOT" "$MOCK_ROOT" ;;
esac
MOCK
cat >"$d/bin/getprop" <<'MOCK'
#!/usr/bin/env bash
case "$1" in ro.build.version.sdk) echo 35;; ro.product.cpu.abilist) echo arm64-v8a;; *) exit 99;; esac
MOCK
cat >"$d/bin/apksigner" <<'MOCK'
#!/usr/bin/env bash
[[ $1 == verify && $# == 4 ]] || exit 99
[[ $4 == "$MOCK_ROOT/apk/base.apk" ]] || exit 99
case $CASE in
  unverified) echo PRIVATE-FAILURE-SENTINEL >&2; exit 1 ;;
  wrong) cert=$(printf '%064x' 4) ;;
  current|currentV37|multipleV37|badManifest) cert=$TEST_CERT ;;
  *) exit 99 ;;
esac
printf 'Verified using v3 scheme (APK Signature Scheme v3): true\n'
case $CASE in
  currentV37|multipleV37) printf 'V3.0 Signer: certificate SHA-256 digest: %s\n' "$cert" ;;
  *) printf 'Signer #1 certificate SHA-256 digest: %s\n' "$cert" ;;
esac
if [[ $CASE == multipleV37 ]]; then printf 'V3.1 Signer: certificate SHA-256 digest: %064x\n' 4; fi
MOCK
cat >"$d/bin/java" <<'MOCK'
#!/usr/bin/env bash
[[ $1 == -cp && -f $2 && -f $3 && $4 == "$MOCK_ROOT/apk/base.apk" ]] || exit 99
if [[ $CASE == badManifest ]]; then exit 1; fi
printf "3 true\n"
MOCK
for dep in age python termux-open keytool aapt; do
  cat >"$d/bin/$dep" <<'MOCK'
#!/usr/bin/env bash
touch "$MOCK_ROOT/UNEXPECTED"
exit 99
MOCK
done
cp "$d/bin/age" "$PREFIX/bin/pkg"
chmod +x "$d/bin/"* "$PREFIX/bin/pkg"
# The pseudo-terminal satisfies the same stdin requirement used in Termux, not Android itself.
check_case() {
  export CASE="$1"
  local result=0
  script -qec 'bash "$MOCK_ROOT/install.sh" "$HOME/storage/downloads/Actualizar-Luna.zip"' /dev/null >"$d/result" 2>&1 || result=$?
  grep -Fq "$2" "$d/result" || { cat "$d/result"; return 1; }
  [[ $result == "$3" ]] || return 1
  ! grep -Fq 'PRIVATE-FAILURE-SENTINEL' "$d/result" || return 1
  [[ ! -e $d/UNEXPECTED ]]
}
check_case query '[ANDROID_QUERY_FAILED]' 1
check_case empty '[ANDROID_PACKAGE_NOT_VISIBLE]' 1
check_case malformed '[ANDROID_PACKAGE_PATH_INVALID]' 1
check_case ambiguous '[ANDROID_PACKAGE_PATH_INVALID]' 1
check_case unreadable '[ANDROID_APK_UNREADABLE]' 1
check_case unverified '[ANDROID_SIGNER_UNVERIFIED]' 1
check_case wrong '[ANDROID_SIGNER_MISMATCH]' 1
check_case current 'ya est' 0
check_case currentV37 'ya est' 0
check_case multipleV37 '[ANDROID_SIGNER_MISMATCH]' 1
check_case badManifest '[ANDROID_MANIFEST_INVALID]' 1
printf 'Once casos simulados correctos; no se descifró, firmó ni instaló nada.\n'
