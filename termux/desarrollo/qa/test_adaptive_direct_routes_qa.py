"""Exact managed actual handler with synthetic private owner, no network.
Invocation: python -I -B this.py stage synthetic-old descriptor policy_sha peer-dir
Run in network-disabled namespace; no physical/device result claimed.
"""
import sys
from pathlib import Path
import hashlib
import fcntl
import importlib
import socket
import subprocess
import types
import os
import json
from unittest.mock import patch
assert sys.flags.isolated and sys.dont_write_bytecode
PEER=Path(sys.argv.pop()).resolve(strict=True)
BASE=Path(__file__).parent
# Reuse exact peer fixture setup, NOT its broad tests, and pin the source.
fixture=PEER/'test_adaptive_managed_maintenance_qa.py'
raw=fixture.read_bytes()
assert hashlib.sha256(raw).hexdigest()== '6e605ed4e85f1c0d68ed8b3dccdc63d3303c741c0e3f654b485811e6d2bbe529'
ns={'__file__':str(fixture),'__name__':'fixture_only'}
exec(compile(raw,str(fixture),'exec'),ns)
f=ns['Fixture']()
p=ns['p'];g=ns['g'];put=ns['put']
# Local trusted QA adapter, its pin supplied by test artefact.
r=ns['load_trusted']('adaptive_direct_routes_qa',BASE/'adaptive_direct_routes_qa.py','a0e2a720c2c946bafe0ec0c8c68cd6153a4b49f6caa31e6ee0d55d518599e037')
class Transport:
    verified_username='test_bot'
    def __init__(self):self.replies=[]
    def enviar(self,c,t):assert c==123;self.replies.append(t)
    def escribiendo(self,c):assert c==123
class Owner:
    chat_id=123
    def autorizar(self,c,t):return (c==123 and t=='private',False)

def fail(*a,**k):raise AssertionError('unexpected network or subprocess')
def msg(s,**k):return {'chat':{'id':123,'type':'private'},'from':{'id':123,'is_bot':False},'text':s,**k}
try:
    # Add an opaque shell in the *synthetic* approved receipt to detect
    # accidental scanner/exec. It is not owner authorization or real content.
    extra='qa_opaque_extra.sh';opaque=b'#!/bin/sh\nexit 9\nthis is INVALID (\n'
    put(f.root/extra,opaque)
    ex=dict(ns['EXTRAS']);ex[extra]=hashlib.sha256(opaque).hexdigest()
    modes={n:x['mode'] for n,x in g.top_snapshot(f.root).items()}
    new=p.make_policy(ns['MANAGED'],ex,ns['PACKAGE'],f.previous,modes)
    f.pin=p.save_policy(f.base/'curated-policy.json',new)
    policy=p.ManagedPolicy.load(f.root,f.base/'curated-policy.json',f.pin,ns['PACKAGE'])
    put(f.root/'.luna_pausar_actualizaciones',b'hold')
    before=g.top_snapshot(f.root)
    with p.verified_imports(policy) as finder:
        t=importlib.import_module('telegram_luna')
        r.install_telegram_routes(policy,t)
        q=importlib.import_module('luna_auditoria_capacidades');m=importlib.import_module('luna_mejora_continua')
        a=t.Aplicacion.__new__(t.Aplicacion);a.telegram=Transport();a.propietario=Owner()
        def run(s,derived=False,**k):
            prev=len(a.telegram.replies);a.manejar(msg(s,**k),_derivado=derived)
            assert len(a.telegram.replies)==prev+1,(s,len(a.telegram.replies),prev)
            return a.telegram.replies[-1]
        with patch.object(socket,'create_connection',fail),patch.object(socket,'getaddrinfo',fail),patch.object(socket.socket,'connect',fail),patch.object(subprocess,'Popen',fail):
            out=run('/lenguajes');print('LANG',out[:300]);assert '204 archivos gestionados' in out and extra not in out and 'INVALID' not in out
            out=run('/probar_capacidades');print('AUDIT',out);assert out.count(': ok')==3
            out=run('/reparar');print('REPAIR',out);assert 'sin restauración' in out
            assert q.lanzar is m.lanzar and 'retenida' in q.lanzar(f.root) and 'retenida' in m.lanzar(f.root,forzar=True)
            # Actual periodic-success branch: on disposable managed stage,
            # original coordinator calls the aliased hold and records it;
            # it neither launches the full audit nor claims completion.
            with policy.stage(policy.root) as cycle_stage:
                rec=m.ciclo(cycle_stage,{'ok':True,'version_luna':m.NUCLEO_VERSION},ahora=10000)
                assert rec['estado']==r.AUDIT_HELD and rec['ultimo_intento']==10000
                assert json.loads((cycle_stage/m.ARCHIVO).read_text())['estado']==r.AUDIT_HELD
                assert not (cycle_stage/q.ARCHIVO).exists()
                print('ACTUAL_PERIODIC_SUCCESS_AUDIT_HELD_PASS')
            for command in ['/reanudar_actualizaciones','/pausar_actualizaciones']:assert run(command)==r.CHANNEL_HELD
            for kwargs in ({'from':{'id':124,'is_bot':False}},{'forward_origin':{}},{'reply_to_message':{}},{'derived':True}):assert 'No ejecuté' in run('/lenguajes',**kwargs)
            for command in ['/reparar algo','/probar_capacidades@otro','/reanudar_actualizaciones ahora']:assert 'No ejecuté' in run(command)
            assert '204 archivos' in run('/lenguajes@test_bot')
            with policy.open_maintenance() as lock:
                fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);assert run('/lenguajes')==r.HELD
            put(f.root/extra,opaque+b'changed');assert run('/lenguajes')==r.HELD;assert run('/probar_capacidades')==r.HELD
            assert (f.root/extra).read_bytes()==opaque+b'changed';put(f.root/extra,opaque)
            name='luna_decisiones.py';b,mode=f.managed_bytes[name];put(f.root/name,b+b'\n# owner changed',mode);assert run('/reparar')==r.HELD;assert (f.root/name).read_bytes()==b+b'\n# owner changed';put(f.root/name,b,mode)
            assert (f.root/'.luna_pausar_actualizaciones').read_bytes()==b'hold'
        assert g.top_snapshot(f.root)==before
        f.unchanged_extra_private()
        assert not (f.root/q.ARCHIVO).exists()
        print('ACTUAL_HANDLER_MANAGED_DIRECT_QA_PASS',len(finder.loaded),'verified module imports; no live unknown shell scanner or subprocess')
finally:f.close()
