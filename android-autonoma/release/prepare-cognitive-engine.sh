#!/usr/bin/env bash
# Build-time provisioning only. No account keys, downloads at runtime, or moving refs.
set -euo pipefail
out=$(cd -- "$(dirname -- "$0")/.." && pwd)/.luna-cognitive
llama=1579b02545274244eb159d204218d8dfab37baf0
modelrev=9217f5db79a29953eb74d5343926648285ec7e67
repo=https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/"$modelrev"
name=qwen2.5-0.5b-instruct-q4_k_m.gguf
mkdir -p "$out/assets/luna-cognitive"
work=$(mktemp -d "$out/.fetch.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
fetch() {
  local url=$1 file=$2 limit=$3 sha=$4 stage="$work/download"
  if [[ -f $file ]] && printf '%s  %s\n' "$sha" "$file" | sha256sum -c --status -; then return; fi
  curl -q --proto '=https' --proto-redir '=https' -fLSs --retry 2 --retry-max-time 250 \
    --connect-timeout 15 --max-time 240 --max-filesize "$limit" "$url" -o "$stage"
  printf '%s  %s\n' "$sha" "$stage" | sha256sum -c --status -
  mv -- "$stage" "$file"
}
fetch "https://codeload.github.com/ggml-org/llama.cpp/tar.gz/$llama" "$out/llama.tar.gz" 50000000 \
  4dbb399c78926173db017bf6305c2293193d6701def327ecb886790ec8016862
fetch "$repo/$name" "$out/assets/luna-cognitive/$name" 491400032 \
  74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db
test "$(wc -c <"$out/assets/luna-cognitive/$name")" -eq 491400032
fetch "$repo/LICENSE" "$out/assets/luna-cognitive/LICENSE-Qwen.txt" 20000 \
  832dd9e00a68dd83b3c3fb9f5588dad7dcf337a0db50f7d9483f310cd292e92e
mkdir "$work/llama"
tar -xzf "$out/llama.tar.gz" --strip-components=1 --no-same-owner --no-same-permissions -C "$work/llama"
printf '%s  %s\n' 94f29bbed6a22c35b992c5c6ebf0e7c92f13b836b90f36f461c9cf2f0f1d010d "$work/llama/LICENSE" | sha256sum -c --status -
cp -- "$work/llama/LICENSE" "$out/assets/luna-cognitive/LICENSE-llama.cpp.txt"
# Replace only the dedicated generated source folder, never tracked project/user files.
if [[ -e "$out/llama" ]]; then mv -- "$out/llama" "$work/prior-llama"; fi
mv -- "$work/llama" "$out/llama"
printf 'GGUF y fuentes fijadas: 491400032 bytes, SHA-256 verificado.\n'
