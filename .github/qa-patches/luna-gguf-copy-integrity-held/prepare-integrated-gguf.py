#!/usr/bin/env python3
"""Offline HELD-QA staging only; never install, sign, build or touch user data."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile

PRIOR_SHA = "0d5d79a1a20940259ce3fbd82600658e0194151c8e6d01efe64b4c818ea0f6f5"
NEXT_SHA = "5c71f4548129509dd30d15da8cdeb756a17d915d8906d40aacdef5f4f9c22c40"
PATCH_SHA = "125b13be6bf0e30fe4e7c52cfaa2e0c44a124001a4b840dc22eb30351f2eda84"
TARGET = "android-autonoma/app/src/main/java/org/luna/autonoma/BundledGguf.java"
SCOPES = ("android-autonoma", "android-cognitive-qa")

def require(condition, message):
    if not condition:
        raise ValueError(message)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def read_pinned(path, pin):
    data = path.read_bytes()
    require(digest(data) == pin, f"Bad SHA256: {path.name}")
    return data

def flatten(m):
    product, qa = m["product_tree"], m["qa_tree"]
    require(len(product) == 62 and len(qa) == 118, "Unexpected map size")
    require(not (set(product) & set(qa)), "Overlapping maps")
    files = product | qa
    for name in files:
        p = Path(name)
        require(not p.is_absolute() and ".." not in p.parts and name == p.as_posix()
                and p.parts[0] in SCOPES, "Unexpected indexed path")
    return files

def verify_tree(root, expected):
    found = set()
    for scope in SCOPES:
        folder = root / scope
        require(stat.S_ISDIR(folder.lstat().st_mode), f"Invalid scope: {scope}")
        for current, dirs, names in os.walk(folder, followlinks=False):
            for d in dirs:
                p = Path(current) / d
                require(stat.S_ISDIR(p.lstat().st_mode), "Unsafe directory")
            for n in names:
                p = Path(current) / n
                name = p.relative_to(root).as_posix()
                require(stat.S_ISREG(p.lstat().st_mode), f"Unsafe file: {name}")
                require(name in expected, f"Unmapped file: {name}")
                require(digest(p.read_bytes()) == expected[name], f"Wrong SHA256: {name}")
                found.add(name)
    require(found == set(expected), "Missing indexed files")

def prepare(source, destination, prior_file, next_file, patch_file):
    prior = json.loads(read_pinned(prior_file, PRIOR_SHA))["after"]
    next_doc = json.loads(read_pinned(next_file, NEXT_SHA))
    new = next_doc["after"]
    before, after = flatten(prior), flatten(new)
    patch = read_pinned(patch_file, PATCH_SHA)
    require(set(before) == set(after), "Unexpected inventory change")
    changes = {k: v for k, v in after.items() if before[k] != v}
    require(changes == next_doc["changed_from_prior"] and set(changes) == {TARGET},
            "Unexpected delta")
    require(prior["qa_tree"] == new["qa_tree"], "QA modified")
    require(source.is_dir() and not source.is_symlink(), "Invalid source")
    source = source.resolve()
    destination = destination.absolute()
    parent = destination.parent.resolve(strict=True)
    destination = parent / destination.name
    require(not destination.exists() and not destination.is_symlink()
            and source != parent and source not in parent.parents, "Destination unsafe or exists")
    verify_tree(source, before)
    # Copy only indexed files from an already reconstructed, disposable lab tree.
    with tempfile.TemporaryDirectory(prefix="luna-gguf-stage-", dir=parent) as temp:
        stage = Path(temp) / "candidate"
        stage.mkdir()
        for name in sorted(before):
            out = stage / name
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source / name, out)
            os.chmod(out, stat.S_IMODE((source / name).stat().st_mode) & 0o777)
        verify_tree(stage, before)
        subprocess.run(["patch", "--batch", "--fuzz=0", "-p1"], cwd=stage,
                       input=patch, check=True)
        verify_tree(stage, after)
        verify_tree(source, before)
        # New destination only; never replace the source. Caller owns the private lab parent.
        require(not destination.exists() and not destination.is_symlink(), "Destination appeared")
        stage.rename(destination)
    print("HELD_QA_MAP180_SINGLE_GGUF_DELTA_PASS_NO_BUILD_NO_RELEASE")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("source", "destination", "prior_map", "next_map", "patch"):
        parser.add_argument(arg, type=Path)
    a = parser.parse_args()
    prepare(a.source, a.destination, a.prior_map, a.next_map, a.patch)
