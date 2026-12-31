#!/usr/bin/env bash
set -euo pipefail
qa="$(cd -- "$(dirname -- "$0")" && pwd)"
exact="$(realpath "${1:?pass exact BundledGguf.java}")"
printf '%s  %s\n' d284e92b636ca3b1c02256ab32874d1db7438dd2013ba410d77332af7128eafa "$exact" | sha256sum -c -
tmp="$(mktemp -d)"
trap 'rm -rf -- "$tmp"' EXIT
cd "$tmp"
src=android-autonoma/app/src/main/java/org/luna/autonoma/BundledGguf.java
mkdir -p baseline candidate/"$(dirname "$src")"
cp "$exact" baseline/BundledGguf.java
cp "$exact" "candidate/$src"
(cd candidate && patch --batch --fuzz=0 -p1 < "$qa/bundled-gguf-integrity.patch")
cp "candidate/$src" candidate/BundledGguf.java
printf '%s  %s\n' f1d3c229f034b157c26da6c6c701f2adff1f240ebf2d10cf27a708237a2076da candidate/BundledGguf.java | sha256sum -c -
for mode in baseline candidate; do
 mkdir -p "classes-$mode"
 java -m jdk.compiler/com.sun.tools.javac.Main -source 17 -target 17 -encoding UTF-8 -d "classes-$mode" $(find "$qa/stubs" -name '*.java') "$mode/BundledGguf.java" "$qa/ExactCacheProbe.java"
 java -cp "classes-$mode" org.luna.autonoma.ExactCacheProbe "$mode"
done
python3 - <<'PY2'
from pathlib import Path
import hashlib
data=bytes((i*37+11)%256 for i in range(131072))
pin=hashlib.sha256(data).hexdigest()
assert pin=="2809cb8a646aa7d5821261d1b4d00faf3e9da95d268074682785562157ce9b9e"
for mode in ["baseline","candidate"]:
 p=Path(mode)/"BundledGguf.java"
 exact=p.read_bytes()
 a=b"491400032L"; b=b"74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db"
 assert exact.count(a)==exact.count(b)==1
 synthetic=exact.replace(a,b"131072L").replace(b,pin.encode())
 assert synthetic.replace(b"131072L",a).replace(pin.encode(),b)==exact
 p.write_bytes(synthetic)
PY2
for mode in baseline candidate; do
 mkdir -p "classes-fixture-$mode"
 java -m jdk.compiler/com.sun.tools.javac.Main -source 17 -target 17 -encoding UTF-8 -d "classes-fixture-$mode" $(find "$qa/stubs" -name '*.java') "$mode/BundledGguf.java" "$qa/SyntheticCopyProbe.java"
 java -cp "classes-fixture-$mode" org.luna.autonoma.SyntheticCopyProbe "$mode"
done
