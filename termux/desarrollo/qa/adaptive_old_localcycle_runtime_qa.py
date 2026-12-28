"""HELD QA only: exact old .43 degraded verifier plus local arithmetic cycle.
The old ciclo() entry is deliberately not called: it can run integration,
recursive seal/promotion, repair/quarantine and updates. Only exact curated
managed copy and old verifier con_pruebas=False, then verified old Integracion.ciclo_local only on fixture cache. No full cycle/tests/provider.
"""
import os,re,sys,stat,tempfile,subprocess,sqlite3
from pathlib import Path
from contextlib import closing
import adaptive_lifecycle_seal_qa as g
import adaptive_managed_maintenance_qa as m
import adaptive_idle_boundary_qa as q
import adaptive_old_localcycle_boundary_qa as o

TG_SHA="b5e40334be8faae3162792cc6f72abf04d43d3869f125844f0ba2afac54ca808"
AUTO_SHA="8fdf895532621d8c69f56211ee4c89959b68f4886d6c5342f30e2f20a23adddd"
FIXTURE_ENV=b"# synthetic fixture, no credentials\n"
POLY_SHA="2618d5c8910da4077aefd51608f316e1c0293355f5ec3df7a05e951be8602a82"
LOCAL_PINS={"luna_integracion.py":"1d87113f3eb59edf40928262f116b9c1dede9926250553493f2a60c9a5245ab5","luna_ciclos.py":"40848cb93296df18eccb18c0f10cb27581dacaaaddbb1fc3a123a08dbd46ff23","luna_verificador.py":"9e958ecb70ff610b3628425727f7adadf583b251da2776e96f14491282fea9e6","luna_recursos.py":"f20425977b247c98640a545cc8cd313df1679dbbbe05ff6c503ced3301792fe9","luna_metacognicion.py":"3c58637750e0d48c4cbf8c85cff1c72eaad7a5d84fb6152b08143b3bd287cc9a","memoria_avanzada_luna.py":"afd88312e82df0d29af44461ff9df31f31d8fd791f2e5f8d4d62b144e6abfea2"}
class OldReadPolicy:
    def __init__(self,c,path,pin,who,phase):
        self.c=c;self.path=Path(path);self.pin=pin;self.who=who;self.phase=phase
        self.root=Path(c["root"]);r=o.old_exact(c,path)
        self.managed=r["managed_old"];self.preserved=r["preserved_top"];self.modes={n:x["mode"] for n,x in r["old_top"].items()}
        self.modules={Path(n).stem:n for n in self.managed if n.endswith(".py") and not Path(n).stem.startswith("test_")}
        self.extra_modules={Path(n).stem for n in self.preserved if n.endswith(".py")}|{Path(n).stem for n in self.managed if Path(n).stem.startswith("test_")}
        if self.managed.get("telegram_luna.py")!=TG_SHA or self.managed.get("automejora_luna.py")!=AUTO_SHA or self.managed.get("poliglota_luna.py")!=POLY_SHA:
            raise q.IdleHeld("old source identity")
    def ready(self):
        if self.phase not in ("INITIAL","RESTORED") or q.identity(self.c,self.path,self.pin,self.who["pid"])!=self.who or o.state(self.c,self.path,self.pin,self.who)!=self.phase:
            raise q.IdleHeld("old runtime not steady")
        return True
    def read_managed(self,source,n):
        if Path(source)!=self.root or n not in self.modules.values():raise q.IdleHeld("old nonmanaged/test import")
        with g.directory(source) as fd:raw,mode,_=g.read_at(fd,n,g.MAX_FILE)
        if g.sha(raw)!=self.managed[n] or mode!=self.modes[n]:raise q.IdleHeld("old source raw pin")
        return raw,mode

    def read_curated(self,n):
        if n not in self.managed:raise q.IdleHeld("unknown staged source")
        with g.directory(self.root) as fd:raw,mode,_=g.read_at(fd,n,g.MAX_FILE)
        if g.sha(raw)!=self.managed[n] or mode!=self.modes[n]:raise q.IdleHeld("old curated raw pin")
        return raw,mode

class DeniedNotifier:
    def __getattr__(self,n):raise AssertionError("old notification not permitted")

