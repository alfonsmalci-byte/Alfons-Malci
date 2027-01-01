#!/usr/bin/env bash
# Exact upstream QuickJS-NG core (no quickjs-libc). No installed package changes.
set -euo pipefail
test "$#" = 3
src="$(realpath "$1")"
archive="$(realpath "$2")"
output="$(realpath "$3")"
test -d "$output" && test -z "$(ls -A "$output")"
test "$(sha256sum "$archive" | cut -d' ' -f1)" = 99e20b45dc75293abad3a795957de1a5302e16bdbc707c93550aaf20c9891baf
tmp="$(mktemp -d)"
trap 'rm -rf -- "$tmp"' EXIT
tar -xzf "$archive" -C "$tmp" --no-same-owner --no-same-permissions
core="$tmp/quickjs-0.19.0"
test -f "$core/quickjs.c"
cmp "$src/QUICKJS-LICENSE" "$core/LICENSE"
compile() {
  local cc="$1" out="$2"
  "$cc" -std=gnu11 -O2 -D_GNU_SOURCE -fstack-protector-strong -ffile-prefix-map="$core"=/quickjs-core -ffile-prefix-map="$src"=/luna-inline -fPIE -pie -Wl,-z,noexecstack,-z,relro,-z,now -I"$core" \
      "$src/luna_public_inline_js.c" "$core/quickjs.c" "$core/dtoa.c" "$core/libregexp.c" "$core/libunicode.c" -lm -pthread -o "$out"
  chmod 700 "$out"
}
if [ "${LUNA_NDK_HOME:-}" != "" ]; then
  grep -Eq '^Pkg.Revision[[:space:]]*=[[:space:]]*27\.2\.12479018$' "$LUNA_NDK_HOME/source.properties"
  bin="$LUNA_NDK_HOME/toolchains/llvm/prebuilt/linux-x86_64/bin"
  for abi in x86_64 aarch64; do
    compile "$bin/${abi}-linux-android35-clang" "$output/luna-inline-js-$abi"
    readelf -h "$output/luna-inline-js-$abi" | grep -E 'Class:|Machine:'
    readelf -lW "$output/luna-inline-js-$abi" | grep -E 'GNU_STACK.*RW[[:space:]]'
    if readelf -d "$output/luna-inline-js-$abi" | grep -E 'NEEDED.*(libqjs|libquickjs|libstdc\+\+|libc\+\+)'; then exit 1; fi
    readelf -d "$output/luna-inline-js-$abi" | grep NEEDED
  done
  readelf -h "$output/luna-inline-js-x86_64" | grep -F 'Advanced Micro Devices X86-64'
  readelf -h "$output/luna-inline-js-aarch64" | grep -F 'AArch64'
  echo LUNA_INLINE_JS_ARM64_STATIC_CORE_ELF_PASS
else
  compile "${CC:-cc}" "$output/luna-inline-js-host"
fi
(cd "$output" && sha256sum luna-inline-js-*)
