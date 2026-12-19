"""Ejecuta runit real sobre dos servicios de prueba; no inicia Luna ni Telegram."""
import hashlib
import json
import shlex
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

from verificar_servicios_834 import candidate, load_main

RUN = subprocess.run
NAMES = ("luna-automejora", "luna-telegram")
RUNNER = """
import signal, sys, time
from pathlib import Path

marker=Path(sys.argv[1])
delay=float(sys.argv[2])
def stop(*unused):
    time.sleep(delay)
    with marker.open("a") as out:
        out.write("exited\\n")
    raise SystemExit(0)

signal.signal(signal.SIGTERM,stop)
marker.with_name("ready").touch()
while True:
    time.sleep(0.1)
"""

def trial(case, original, changed, manifest, src, sv, runsv):
    with tempfile.TemporaryDirectory(prefix="luna-runit-fixture-") as td:
        home=Path(td)
        root=home/"luna"
        root.mkdir()
        for n,s in original.items():
            (root/n).write_text(s,encoding="utf-8")
        protected={"memoria.json":b'{"synthetic":true}',".env":b"SYNTHETIC=true\n","modelo.gguf":b"fixture"}
        for n,b in protected.items():
            (root/n).write_bytes(b)
        for n in (".luna_last_good",".luna_last_good.previous"):
            (root/n).mkdir()
            (root/n/"original.txt").write_text(n,encoding="utf-8")
        runner=home/"runner.py"
        runner.write_text(RUNNER,encoding="utf-8")
        services={}
        supervisors=[]
        output=[]
        writes=[]
        seal_calls=[]
        ns=load_main(src,manifest)
        def service(*args):
            name=args[-1]
            flags=list(args[:-1])
            # Use a short real wait only for injected refusal cases.
            if flags==["-w","15","stop"] and case=="stop_timeout" and name=="luna-telegram":
                flags[1]="2"
            if flags==["-w","15","start"] and case=="repair_refused" and name=="luna-automejora":
                flags[1]="2"
            return RUN([sv,*flags,str(services[name])],check=False,capture_output=True,text=True,timeout=22)
        try:
            for n in NAMES:
                d=services[n]=home/n
                d.mkdir()
                delay=3.0 if case=="stop_timeout" and n=="luna-telegram" else 0.65
                cmd=shlex.join([sys.executable,str(runner),str(d/"ended"),str(delay)])
                (d/"run").write_text("#!/bin/sh\nexec "+cmd+"\n",encoding="utf-8")
                (d/"run").chmod(0o700)
                if case=="repair_refused" and n=="luna-automejora":
                    expect=hashlib.sha256(original["telegram_luna.py"].encode()).hexdigest()
                    checkcode=("import hashlib,pathlib; p=pathlib.Path("+repr(str(root/"telegram_luna.py"))
                               +"); raise SystemExit(hashlib.sha256(p.read_bytes()).hexdigest() != "+repr(expect)+")")
                    (d/"check").write_text("#!/bin/sh\nexec "+shlex.join([sys.executable,"-c",checkcode])+"\n",encoding="utf-8")
                    (d/"check").chmod(0o700)
                supervisors.append(subprocess.Popen([runsv,str(d)],cwd=home,
                    stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL))
            deadline=time.monotonic()+8
            while not all(service("status",n).stdout.startswith("run:") and (services[n]/"ready").is_file() for n in NAMES):
                assert time.monotonic()<deadline, "fixture did not start"
                time.sleep(0.1)
            def seal(*a,**kw):
                assert kw["cwd"]==root
                assert all(service("status",n).stdout.startswith("down:") for n in NAMES)
                seal_calls.append(True)
                d=root/".luna_last_good"
                d.mkdir()
                files={}
                for n in changed:
                    data=(root/n).read_bytes()
                    (d/n).write_bytes(data)
                    files[n]=hashlib.sha256(data).hexdigest()
                (d/"manifest.json").write_text(json.dumps({"files":files}),encoding="utf-8")
            old_write=ns["escribir_atomico"]
            def write(p,b,mode):
                assert all(service("status",n).stdout.startswith("down:") and (services[n]/"ended").is_file() for n in NAMES)
                writes.append(p.name)
                old_write(p,b,mode)
            ns.update(servicio=service,probar=lambda *_:None,escribir_atomico=write,
                      print=lambda *a,**kw:output.append(" ".join(map(str,a))))
            fault=None
            with patch.object(Path,"home",lambda:home), patch.object(sys,"argv",["qa"]), \
                    patch("shutil.which",return_value=sv), patch("subprocess.run",side_effect=seal):
                try:
                    ns["main"]()
                except RuntimeError as err:
                    fault=str(err)
            success=any("INSTALADA Y SELLADA" in s for s in output)
            assert all((root/n).read_bytes()==b for n,b in protected.items())
            if case=="success":
                assert fault is None and success and len(writes)==len(changed) and len(seal_calls)==1
                assert all((root/n).read_text(encoding="utf-8")==s for n,s in changed.items())
            else:
                assert fault and not success, (case,fault)
                assert all((root/n).read_text(encoding="utf-8")==s for n,s in original.items())
                assert all((root/n/"original.txt").is_file() for n in (".luna_last_good",".luna_last_good.previous"))
                if case=="stop_timeout":
                    assert not writes and not seal_calls and "detención de luna-telegram" in fault
                else:
                    assert len(writes)==2*len(changed) and len(seal_calls)==1 and "arranque de luna-automejora" in fault
            if case=="stop_timeout":
                time.sleep(1.5)
            assert all(service("-w","5","check",n).returncode==0 and
                       service("status",n).stdout.startswith("run:") for n in NAMES)
            print("REAL_RUNIT_"+case.upper()+" PASS")
        finally:
            for n in services:
                try:
                    service("-w","6","shutdown",n)
                except subprocess.TimeoutExpired:
                    pass
            for proc in supervisors:
                try:
                    proc.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    proc.terminate()
                    proc.wait(timeout=5)

if __name__=="__main__":
    if len(sys.argv)!=4:
        raise SystemExit("Args: actualizador exacto, rutas de sv y runsv")
    fuente,sv,runsv=map(lambda p:str(Path(p).resolve(strict=True)),sys.argv[1:])
    source=Path(fuente).read_text(encoding="utf-8")
    assert hashlib.sha256(source.encode()).hexdigest()=="98ed81dfd1fe5c9909207b7a0c3b2adca2d697d636f6197a8c2949f490ada143"
    original={"sabiduria_luna.py":"VERSION = 33\n","telegram_luna.py":"VERSION = 33\n"}
    changed={n:"VERSION = 34\n" for n in original}
    h=lambda s:hashlib.sha256(s.encode()).hexdigest()
    manifest={h(original["sabiduria_luna.py"]):{
        n:{"base":h(v),"final":h(changed[n]),"ediciones":[(0,1,changed[n])]}
        for n,v in original.items()}}
    for case in ("success","stop_timeout","repair_refused"):
        trial(case,original,changed,manifest,candidate(source),sv,runsv)
