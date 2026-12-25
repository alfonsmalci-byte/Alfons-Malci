"""Cross-version QA with actual .43 MemoriaChat and serializer, isolated synthetic data."""
from pathlib import Path
import tempfile,subprocess,sys,json,os
root=Path(__file__).parent
sys.path.insert(0,str(root/"quietQA"))
import telegram_luna as tl
import luna_historial_guard as guard
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/"memoria_telegram.json"
    m=tl.MemoriaChat(p)
    for i in range(10):
        assert m.agregar(42,f"Planta {i}","Respuesta",owner_text=True)
    reserve=p.with_name(guard.RESERVE_NAME)
    reserve_before=reserve.read_bytes()
    old_script="""import sys,json
from pathlib import Path
import telegram_luna as tl
p=Path(sys.argv[1]);m=tl.MemoriaChat(p)
assert len(m.obtener(42))==20
assert all(set(row)=={'role','content'} for row in m.obtener(42))
m.agregar(42,'Planta de la version anterior','Respuesta anterior')
assert len(m.obtener(42))==16
assert all(set(row)=={'role','content'} for row in m.obtener(42))
print('ACTUAL_43_ROLLING_NO_NEW_FIELDS')
"""
    r=subprocess.run([sys.executable,"-c",old_script,str(p)],cwd=root/"exact43",capture_output=True,text=True,timeout=15,check=True)
    print(r.stdout)
    assert reserve.read_bytes()==reserve_before
    try:guard.evidence_rows(p,42)
    except guard.HistorialError:pass
    else:raise AssertionError("divergent evidence presented")
    assert tl.MemoriaChat(p).agregar(42,"Planta tras recuperar","Respuesta nueva",owner_text=True)
    rows=guard.evidence_rows(p,42)
    assert [r["content"] for r in rows]==[f"Planta {i}" for i in range(10)]+["Planta tras recuperar"]
    primary=json.loads(p.read_bytes())["42"]
    assert len(primary)==24 and primary[-4]["content"]=="Planta de la version anterior"
    assert all(set(r)=={"role","content"} for r in primary)
    assert reserve.stat().st_mode & 0o777==0o600
    print("ACTUAL_43_24_ROWS_PRESERVED_11_DIRECT_TAGS_LEGACY_UNKNOWN")