def start_verify(c,path,pin,who,phase):
    p=OldReadPolicy(c,path,pin,who,phase);p.ready();root=p.root
    with g.directory(root) as fd:
        env,mode,_=g.read_at(fd,".env",128)
        if env!=FIXTURE_ENV or mode!=0o600:raise q.IdleHeld("nonfixture data")
    # Process-local audit hook, inherited native BPF socket denial outside.
    # No subprocess/exec or provider callbacks during old verification.
    calls=[]
    def audit(event,args):
        if event in ("subprocess.Popen","os.system","os.posix_spawn","os.exec"):
            calls.append(event);raise AssertionError("old subprocess not permitted")
    sys.addaudithook(audit)
    def denied(*args,**kw):
        calls.append("executor");raise AssertionError("old executor not permitted")
    base=Path(os.environ["TMPDIR"]).resolve(strict=True)
    if base==root or root in base.parents:raise q.IdleHeld("stage in old live root")
    with tempfile.TemporaryDirectory(prefix="old-curated-verify-",dir=base) as tmp:
        stage=Path(tmp)
        for n in p.managed:
            raw,mode=p.read_curated(n)
            with g.directory(stage) as fd:g.write_private_new(fd,n,raw,mode)
        assert g.top_hashes(stage)==p.managed and set(os.listdir(stage))==set(p.managed) and len(p.managed)==112
        if set(p.managed)&set(p.preserved):raise q.IdleHeld("copy overlap")
        with m.verified_imports(p) as finder:
            import automejora_luna as auto
            if auto.__file__!=str(root/"automejora_luna.py"):raise q.IdleHeld("old auto source")
            # Constructor points to private scratch only. Never invoke ciclo,
            # verificar on live root, restore, promote, seal, quarantine or send.
            system=auto.SistemaAutomejora(stage,prefix=Path(c["prefix"]),python=sys.executable,ejecutor=denied,notificador=DeniedNotifier())
            assert system.root==stage and system.state_file.parent==stage
            orig_compile=auto.py_compile.compile
            orig_poly=auto.MotorPoliglota.analizar_proyecto
            compiled=[];rows=[]
            def trace_compile(filename,*args,**kwargs):
                f=Path(filename)
                assert f.parent==stage and f.name in p.managed
                compiled.append(f.name)
                return orig_compile(filename,*args,**kwargs)
            def trace_poly(system):
                assert system.root==stage
                result=orig_poly(system);rows.extend(result)
                return result
            auto.py_compile.compile=trace_compile
            auto.MotorPoliglota.analizar_proyecto=trace_poly
            try:
                ok,raw_detail=system.verificar_directorio(stage,con_pruebas=False)
            finally:
                auto.py_compile.compile=orig_compile
                auto.MotorPoliglota.analizar_proyecto=orig_poly
            if ok is not True:raise AssertionError("actual old verifier failed: "+str(raw_detail)[:200])
            assert len(compiled)==112 and set(compiled)==set(p.managed)
            assert len(rows)==112 and {x.ruta for x in rows}==set(p.managed) and all(x.estado=="correcto" and x.lenguaje=="Python" for x in rows)
            assert not calls and g.top_hashes(stage)==p.managed
            assert set(finder.loaded)<=set(p.modules.values()) and not any(n.startswith("test_") for n in finder.loaded) and not set(finder.loaded)&set(p.preserved)
            for n in ("test_comprobar_termux_luna","test_telegram_luna"):
                try:__import__(n)
                except ImportError:pass
                else:raise AssertionError("old test import")
            assert not (stage/"estado_automejora.json").exists() and not (stage/"eventos_automejora.jsonl").exists()
            # Old verifier wording may say pruebas correctas even when disabled;
            # never surface it as a pass. Report explicit syntax-only evidence.
            p.ready()
            # Exact old source route anchored in Integracion.ciclo_local at
            # 91-92, deliberately after syntax and the verified old policy.
            assert all(p.managed.get(n)==h for n,h in LOCAL_PINS.items())
            import luna_integracion as integ
            import luna_ciclos as ciclos
            assert integ.__file__==str(root/"luna_integracion.py") and ciclos.__file__==str(root/"luna_ciclos.py") and ciclos.VERSION=="aritmetica-exacta-816"
            cache=root/"ciclos_luna.sqlite3";memory=root/"recuerdos_luna.json"
            with g.directory(root) as fd:
                raw,mode,_=g.read_at(fd,memory.name,1024*1024)
                if raw!=b'{"version":1,"recuerdos":["synthetic protected memory"],"aprendizajes":[]}\n' or mode!=0o600:raise q.IdleHeld("nonfixture old memory")
                raw,mode,_=g.read_at(fd,cache.name,1024*1024)
                if mode!=0o600 or raw[:16]!=b"SQLite format 3\0":raise q.IdleHeld("old derived cache fixture")
            if any(os.path.lexists(root/(cache.name+x)) for x in ("-wal","-shm","-journal")):raise q.IdleHeld("old cache pending sidecars")
            def read_cache():
                with closing(sqlite3.connect(cache.as_uri()+"?mode=ro",uri=True)) as db:
                    assert db.execute("pragma integrity_check").fetchone()==("ok",)
                    rows=db.execute("select entrada,resultado,estado,usos from casos order by entrada").fetchall()
                    count=db.execute("select cantidad from ciclo where id=1").fetchone()[0]
                    return {x[0]:x[1:] for x in rows},count
            rows0,n0=read_cache()
            expected0={"3*3":("9","verificado",7),"17+35*2":("87","pendiente" if phase=="INITIAL" else "verificado",0),
                       "1/3":("0.33333","pendiente" if phase=="INITIAL" else "no_exacto",0)}
            if phase=="RESTORED":expected0.update({"10*4/2":("20","pendiente",0),"2/3":("0.6666","pendiente",0)})
            assert rows0==expected0 and n0==(4 if phase=="INITIAL" else 5)
            result=integ.Integracion(root).ciclo_local()
            assert result.startswith("Ciclo realizado: 1 cálculos exactos aprendidos; 1 no incorporados."),result
            expected=dict(expected0)
            if phase=="INITIAL":expected.update({"17+35*2":("87","verificado",0),"1/3":("0.33333","no_exacto",0)})
            else:expected.update({"10*4/2":("20","verificado",0),"2/3":("0.6666","no_exacto",0)})
            rows1,n1=read_cache();assert rows1==expected and n1==n0+1 and not calls
            assert not any(os.path.lexists(root/(cache.name+x)) for x in ("-wal","-shm","-journal"))
            assert set(finder.loaded)<=set(p.modules.values()) and not any(n.startswith("test_") for n in finder.loaded) and not set(finder.loaded)&set(p.preserved)
            p.ready()
            return {"phase":phase,"identity":who,"receipt_sha":c["receipt_sha"],"mode":"DEGRADED_LOCAL_CYCLE_ONLY","local_verified":1,"local_nonexact":1,"local_cycle_count":n1,"local_result":result,"compiled":112,"poly_syntax":112,"tests_executed":0,"provider":0,"subprocess":0,"maintenance_cycle":"HELD","managed_imports":len(finder.loaded),"preserved_imports":0}
