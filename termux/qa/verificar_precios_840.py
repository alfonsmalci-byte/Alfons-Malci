#!/usr/bin/env python3
"""Offline integration audit for signed-off source snapshot 8.0.40, not an update."""
import argparse
import hashlib
from pathlib import Path
import socket
import tempfile

def deny(*args, **kwargs):
    raise AssertionError("This audit permits no network")
class DeniedSocket(socket.socket):
    __init__ = deny
socket.socket = DeniedSocket
socket.create_connection = deny
socket.getaddrinfo = deny

from luna_integracion import Integracion
from memoria_avanzada_luna import Recuerdos

REQUEST = "Tengo 50 euros y compro 7 unidades al precio de mi memoria: Precio pan"
CASES = (
    ("importe sin moneda", "8", REQUEST, ("no contiene un precio inequívoco",)),
    ("miles ambiguos en memoria", "1.200 euros", REQUEST, ("Importe ambiguo",)),
    ("euros explícitos", "8 EUR", REQUEST, ("Faltan 6 €", "= 56 €")),
    ("precio en USD", "8 USD", REQUEST, ("no contiene un precio inequívoco",)),
    ("dos ofertas en memoria", "8 EUR o 9 EUR", REQUEST, ("no contiene un precio inequívoco",)),
    ("euros antes del número", "€2,35", REQUEST, ("= 16.45 €",)),
    ("decimales válidos", "", "Tengo 10 euros y compro 3 unidades a 2,35 euros", ("= 7.05 €",)),
    ("miles ambiguos en presupuesto", "", "Tengo 1.200 euros y compro 3 unidades a 8 euros", ("Importe ambiguo",)),
    ("miles ambiguos en comparación", "", "compara 6 unidades por 1.200 euros con 10 unidades por 14 euros", ("Importe ambiguo",)),
    ("miles y decimales mixtos", "", "Tengo 1.200,50 euros y compro 3 unidades a 8 euros", ("Importe ambiguo",)),
    ("cálculo no monetario", "", "calcula 25 * 18 y luego suma 1", ("451",)),
)
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--baseline", action="store_true")
    args=parser.parse_args()
    sha=hashlib.sha256(Path(__file__).with_name("luna_resolver.py").read_bytes()).hexdigest()
    is_baseline=sha=="f47f932894cfce8d67b147f2ff7e736b3ade5971098a003d3b1c27c4e3b8d0e2"
    assert is_baseline==args.baseline
    failed=[]
    for label, saved, request, wants in CASES:
        with tempfile.TemporaryDirectory(prefix="luna-precio-sintetico-") as root:
            if saved:
                Recuerdos(Path(root)/"recuerdos_luna.json").aprender("Precio pan",saved)
            actual=Integracion(root).natural(request)
            passed = all(w in (actual or "") for w in wants)
            if not passed: failed.append(label)
            print(label, "PASS" if passed else "FAIL", repr(actual))
    expected = {"importe sin moneda", "miles ambiguos en memoria", "euros antes del número",
                "miles ambiguos en presupuesto", "miles ambiguos en comparación", "miles y decimales mixtos"}
    assert set(failed)==(expected if args.baseline else set()), failed
    print("luna_termux_840_price_baseline_reproduced=PASS" if args.baseline else "luna_termux_840_price_real_router=PASS")

if __name__ == "__main__":
    main()
