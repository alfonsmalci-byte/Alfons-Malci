"""Strict candidate QA: old maintenance order must fail new tests; corrected source must pass real maintenance suite."""
import hashlib,json,pathlib,re,shutil,subprocess,sys,tempfile
from unittest.mock import Mock
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    root=pathlib.Path(sys.argv[1]).resolve(strict=True)
    expected=json.loads(pathlib.Path(sys.argv[2]).read_text())
    baseline=pathlib.Path(sys.argv[3]).resolve(strict=True)
    expected.update({
        "luna_auditoria_capacidades.py":"53977f75dc84b670933bdc5450dd2aa2d5534a8ca03bfb9f20b1adbf80f8308b",
        "test_telegram_luna.py":"75fa98437623c4db925ec4bc2338af63d836b40ea7d98e93778c107be7f2b65a",
        "automejora_luna.py":"1f889837a20d42dad5e2c800b2a14229023d5935d0e77cbf2c628e4f523f2107",
        "luna_mejora_continua.py":"b0b445d2fb2c425186b44312a5951bb12a4db4d3291c56d5bc59fcb66b0c07ef",
        "test_luna_mejora_839.py":"f6bd2dd560a2d3d111275a8805c651ff88cb71e4c05203e27fdfd313b4f46b62",
        "test_automejora_luna.py":"cf7f6528e9a1721f9b7687d2df6ef315baa2c7f8adcdcb752211ecde5d802cd3"
    })
    def verify():
        assert len(expected)==206
        assert {p.name:sha(p) for p in root.glob("*.py")}==expected
    verify()
    with tempfile.TemporaryDirectory(prefix="old-coordinator-") as tmp:
        old=pathlib.Path(tmp)
        for name in expected:shutil.copy2(root/name,old/name)
        assert sha(baseline)=="def2234809a0d1444950b69be02e199ad9ab609ae0e264d9453ad9ebf21dc16c"
        shutil.copy2(baseline,old/"automejora_luna.py")
        names=["test_codigo_rechazado_no_inicia_integracion_ni_aprendizaje","test_aprendizaje_solo_despues_de_verificar_y_sellado","test_restauracion_no_confirmada_no_admite_resultado_posterior_optimista"]
        tests=["test_automejora_luna.AgentesTests."+n for n in names]
        old_result=subprocess.run([sys.executable,"-B","-m","unittest",*tests],cwd=old,capture_output=True,text=True,timeout=60)
        assert old_result.returncode==1 and "failures=3" in old_result.stderr,old_result.stderr
        print("VERIFIED_LEARNING_OLD_THREE_REGRESSIONS_REPRODUCED",flush=True)
    sys.path.insert(0,str(root))
    from automejora_luna import SistemaAutomejora
    records=[]
    def execute(args,**kw):
        result=subprocess.run(args,**kw)
        if any("unittest.defaultTestLoader.discover" in x for x in args):
            logs=(result.stderr or "")+(result.stdout or "")
            count=re.search(r"Ran (\d+) tests?",logs)
            records.append((result.returncode,int(count.group(1)) if count else -1))
            print("VERIFIED_LEARNING_MAINTENANCE_SUITE",records[-1],flush=True)
            if result.returncode:print(logs[-4500:],flush=True)
        return result
    with tempfile.TemporaryDirectory(prefix="coordinator-qa-") as tmp:
        system=SistemaAutomejora(root,prefix=pathlib.Path(tmp),python=sys.executable,ejecutor=execute,notificador=Mock())
        ok,detail=system.verificar_directorio(root);assert ok,detail
        assert records==[(0,1299)],records
    verify()
    print("VERIFIED_LEARNING_RETRY_TRUTH_AND_MAP206_PASS",flush=True)
if __name__=="__main__":main()
