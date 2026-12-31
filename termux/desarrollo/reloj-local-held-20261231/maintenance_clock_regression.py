"""Real maintenance verification and restoration using disposable public source."""
import ast, hashlib, json, pathlib, re, shutil, subprocess, sys, tempfile
from unittest.mock import Mock
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    src=pathlib.Path(sys.argv[1]).resolve(strict=True)
    expected=json.loads(pathlib.Path(sys.argv[2]).read_text())
    expected["luna_auditoria_capacidades.py"]="53977f75dc84b670933bdc5450dd2aa2d5534a8ca03bfb9f20b1adbf80f8308b"
    expected["test_telegram_luna.py"]="75fa98437623c4db925ec4bc2338af63d836b40ea7d98e93778c107be7f2b65a"
    def verify(root):
        assert len(expected)==206
        assert {p.name:sha(p) for p in root.glob("*.py")}==expected
    verify(src)
    sys.path.insert(0,str(src))
    from automejora_luna import SistemaAutomejora
    records=[]
    def execute(args,**kw):
        result=subprocess.run(args,**kw)
        if any("unittest.defaultTestLoader.discover" in x for x in args):
            logs=(result.stderr or "")+(result.stdout or "")
            count=re.search(r"Ran (\d+) tests?",logs)
            records.append((result.returncode,logs))
            print("MAINTENANCE_SUITE",result.returncode,count.group(1) if count else "unknown",flush=True)
            if result.returncode: print(logs[-3500:],flush=True)
        return result
    with tempfile.TemporaryDirectory(prefix="clock-maintenance-") as tmp:
        base=pathlib.Path(tmp); root=base/"installation"; root.mkdir()
        for name in expected: shutil.copy2(src/name,root/name)
        data={".env":b"NOTE=fixture\n","memoria_telegram.json":b'{"fixture":true}\n'}
        for name,raw in data.items(): (root/name).write_bytes(raw)
        system=SistemaAutomejora(root,prefix=base/"prefix",python=sys.executable,ejecutor=execute,notificador=Mock())
        ok,detail=system.sellar_version_buena(); assert ok,detail
        print("CLOCK_BASELINE_SEALED",detail,flush=True)
        target=root/"telegram_luna.py"; source=target.read_text()
        node=next(n for n in ast.walk(ast.parse(source)) if isinstance(n,ast.FunctionDef) and n.name=="_reloj_local_responder")
        first=node.body[0]; lines=source.splitlines(keepends=True)
        lines.insert(first.lineno-1," "*first.col_offset+'return "No sé la hora."\n')
        target.write_text("".join(lines))
        ok,detail=system.verificar_directorio(root); assert not ok,detail
        assert records[-1][0]!=0 and "test_reloj_local_real_incluido_en_auditoria" in records[-1][1],detail
        print("CLOCK_REGRESSION_REJECTED",flush=True)
        ok,detail=system.restaurar_codigo(); assert ok,detail
        verify(root); verify(src)
        for name,raw in data.items(): assert (root/name).read_bytes()==raw
        assert len(records)>=4 and records[0][0]==0 and all(x[0]==0 for x in records[2:]),records[-1][0]
        print("CLOCK_REAL_RESTORE_CODE206_AND_PRIVATE_FIXTURE_PASS",flush=True)
if __name__=="__main__": main()
