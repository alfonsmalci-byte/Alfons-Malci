#!/usr/bin/env python3
"""Prepare and test the Android bridge without touching the live Luna service."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import secrets
import tempfile
import urllib.request
import urllib.error

def prepare(source, destination):
    os.umask(0o077)
    source = Path(source)
    destination = Path(destination)
    if destination.exists():
        raise RuntimeError("Destination already exists; preserve the previous candidate")
    destination.mkdir(mode=0o700)
    try:
        data = source.read_bytes()
        compile(data, str(source), "exec")
        target = destination / "puente_luna.py"
        target.write_bytes(data)
        token = secrets.token_urlsafe(48)
        config = destination / ".env.android"
        config.write_text("LUNA_ANDROID_TOKEN=" + token + "\nLUNA_ANDROID_OPENROUTER_FREE=0\nLUNA_ANDROID_SHARE_HISTORY=0\n")
        spec = importlib.util.spec_from_file_location("candidate_bridge", target)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        def forbidden(*args):
            raise AssertionError("Provider must not be called")
        server = module.iniciar_puente(token, forbidden, lambda: True, puerto=0, chat_habilitado=lambda: False)
        try:
            url = "http://127.0.0.1:" + str(server.server_port)
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            def request(path, key=None, body=None):
                headers = {"Authorization": "Bearer " + key} if key else {}
                req = urllib.request.Request(url + path, data=body, headers=headers)
                try:
                    with opener.open(req, timeout=5) as response:
                        return response.status, json.load(response)
                except urllib.error.HTTPError as error:
                    return error.code, json.load(error)
            assert request("/health")[0] == 401
            assert request("/health", token) == (200, {"ready": True, "chat_enabled": False})
            assert request("/chat", token, b'{"message":"test"}')[0] == 503
        finally:
            server.shutdown()
            server.server_close()
        return hashlib.sha256(data).hexdigest()
    except BaseException:
        # Only remove files created by this preparation; never touch live Luna.
        import shutil
        shutil.rmtree(destination)
        raise

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=Path(__file__).with_name("puente_luna.py"))
    parser.add_argument("--destination", type=Path, required=True)
    args = parser.parse_args()
    print("CANDIDATE VERIFIED:", prepare(args.source, args.destination))
    print("Isolated HTTP test only. Live installation and migration not performed.")
