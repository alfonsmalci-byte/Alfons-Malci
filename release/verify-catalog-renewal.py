#!/usr/bin/env python3
"""Verify a v3 continuity-only renewal. No APK, signing, network, or publication."""
import argparse
import base64
from datetime import datetime, timezone
import hashlib
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import subprocess
import sys
import time

spec = spec_from_file_location("catalog_transition", Path(__file__).with_name("verify-catalog-transition.py"))
gate = module_from_spec(spec)
spec.loader.exec_module(gate)


def verify(old, new, key, now):
    old_rows, old_issued = gate.decode(old, key, 3, gate.IDS, now, require_live=False)
    new_rows, new_issued = gate.decode(new, key, 3, gate.IDS, now)
    # Both bodies already parsed and authenticated from the in-memory snapshot.
    old_expiry = json.loads(old[0])["expiresAt"]
    new_expiry = json.loads(new[0])["expiresAt"]
    gate.demand(new_issued > old_issued and new_expiry > old_expiry,
                "Renewal must advance both issuance and expiry")
    # JSON serialization preserves type differences that dict equality ignores
    # (1 vs 1.0, False vs 0). Preserve list order and all field values.
    def normalized(rows):
        return json.dumps(list(rows.values()), sort_keys=True, separators=(",", ":"), allow_nan=False)
    gate.demand(normalized(old_rows) == normalized(new_rows),
                "Renewal must preserve all three app rows, types and order")
    return new_expiry


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archived-v3", nargs=2, type=Path, required=True, metavar=("JSON", "SIG"))
    parser.add_argument("--renewed-v3", nargs=2, type=Path, required=True, metavar=("JSON", "SIG"))
    args = parser.parse_args()
    try:
        archived = gate.read_pair(args.archived_v3)
        new = gate.read_pair(args.renewed_v3)
        gate.demand(tuple(hashlib.sha256(blob).hexdigest() for blob in archived)
                    == (gate.OLD_INDEX, gate.OLD_SIGNATURE), "Expected archived public v3 baseline")
        key = base64.b64decode(gate.PUBLIC, validate=True)
        expiry = verify(archived, new, key, int(time.time()))
    except (ValueError, OSError, subprocess.SubprocessError) as err:
        print("Catalog renewal refused: " + str(err), file=sys.stderr)
        return 1
    print("luna_v3_local_renewal=PASS unchanged=files,installer,control expires=" +
          datetime.fromtimestamp(expiry, timezone.utc).isoformat() +
          " (not published or verified live)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
