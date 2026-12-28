#!/usr/bin/env python3
"""Optional PDF dependency metadata only; no import, install or PDF claim."""
import importlib.machinery
import importlib.metadata
import re,sys
from pathlib import Path
def probe():
    if not sys.flags.isolated or not sys.dont_write_bytecode:
        return {"PYPDF":"NO_COMPROBADO","PDF":"CAPACIDAD_NO_REVALIDADA"}
    # Metadata from interpreter search paths only, no live Luna root and no
    # import pypdf (which can execute package initializer).
    paths=[p for p in sys.path if p and Path(p).is_absolute()]
    try:
        spec=importlib.machinery.PathFinder.find_spec("pypdf",paths)
        if spec is None:return {"PYPDF":"OPCIONAL_AUSENTE","PDF":"CAPACIDAD_NO_REVALIDADA"}
        version=importlib.metadata.version("pypdf")
        if not isinstance(version,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.+!_-]{0,40}",version):
            return {"PYPDF":"METADATOS_NO_COMPROBADOS","PDF":"CAPACIDAD_NO_REVALIDADA"}
        return {"PYPDF":"METADATOS_PRESENTES","VERSION":version,"PDF":"CAPACIDAD_NO_REVALIDADA"}
    except (OSError,ValueError,TypeError,ImportError):
        return {"PYPDF":"METADATOS_NO_COMPROBADOS","PDF":"CAPACIDAD_NO_REVALIDADA"}
if __name__=="__main__":
    print("QA_LIBRARY_ONLY_NO_INSTALLER");raise SystemExit(2)
