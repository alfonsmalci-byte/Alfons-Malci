"""Use original actual reserved loop fixture, new cases only; no external calls."""
import hashlib,json,socket,sys,tempfile,re
from pathlib import Path
from unittest.mock import Mock,PropertyMock,patch
lab=Path(sys.argv[1]);root=lab/"quietQA";sys.path.insert(0,str(root))
src=(lab/"local_ack_case.py").read_text()
i=src.index("import telegram_luna as tl\n")
idx=src.index('if case=="baseline":',src.index("def scenario(case):"))
line_start=src.rfind("\n",0,idx)+1
indent=src[line_start:idx]
assert not indent.strip() and len(indent)>=12
fixture=src[i:line_start]
logic='''FIRST="Tengo 50 euros y compro 7 cajas a 8 euros cada una"
NEW="Tengo 10 euros y compro 2 cajas a 3 euros cada una"
FOLLOW="¿Y cuánto me falta?"
CORRECT="Perdona, eran seis cajas. ¿Me sobra o me falta dinero ahora y cuánto?"
def ask_budget(out):
    return "Indica cantidad, precio por unidad y presupuesto" in out and "56 €" not in out and "6 €" not in out and "4 €" not in out
if case=="speed-restart":
    assert "257,49504" in one(A)
    app,reg=make()
    out=one(F)
    assert ("85,83168 km" in out if mode=="fixed" else "No pude comprobar a qué velocidad" in out),out
    clarify(one(F))
elif case=="budget-restart":
    assert "56 €" in one(FIRST)
    app,reg=make()
    out=one(FOLLOW)
    assert ("56 €" in out if mode=="fixed" else ask_budget(out)),out
    if mode=="fixed":
        app,reg=make()
        assert "48 €" in one(CORRECT)
        app,reg=make()
        assert "48 €" in one("¿Y cuánto me sobra?")
else:
    assert "56 €" in one(FIRST)
    if case=="topic":one("17+35×2")
    elif case=="forwarded":one(NEW,meta={"forward_origin":{"type":"user"}})
    elif case=="uncertain":
        fail.append("3 EUR por unidad")
        rows,item=send(NEW)
        assert not fail and len(rows)==2 and "No pude confirmar" in rows[-1][1]
        prior=len(sends);reg.confirmar_sondeo(None,[item]);tl.procesar_lote(reg,app,bot,[item])
        assert len(sends)==prior
    elif case=="bad-ack":
        malformed.append("3 EUR por unidad")
        rows,item=send(NEW)
        assert not malformed and len(rows)==2 and "No pude confirmar" in rows[-1][1]
    elif case=="finalize-failed":
        with patch.object(reg,"finalizar",side_effect=EntregaError("synthetic durability boundary")):
            try:send(NEW)
            except EntregaError:pass
            else:raise AssertionError("durability fault not propagated")
        app,reg=make()
        assert reg.d["incidencias"]==1
        tl.avisar_entrega(reg,bot,app.propietario)
    elif case=="plan-failed":
        with patch.object(reg,"planificar",side_effect=EpocaNoComprobable("synthetic plan rejection")):
            try:tl.procesar_lote(reg,app,bot,[])
            except EpocaNoComprobable:pass
            else:raise AssertionError("plan rejection not propagated")
    elif case=="other-chat":send(NEW,chat=43)
    elif case=="write-failed":
        import luna_entrega_telegram as e
        orig=e._atomic
        def fail_context(path,*args):
            if path.name==".luna_contexto_local_ack.json" and args[0]!=b"null":
                raise OSError("synthetic context write fault")
            return orig(path,*args)
        with patch.object(e,"_atomic",side_effect=fail_context):assert "6 €" in one(NEW)
    else:raise AssertionError(case)
    app,reg=make()
    out=one(FOLLOW)
    assert ask_budget(out),out
    assert "6 €" in one(NEW)
    assert "6 €" in one("¿Y cuánto me sobra?")
assert all(n==0 for n in models),(case,models)
assert not hasattr(app,"_local_turno")
print("DURABLE_ACTUAL_CONTEXT",mode,case,"PASS",flush=True)
'''
fixture += "".join(indent+line+"\n" for line in logic.splitlines())
ns=dict(globals());exec(compile(fixture,str(lab/"local_ack_case.py"),"exec"),ns)
mode=sys.argv[2];ns["mode"]=mode;scenario=ns["scenario"]
cases=["speed-restart","budget-restart"]
if mode=="fixed":cases+=["topic","forwarded","uncertain","bad-ack","finalize-failed","plan-failed","other-chat","write-failed"]
for case in cases:scenario(case)
print("DURABLE_ACTUAL_CONTEXT_ALL",mode,len(cases),"PASS",flush=True)
