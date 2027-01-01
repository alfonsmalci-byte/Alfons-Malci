#!/usr/bin/env python3
"""Read-only evidence about the public v1–v3 fallback and expiry; no GitHub writes."""
import argparse
import base64
from datetime import datetime, timezone
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import subprocess
import sys
import time

spec = spec_from_file_location("catalog_transition", Path(__file__).with_name("verify-catalog-transition.py"))
gate = module_from_spec(spec)
spec.loader.exec_module(gate)
SCHEMAS = {1: {"installer"}, 2: {"installer", "files"}, 3: {"installer", "files", "control"}}


def audit(directory, now):
    root = base64.b64decode(gate.PUBLIC, validate=True)
    by_version = {}
    expiry = {}
    snapshots = {}
    for version, ids in SCHEMAS.items():
        pair = gate.read_pair([directory / f"v{version}.json", directory / f"v{version}.sig"])
        rows, _ = gate.decode(pair, root, version, ids, now)
        body = gate.authenticate(pair, root)
        for row in rows.values():
            gate.demand(type(row["apkSize"]) is int and 0 < row["apkSize"] <= gate.SMALL,
                        "Public legacy APK size outside client bound")
        by_version[version] = rows
        expiry[version] = body["expiresAt"]
        snapshots[version] = pair
    gate.demand(by_version[2]["files"] == by_version[3]["files"] and
                by_version[2]["installer"] == by_version[3]["installer"],
                "v2/v3 app records differ; re-review fallback rather than assuming coverage")
    for a, b in ((2, 3), (3, 2)):
        try:
            gate.authenticate((snapshots[a][0], snapshots[b][1]), root)
        except ValueError as err:
            if "signature" not in str(err):
                raise
        else:
            raise ValueError(f"Unexpected acceptance for public v{a} JSON with v{b} signature")
    for version, rows in by_version.items():
        utc = datetime.fromtimestamp(expiry[version], timezone.utc).isoformat()
        print(f"v{version} entries={','.join(sorted(rows))} installer_code={rows['installer']['versionCode']} expires={utc}")
    print("mixed_public_pairs=rejected")
    lost = set(by_version[3]) - set(by_version[2])
    gain = by_version[2]["installer"]["versionCode"] > by_version[3]["installer"]["versionCode"]
    print(f"v3_missing_v2_fallback=no_{','.join(sorted(lost))} new_installer={str(gain).lower()}")
    print(f"v2_extension_after_v3_seconds={expiry[2] - expiry[3]}")
    if now < expiry[3] and expiry[2] < expiry[3]:
        print("v3_expired=no_later_legacy_pair_observed" if max(expiry.values()) == expiry[3] else
              "v3_expired=requires_review")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Local v1.json/v1.sig through v3.json/v3.sig")
    args = parser.parse_args()
    try:
        audit(args.directory, int(time.time()))
    except (OSError, ValueError, subprocess.SubprocessError) as err:
        print("Catalog fallback audit refused: " + str(err), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
