#!/usr/bin/env python3
"""Exercise the real .43 repair decision in an offline directory with synthetic data."""
import base64
import hashlib
import io
import os
from pathlib import Path
import socket
import sys
import tarfile
import tempfile
from unittest.mock import patch

SRC = "2769f0af1c51bc2c2afb2ed004d0bcf670c3637387f211a33c4c8f4513e4665d"
MODULE = "8fdf895532621d8c69f56211ee4c89959b68f4886d6c5342f30e2f20a23adddd"
NAME = "memoria_privada.json"
RAW = b'{"revision":2 broken'
OLDER = b'{"revision":1}'
CONFIG = b"QA_SYNTHETIC=true\n"
CANDIDATE = '''
    def _restaurar_memoria(self, nombre: str) -> tuple[bool, str]:
        from luna_recuperacion_datos import _limitado, MAX_JSON
        if nombre not in JSON_PRIVATE_FILES:
            return False, "archivo no autorizado"
        try:
            actual = ruta_segura(self.root, nombre)
            raw = _limitado(actual, MAX_JSON)
            backups = ruta_segura(self.root, str(self.backups.relative_to(self.root)))
        except (OSError, ValueError):
            return False, "no se pudo leer con seguridad el estado actual; no se sustituyó"
        try:
            json.loads(raw)
            return True, "archivo ya válido; no se sustituyó"
        except (UnicodeError, json.JSONDecodeError):
            pass
        for previo in sorted(backups.glob("memoria-*/" + nombre), reverse=True):
            try:
                previo = ruta_segura(self.root, str(previo.relative_to(self.root)))
                origen = _limitado(previo, MAX_JSON)
                json.loads(origen)
            except (OSError, ValueError, UnicodeError):
                continue
            stage = None
            try:
                # The historical source cannot substitute a fresh copy of the active bytes.
                fd, n = tempfile.mkstemp(prefix="corrupto-", suffix="-" + nombre, dir=backups)
                with os.fdopen(fd, "wb") as file:
                    file.write(raw)
                    file.flush()
                    os.fsync(file.fileno())
                if _limitado(Path(n), MAX_JSON) != raw:
                    raise OSError("corrupt backup mismatch")
                folder = os.open(backups, os.O_RDONLY | os.O_DIRECTORY)
                try:
                    os.fsync(folder)
                finally:
                    os.close(folder)
                fd, n = tempfile.mkstemp(prefix=".luna-restore-", dir=actual.parent)
                stage = Path(n)
                with os.fdopen(fd, "wb") as file:
                    file.write(origen)
                    file.flush()
                    os.fsync(file.fileno())
                if _limitado(stage, MAX_JSON) != origen or _limitado(actual, MAX_JSON) != raw:
                    raise OSError("restore or active state changed")
                os.replace(stage, actual)
                return True, "restaurada desde copia válida después de conservar el estado anterior"
            except (OSError, ValueError):
                return False, "no se verificó la copia previa o cambió el estado; reparación pendiente"
            finally:
                if stage is not None:
                    try:
                        stage.unlink(missing_ok=True)
                    except OSError:
                        pass
        return False, "no hay copia histórica válida; no se sustituyó"
'''

def stage(source, root, candidate):
    raw = base64.b64decode(b"".join(source.read_bytes().split()), validate=True)
    assert hashlib.sha256(raw).hexdigest() == SRC
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as t:
        members = t.getmembers()
        assert len(members) == len({m.name for m in members}) == 112
        assert all(m.isfile() and m.name == Path(m.name).name and m.name.endswith(".py") for m in members)
        t.extractall(root, members=members, filter="data")
    f = root / "automejora_luna.py"
    assert hashlib.sha256(f.read_bytes()).hexdigest() == MODULE
    if candidate:
        s = f.read_text(encoding="utf-8")
        a, b = "    def _restaurar_memoria(", "    def _servicio_estado("
        assert s.count(a) == s.count(b) == 1
        s = s[:s.index(a)] + CANDIDATE.strip("\n") + "\n\n" + s[s.index(b):]
        compile(s, "qa-candidate", "exec")
        f.write_text(s, encoding="utf-8")

def no_network(*args, **kwargs):
    raise OSError("offline QA")

def fixture(root):
    import automejora_luna as m
    mdir = root / ".luna_backups" / "automejora" / "memoria-20261219"
    mdir.mkdir(parents=True, mode=0o700)
    history = mdir / NAME
    history.write_bytes(OLDER)
    live = root / NAME
    live.write_bytes(RAW)
    secret = root / ".env"
    secret.write_bytes(CONFIG)
    obj = m.SistemaAutomejora(root)
    findings = [m.Hallazgo("json_corrupto","alto",NAME + ": JSONDecodeError","restaurar_memoria")]
    return obj, findings, live, history, secret

def command(root, candidate):
    sys.path.insert(0, str(root))
    with tempfile.TemporaryDirectory(dir=root) as a, tempfile.TemporaryDirectory(dir=root) as b:
        obj, findings, live, history, secret = fixture(Path(a))
        # Simulate that the filesystem cannot confirm the fresh copy. The old daily copy is valid.
        with patch.object(os, "fsync", side_effect=OSError("cannot commit fresh backup")):
            result, = obj.reparar(findings)
        assert history.read_bytes() == OLDER and secret.read_bytes() == CONFIG
        if candidate:
            assert not result.ok and live.read_bytes() == RAW
            print("QA_REPAIR_PENDING_IF_FRESH_COPY_UNVERIFIED", flush=True)
        else:
            assert result.ok and live.read_bytes() == OLDER
            print("QA_OLD_REPAIR_ACCEPTS_UNSYNCED_BACKUP", flush=True)
        obj, findings, live, history, secret = fixture(Path(b))
        result, = obj.reparar(findings)
        assert result.ok and live.read_bytes() == OLDER and history.read_bytes() == OLDER
        assert secret.read_bytes() == CONFIG
        copies = list(obj.backups.glob("corrupto-*-" + NAME))
        assert len(copies) == 1 and copies[0].read_bytes() == RAW
        print("QA_REPAIR_VALID_HISTORY_AND_EXACT_FRESH_COPY_PASS", flush=True)

if __name__ == "__main__":
    socket.socket.connect = socket.socket.connect_ex = no_network
    socket.create_connection = socket.getaddrinfo = no_network
    archive = Path(sys.argv[1]).resolve(strict=True)
    variant = sys.argv[2]
    assert variant in {"baseline", "candidate"}
    with tempfile.TemporaryDirectory(prefix="luna-fresh-repair-qa-") as lab:
        root = Path(lab)
        stage(archive, root, variant == "candidate")
        command(root, variant == "candidate")
