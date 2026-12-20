#!/usr/bin/env python3
"""Use the verified alternate model in a disposable Android CI checkout only."""
import hashlib
import pathlib
import sys

OLD = "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db"
NEW = "ec691a95ea176bfd9a7839f3347bb5fece084a4665813f6db199ea58ffb53945"
OLD_NAME = "qwen2.5-0.5b-instruct-q4_k_m.gguf"
NEW_NAME = "qwen3-0.6b-q4_k_m-ec691a95.gguf"


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"Unexpected disposable-build anchor: {old}")
    return text.replace(old, new)


def prepare(root, file, license_path, displaced):
    if displaced.exists():
        raise ValueError("Fixture target already exists")
    size = file.stat().st_size
    with file.open("rb") as model:
        if model.read(4) != b"GGUF" or not 390_000_000 <= size <= 400_000_000:
            raise ValueError("Unexpected GGUF header or size")
        model.seek(0)
        if hashlib.file_digest(model, "sha256").hexdigest() != NEW:
            raise ValueError("Qwen3 digest mismatch")
    license_text = license_path.read_text(encoding="utf-8")
    if len(license_text) > 20_000 or "Apache License" not in license_text or "Version 2.0" not in license_text:
        raise ValueError("Missing upstream Apache license text")
    files = {
        root / "android-autonoma/app/src/main/java/org/luna/autonoma/BundledGguf.java": [
            (OLD, NEW), (OLD_NAME, NEW_NAME), ("491400032L", f"{size}L"),
            ("qwen2.5-q4_k_m-74a4da8c.gguf", NEW_NAME), ("Qwen2.5 0.5B", "Qwen3 0.6B"),
        ],
        root / "android-autonoma/app/src/main/cpp/luna_gguf.cpp": [
            ("const std::string prompt = wrap_qwen(user_text);",
             'const std::string prompt = wrap_qwen(user_text) + "<think>\\n\\n</think>\\n\\n";'),
        ],
        root / "android-cognitive-asset-qa/apk_zip_slice.py": [(OLD, NEW), (OLD_NAME, NEW_NAME),
                                                          ("491400032", str(size))],
    }
    prepared = {}
    for path, replacements in files.items():
        text = path.read_text(encoding="utf-8")
        if path.name == "luna_gguf.cpp":
            # The packaged descriptor hard-pins byte length separately from
            # BundledGguf and ZIP QA. Keep both native fixture paths pinned.
            anchor = "constexpr long long size = 491400032;"
            if text.count(anchor) != 2:
                raise ValueError("Unexpected pair of native byte-length pins")
            text = text.replace(anchor, f"constexpr long long size = {size};")
        for old, new in replacements:
            text = once(text, old, new)
        prepared[path] = text
    assets = root / "android-autonoma/.luna-cognitive/assets/luna-cognitive"
    displaced.mkdir()
    (assets / OLD_NAME).rename(displaced / OLD_NAME)
    (assets / "LICENSE-Qwen.txt").rename(displaced / "LICENSE-Qwen.txt")
    file.rename(assets / NEW_NAME)
    license_path.rename(assets / "LICENSE-Qwen.txt")
    for path, result in prepared.items():
        path.write_text(result, encoding="utf-8")
    print(f"LUNA_DISPOSABLE_MODEL=qwen3-0.6b-q4_k_m bytes={size} sha256={NEW}")


if __name__ == "__main__":
    prepare(*(pathlib.Path(x) for x in sys.argv[1:]))
