#!/usr/bin/env python3
"""Package one already-signed update; no keys, scripts, installers or upload."""
import argparse
import hashlib
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import tempfile
import zipfile

APK_LIMIT=30*1024*1024
PAYLOAD_LIMIT=160*1024*1024
ZIP_LIMIT=20*1024*1024
API="35"


def command(tool,*args):
    return subprocess.run((str(tool),*map(str,args)),check=True,capture_output=True,
                          text=True,timeout=60).stdout


def apk_bytes(path):
    if not path.is_file() or not 1_000 <= path.stat().st_size <= APK_LIMIT:
        raise ValueError("Tamaño de APK no admitido.")
    with path.open("rb") as stream:
        out=stream.read(APK_LIMIT+1)
    if not 1_000 <= len(out) <= APK_LIMIT:
        raise ValueError("Tamaño de APK no admitido.")
    return out


def manifest(path,aapt):
    data=command(aapt,"dump","badging",path)
    match=re.search(r"^package: name='org\.luna\.autonoma' versionCode='([1-9][0-9]{0,8})' "
                    r"versionName='([0-9]+\.[0-9]+(?:\.[0-9]+)?)'",data,re.M)
    abi=re.search(r"^native-code:\s+(.*)$",data,re.M)
    if not match or not re.search(r"^sdkVersion:'35'$",data,re.M) or not abi or "'arm64-v8a'" not in abi[1].split():
        raise ValueError("Paquete, versión, Android 15 o ABI ARM64 inesperado.")
    return int(match[1]),match[2]


def signer(path,apksigner):
    report=command(apksigner,"verify","--verbose","--print-certs","--min-sdk-version",API,
                   "--max-sdk-version",API,path)
    certs=re.findall(r"^Signer #[0-9]+ certificate SHA-256 digest: ([0-9a-f]{64})$",report,re.M|re.I)
    scheme=re.search(r"^Verified using v(?:2|3|3\.1) scheme .*: true$",report,re.M)
    if len(certs)!=1 or not scheme or not re.search(r"^Number of signers: 1$",report,re.M):
        raise ValueError("El APK no tiene exactamente un certificado válido para Android 15.")
    return certs[0].lower()


def payload(path):
    """Compare every packaged entry, excluding only the APK signing block (not ZIP members)."""
    fingerprints={}
    total=0
    with zipfile.ZipFile(path) as archive:
        for entry in archive.infolist():
            name=entry.orig_filename
            mode=entry.external_attr >> 16
            total+=entry.file_size
            if (not name or name!=entry.filename or name in fingerprints or "\\" in name
                    or any(p in {"", ".", ".."} for p in name.rstrip("/").split("/"))
                    or PurePosixPath(name).is_absolute() or ":" in name or stat.S_ISLNK(mode)
                    or total>PAYLOAD_LIMIT or len(fingerprints)>=16384
                    or entry.flag_bits & 1):
                raise ValueError("Entradas de APK inválidas o fuera de límite.")
            digest=hashlib.sha256()
            with archive.open(entry) as stream:
                for block in iter(lambda:stream.read(1<<16),b""):
                    digest.update(block)
            fingerprints[name]=(entry.file_size,entry.compress_type,digest.digest())
    if not {"AndroidManifest.xml","classes.dex"} <= fingerprints.keys():
        raise ValueError("Faltan los archivos principales del APK.")
    return fingerprints


def pack(reviewed,expected_sha,signed,baseline_cert,baseline_code,out,tools):
    if not (re.fullmatch("[0-9a-f]{64}",expected_sha)
            and re.fullmatch("[0-9a-f]{64}",baseline_cert) and 1<=baseline_code<=999_999_999):
        raise ValueError("Indica la huella, firma y versión comprobadas por separado.")
    if out.name!="Luna-App.zip" or out.exists() or out.is_symlink():
        raise ValueError("La salida debe ser un Luna-App.zip que aún no exista.")
    # Verify private copies so the bytes examined are exactly the bytes packaged.
    unsigned_data=apk_bytes(reviewed)
    signed_data=apk_bytes(signed)
    if hashlib.sha256(unsigned_data).hexdigest()!=expected_sha:
        raise ValueError("El APK de referencia no coincide con la compilación revisada.")
    with tempfile.TemporaryDirectory(prefix=".luna-final-",dir=out.resolve().parent) as work:
        work=Path(work)
        reviewed=work/"reviewed.apk"; reviewed.write_bytes(unsigned_data)
        verified=work/"verified.apk"; verified.write_bytes(signed_data)
        code,version=manifest(verified,tools/"aapt")
        if code<=baseline_code or manifest(reviewed,tools/"aapt")!=(code,version):
            raise ValueError("La versión no es superior a la instalada o no coincide con la revisada.")
        if signer(verified,tools/"apksigner")!=baseline_cert:
            raise ValueError("El certificado no coincide con el de la Luna instalada.")
        command(tools/"zipalign","-c","-P","16","4",verified)
        if payload(verified)!=payload(reviewed):
            raise ValueError("El contenido firmado no coincide con la compilación revisada.")
        name=f"Luna-{version}.apk"
        candidate=work/"bundle.zip"
        entry=zipfile.ZipInfo(name)
        entry.compress_type=zipfile.ZIP_DEFLATED
        entry.external_attr=0o100644<<16
        with zipfile.ZipFile(candidate,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
            z.writestr(entry,signed_data)
        if candidate.stat().st_size>=ZIP_LIMIT:
            raise ValueError("El ZIP supera 20 MiB.")
        with zipfile.ZipFile(candidate) as z:
            if z.namelist()!=[name] or z.testzip() is not None or z.read(name)!=signed_data:
                raise ValueError("El ZIP no contiene exactamente un APK firmado verificado.")
        with candidate.open("rb") as stream:
            zip_sha=hashlib.file_digest(stream,"sha256").hexdigest()
        os.link(candidate,out)
    return code,version,hashlib.sha256(signed_data).hexdigest(),zip_sha


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reviewed",type=Path,required=True)
    parser.add_argument("--reviewed-sha256",required=True)
    parser.add_argument("--signed",type=Path,required=True)
    parser.add_argument("--installed-signer-sha256",required=True)
    parser.add_argument("--installed-version-code",type=int,required=True)
    parser.add_argument("--build-tools",type=Path,required=True)
    parser.add_argument("--zip",type=Path,required=True)
    args=parser.parse_args()
    try:
        # Locate executables by explicit directory (no PATH fallback).
        code,version,apk_sha,zip_sha=pack(args.reviewed,args.reviewed_sha256.lower(),args.signed,
            args.installed_signer_sha256.lower(),args.installed_version_code,args.zip,
            args.build_tools.resolve(strict=True))
    except (OSError,ValueError,RuntimeError,zipfile.BadZipFile,subprocess.SubprocessError) as err:
        parser.exit(1,f"No se creó el ZIP: {err}\n")
    print(f"Luna {version} ({code}): ZIP verificado, un APK firmado. SHA-256 del APK: {apk_sha}.")
    print(f"SHA-256 del ZIP: {zip_sha}.")


if __name__=="__main__":
    main()
