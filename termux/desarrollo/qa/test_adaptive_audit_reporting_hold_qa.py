"""Focused periodic cooldown and historical-report contrast, synthetic only."""
import sys
from pathlib import Path
import hashlib
import importlib
import json
import socket
import subprocess
from unittest.mock import patch
assert sys.flags.isolated and sys.dont_write_bytecode
PEER=Path(sys.argv.pop()).resolve(strict=True);BASE=Path(__file__).parent
fixture=PEER/'test_adaptive_managed_maintenance_qa.py';raw=fixture.read_bytes()
assert hashlib.sha256(raw).hexdigest()=='6e605ed4e85f1c0d68ed8b3dccdc63d3303c741c0e3f654b485811e6d2bbe529'
ns={'__file__':str(fixture),'__name__':'fixture_only'};exec(compile(raw,str(fixture),'exec'),ns)
f=ns['Fixture']();p=ns['p'];g=ns['g'];put=ns['put'];policy=f.policy
r=ns['load_trusted']('adaptive_direct_routes_qa',BASE/'adaptive_direct_routes_qa.py','a0e2a720c2c946bafe0ec0c8c68cd6153a4b49f6caa31e6ee0d55d518599e037')
report=ns['load_trusted']('adaptive_audit_reporting_hold_qa',BASE/'adaptive_audit_reporting_hold_qa.py','7a441c950337244c5369f7294ea17ed38506e7ccb8d2f3574099aeb8e539faec')
class Transport:
    def __init__(self):self.replies=[]
    def enviar(self,c,t):assert c==123;self.replies.append(t)
class Owner:
    chat_id=123
    def autorizar(self,c,t):return (c==123 and t=='private',False)
def fail(*a,**k):raise AssertionError('unexpected network or subprocess')
try:
    before=g.top_snapshot(f.root)
    with p.verified_imports(policy):
        t=importlib.import_module('telegram_luna');r.install_telegram_routes(policy,t)
        q=importlib.import_module('luna_auditoria_capacidades');m=importlib.import_module('luna_mejora_continua')
        a=t.Aplicacion.__new__(t.Aplicacion);a.telegram=Transport();a.propietario=Owner()
        def run(s):
            prev=len(a.telegram.replies);a.manejar({'chat':{'id':123,'type':'private'},'from':{'id':123,'is_bot':False},'text':s})
            assert len(a.telegram.replies)==prev+1;return a.telegram.replies[-1]
        informe={'ok':True,'version_luna':m.NUCLEO_VERSION}
        with patch.object(socket,'create_connection',fail),patch.object(socket,'getaddrinfo',fail),patch.object(socket.socket,'connect',fail),patch.object(subprocess,'Popen',fail):
            rec=m.ciclo(f.root,informe,ahora=10000);assert rec['estado']==r.AUDIT_HELD
            rec=m.ciclo(f.root,informe,ahora=10001);assert 'auditoría vigente' in rec['estado'];print('BASELINE_FALSE_COOLDOWN_REPRODUCED')
            report.install_audit_reporting_hold(policy)
            # Same original periodic branch, still within cooldown; status held.
            rec=m.ciclo(f.root,informe,ahora=10002);assert rec['estado']==r.AUDIT_HELD and rec['ultimo_intento']==10000 and rec['auditoria_retenida'] is True
            assert 'vigente' not in run('/mejoras') and 'retenida' in run('/mejoras')
            assert 'No hay informe histórico comprobable' in run('/capacidades')
            # Current-version historical green report is immutable, only counts
            # may be shown as historic. Do not copy previous green into queue.
            history={'version':m.NUCLEO_VERSION,'estado':'terminada','epoch':10000,'casos':[{'nombre':'Cálculo y lógica','estado':'ok','detalle':'PRIVATE_SYNTHETIC_SENTINEL'}]}
            historical=json.dumps(history).encode();put(f.root/q.ARCHIVO,historical)
            rec=m.ciclo(f.root,informe,ahora=10003);assert rec['estado']==r.AUDIT_HELD and rec['auditoria_version'] is None and all(row['estado']!='ok' for row in rec['cola'])
            txt=run('/capacidades');assert 'Registro histórico sin revalidar: 1 de 1' in txt and 'no acreditan el estado actual' in txt and 'PRIVATE_SYNTHETIC_SENTINEL' not in txt
            assert (f.root/q.ARCHIVO).read_bytes()==historical
            rec=m.ciclo(f.root,informe,ahora=10901);assert rec['estado']==r.AUDIT_HELD and rec['ultimo_intento']==10901
            assert json.loads((f.root/m.ARCHIVO).read_text())['estado']==r.AUDIT_HELD
            assert (f.root/q.ARCHIVO).read_bytes()==historical
            # A symlink pretending to be the report never reads target details.
            (f.root/q.ARCHIVO).unlink();(f.root/q.ARCHIVO).symlink_to(f.root/'memoria_privada.json')
            assert 'No hay informe histórico comprobable' in run('/capacidades')
            assert (f.root/q.ARCHIVO).is_symlink()
            assert f.policy.ready()
        assert g.top_snapshot(f.root)==before
        f.unchanged_extra_private()
        print('ACTUAL_PERIODIC_COOLDOWN_AND_HISTORICAL_REPORT_HELD_PASS')
finally:f.close()
