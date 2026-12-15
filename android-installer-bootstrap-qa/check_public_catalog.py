"""Read-only check of the exact production v3 release public bytes, never signs."""
import base64
import datetime as dt
import json
from pathlib import Path
import re
import subprocess
import sys
import time

EXACT_ROWS = {
    "installer": ("org.luna.installer", 4, "1.1.2", "luna-installer-v1.1.2", "LUNA-Installer.apk"),
    "files": ("org.luna.files", 1, "1.0.0", "luna-files-v1.0.0", "LUNA-Files.apk"),
    "control": ("org.luna.control", 1, "1.0.0", "luna-control-v1.0.0", "LUNA-Control.apk"),
}
KEYS = ("packageName", "versionCode", "versionName", "tag", "asset")


def verify(public, signature, content):
    return subprocess.run(
        ("openssl", "dgst", "-sha256", "-verify", str(public), "-signature", str(signature), str(content)),
        check=False, capture_output=True, timeout=10,
    ).returncode == 0


def main(p):
    lines = (p/"config.smali").read_text().splitlines()
    fields = [line.strip() for line in lines if line.lstrip().startswith(".field ") and
              " MANIFEST_SPKI:Ljava/lang/String;" in line]
    if len(fields)!=1:
        raise SystemExit("Expected one compiled MANIFEST_SPKI in the verified APK")
    match=re.search(r' MANIFEST_SPKI:Ljava/lang/String;\s*=\s*"([A-Za-z0-9+/=]{200,3000})"\s*$',fields[0])
    if not match:
        raise SystemExit("Shipped MANIFEST_SPKI not recovered from the compiled field")
    (p/"pin.der").write_bytes(base64.b64decode(match[1],validate=True))
    subprocess.run(("openssl","rsa","-pubin","-inform","DER","-in",str(p/"pin.der"),"-pubout",
                    "-out",str(p/"pin.pem")),check=True,capture_output=True,timeout=10)
    public, signature, content = p/"pin.pem", p/"feed.sig", p/"feed.json"
    if not verify(public,signature,content):
        raise SystemExit("Live v3 signature failed against the key packaged in Installer 1.1.2")
    altered=p/"modified-control.json"
    altered.write_bytes(content.read_bytes()+b" ")
    if verify(public,signature,altered):
        raise SystemExit("Modified bytes were accepted")
    feed=json.loads(content.read_bytes())
    if set(feed)!={"schema","issuedAt","expiresAt","entries"} or feed["schema"]!=3:
        raise SystemExit("Unexpected catalog schema")
    issued, expires, now=feed["issuedAt"],feed["expiresAt"],int(time.time())
    window=31*24*3600
    if not (type(issued) is type(expires) is int and now-window<=issued<=now+300 and now<expires<=issued+window):
        raise SystemExit("Catalog exceeds the trusted v3 date window or has expired")
    observed={}
    for row in feed["entries"]:
        ident=row["id"]
        if ident in observed or not re.fullmatch(r"[a-f0-9]{64}",row["apkSha256"]) or not 1<=row["apkSize"]<=96*1024*1024:
            raise SystemExit("Duplicate application or invalid release metadata")
        observed[ident]=tuple(row[k] for k in KEYS)
    if observed!=EXACT_ROWS:
        raise SystemExit("Unexpected production companion catalog entries")
    stamp=dt.datetime.fromtimestamp(expires,dt.timezone.utc).isoformat()
    print(f"luna_live_v3_with_shipped_trust=PASS expires_utc={stamp} entries={','.join(sorted(observed))}")


if __name__=="__main__":
    main(Path(sys.argv[1]))
