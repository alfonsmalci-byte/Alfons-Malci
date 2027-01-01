#!/usr/bin/env python3
"""Read-only preflight for Installer 1.1.3 and the first large Luna catalog row."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
import time

# Public RSA key compiled in the certificate-verified public Installer 1.1.2.
PUBLIC = "MIIBojANBgkqhkiG9w0BAQEFAAOCAY8AMIIBigKCAYEAvJU54B05TkzSRaQxXlKvMC+FRvDryIsRu4ubAccRn45MF3CN8VcXD9fDci3mpxQ1B18oVMgbK4+cl9MZQNsJk14L2PK7Pp0ciCjL8Nz1dU8e9hO5HgOvirQOcXvpJR3Ih/BaQ6soLtnGNvC0b7GcxyPw+6VDn2cWIhNndi6LkJ75+Wl9TwGmVxPAQSEYx8JetqPW8lFDhVEa2CVkmeK+IYIHQ8vV2DO9RUktDV5gww1iK3wc+V/zxVwsqXGN0FV54sb3JPQB59x85ldhm9sEW5lMjuKyLLcS0IOmSVy9BfQYntXyptWgEogwIHr/8wDISgExwDR2i9OerELyJYB6O1EjCOZu6SGst67MV1RcBFQ9BbAF0Xt8GQT62wx0OsrnwCY3olsle1CYYxGoWrLYAU74XiohDiAXoNcz9Tc632H1NSPRpHrgUX0OPUR1rB2xAD9TWRCeI02BBrDhcoF7JMd0G2QwsufOygC50dnJgEzQgbQmgELsxValt2NV28q9AgMBAAE="
OLD_INDEX = "52b725dcd9adb8fee2db89dc5a7e555b604159e05c7fe0d761ed8d7419006492"
OLD_SIGNATURE = "2c08f04fb1e63ab06e0e8f74cdaafb0e579d5d55551ca77190a3d4d691bb2b1e"
WINDOW = 31 * 86400
SMALL = 96 * 1024**2
LARGE = 512 * 1024**2
ROOT = {"schema", "issuedAt", "expiresAt", "entries"}
ROW = {"id", "title", "packageName", "versionCode", "versionName", "apkSha256", "apkSize", "tag", "asset"}
IDS = {"installer", "files", "control"}
BRIDGE = ("installer", "LUNA Installer", "org.luna.installer", 5, "1.1.3", "LUNA-Installer.apk")
LUNA = ("luna", "Luna Autónoma", "org.luna.autonoma", 6, "1.3.0-cognitive-test", "Luna.apk")
BRIDGE_CERT = "b4583044dc7372b2adfa504ac1ce87b6c03dfa0741628cbeb93a2ae369baf9e0"
LUNA_CERT = "32e93418e0026ebf80b5a80dced3cb7a165d47b91a1e19b4b99f38697ae5bc88"
TAG = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}", re.ASCII)


def demand(ok, reason):
    if not ok:
        raise ValueError(reason)


def small_file(path, limit):
    demand(stat.S_ISREG(path.stat().st_mode), "Expected a regular input file")
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    demand(0 < len(data) <= limit, "Index or signature outside allowed byte size")
    return data


def unique(pairs):
    result = {}
    for key, value in pairs:
        demand(key not in result, "Duplicate JSON member")
        result[key] = value
    return result


def authenticate(pair, public_der):
    body, signature = pair
    with tempfile.TemporaryDirectory(prefix="luna-catalog-verify-") as raw:
        path = Path(raw)
        (path / "index").write_bytes(body)
        (path / "signature").write_bytes(signature)
        (path / "catalog-key.der").write_bytes(public_der)
        result = subprocess.run(
            ["openssl", "dgst", "-sha256", "-keyform", "DER", "-verify", str(path / "catalog-key.der"),
             "-signature", str(path / "signature"), str(path / "index")],
            capture_output=True, timeout=10,
        )
        demand(result.returncode == 0, "Catalog signature does not match the pinned public key")
    return json.loads(body.decode("utf-8"), object_pairs_hook=unique)


def decode(pair, public_der, schema, ids, now, require_live=True):
    root = authenticate(pair, public_der)
    demand(type(root) is dict and root.keys() == ROOT and type(root["schema"]) is int
           and root["schema"] == schema, "Unexpected catalog schema")
    issued, expires = root["issuedAt"], root["expiresAt"]
    demand(type(issued) is type(expires) is int and issued < expires <= issued + WINDOW,
           "Invalid signed lifetime")
    if require_live:
        demand(now - WINDOW <= issued <= now + 300 and now < expires, "Catalog outside its valid window")
    demand(type(root["entries"]) is list and len(root["entries"]) == len(ids), "Missing or extraneous app")
    rows = {}
    for row in root["entries"]:
        demand(type(row) is dict and row.keys() == ROW and type(row["id"]) is str, "Invalid catalog row")
        ident = row["id"]
        demand(ident in ids and ident not in rows, "Duplicate or unexpected app")
        rows[ident] = row
    return rows, issued


def row_matches(row, identity, size, digest):
    ident, title, package, code, version, asset = identity
    return (row["id"] == ident and row["title"] == title and row["packageName"] == package
            and type(row["versionCode"]) is int and row["versionCode"] == code
            and row["versionName"] == version and row["asset"] == asset
            and type(row["tag"]) is str and TAG.fullmatch(row["tag"])
            and type(row["apkSize"]) is int and row["apkSize"] == size
            and row["apkSha256"] == digest)


def plan(old, bridge, v4, public_der, now, bridge_measurement, luna_measurement=None):
    before, old_issued = decode(old, public_der, 3, IDS, now, require_live=False)
    staged, issued = decode(bridge, public_der, 3, IDS, now)
    demand(issued > old_issued, "v3 must be renewed after the archived baseline")
    demand(all(before[x] == staged[x] for x in ("files", "control")), "v3 changed Files or Control")
    size, digest = bridge_measurement
    demand(0 < size <= SMALL and row_matches(staged["installer"], BRIDGE, size, digest),
           "v3 does not reference the measured same-identity Installer 1.1.3")
    demand(staged["installer"]["tag"] == "luna-installer-v1.1.3", "Unexpected bridge release tag")
    if v4 is None:
        return
    next_rows, next_issued = decode(v4, public_der, 4, IDS | {"luna"}, now)
    demand(next_issued >= issued, "v4 predates the bridge catalog")
    demand(all(next_rows[x] == staged[x] for x in IDS), "v4 changed a companion row")
    size, digest = luna_measurement
    demand(SMALL < size <= LARGE and row_matches(next_rows["luna"], LUNA, size, digest),
           "v4 does not reference the measured original-identity Luna APK")


def measurement(path, tools, identity, cert, minimum_api, cap):
    demand(stat.S_ISREG(path.stat().st_mode), "Expected a regular APK file")
    size = path.stat().st_size
    demand(0 < size <= cap, "APK outside app-specific size cap")
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    app = subprocess.run([str(tools / "aapt"), "dump", "badging", str(path)],
                         check=True, capture_output=True, text=True, timeout=90).stdout.splitlines()
    info = f"package: name='{identity[2]}' versionCode='{identity[3]}' versionName='{identity[4]}'"
    demand(any(x == info or x.startswith(info + " ") for x in app)
           and "targetSdkVersion:'35'" in app
           and not any(x.startswith("application-debuggable") for x in app), "Unexpected APK identity or build flags")
    for api in dict.fromkeys((minimum_api, "35")):
        report = subprocess.run([str(tools / "apksigner"), "verify", "--verbose", "--print-certs",
                                 "--min-sdk-version", api, "--max-sdk-version", api, str(path)],
                                check=True, capture_output=True, text=True, timeout=90).stdout
        demand(re.search(r"^Verified using v[23](?:[.]1)? scheme .*: true$", report, re.M)
               and re.findall(r"^Signer #[0-9]+ certificate SHA-256 digest: ([0-9A-Fa-f]{64})$", report, re.M)
               == [cert], "Unexpected APK signer or signing scheme")
    with path.open("rb") as stream:
        demand(path.stat().st_size == size and hashlib.file_digest(stream, "sha256").hexdigest() == digest,
               "APK changed while being checked")
    return size, digest


def read_pair(paths):
    return small_file(paths[0], 32 * 1024), small_file(paths[1], 1024)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archived-v3", nargs=2, type=Path, required=True, metavar=("JSON", "SIG"))
    parser.add_argument("--bridge-v3", nargs=2, type=Path, required=True, metavar=("JSON", "SIG"))
    parser.add_argument("--candidate-v4", nargs=2, type=Path, metavar=("JSON", "SIG"))
    parser.add_argument("--tools", type=Path, required=True)
    parser.add_argument("--installer-apk", type=Path, required=True)
    parser.add_argument("--luna-apk", type=Path)
    args = parser.parse_args()
    if bool(args.candidate_v4) != bool(args.luna_apk):
        parser.error("--candidate-v4 and --luna-apk must be supplied together")
    try:
        archived = read_pair(args.archived_v3)
        demand(tuple(hashlib.sha256(blob).hexdigest() for blob in archived) == (OLD_INDEX, OLD_SIGNATURE),
               "Archived v3 is not the pinned published pair")
        bridge = read_pair(args.bridge_v3)
        v4 = read_pair(args.candidate_v4) if args.candidate_v4 else None
        tools = args.tools.resolve(strict=True)
        im = measurement(args.installer_apk.resolve(strict=True), tools, BRIDGE, BRIDGE_CERT, "30", SMALL)
        lm = measurement(args.luna_apk.resolve(strict=True), tools, LUNA, LUNA_CERT, "35", LARGE) if v4 else None
        plan(archived, bridge, v4, base64.b64decode(PUBLIC, validate=True), int(time.time()), im, lm)
    except (ValueError, OSError, subprocess.SubprocessError) as err:
        print("Catalog preflight refused: " + str(err), file=sys.stderr)
        return 1
    print("luna_catalog_local_preflight=PASS stage=" + ("v3+v4" if v4 else "v3") +
          " (no publication, no live order check, no same-payload proof)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
