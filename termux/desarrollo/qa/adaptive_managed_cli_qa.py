"""QA-only constrained dispatcher for a trusted managed launcher.
Not the historical $PREFIX/bin/luna, not installation/activation, and not a
sandbox for arbitrary owner shell invocations. No user-controlled receipt path.
"""
if __name__=='__main__':
    print('Entrada directa retenida. Requiere lanzador gestionado verificado; no ejecuté Luna.')
    raise SystemExit(2)

import fcntl
import hashlib
import importlib
import json
from pathlib import Path
import sys
from adaptive_managed_maintenance_qa import ManagedPolicy, VerifiedFinder, PolicyHeld, g
from adaptive_direct_routes_qa import install_audit_hold, check_module, LOCAL_CASES
from adaptive_audit_reporting_hold_qa import install_audit_reporting_hold

CONTROL_SHA='53282cfb291a81972b3e0fc881fd7f14c3eb735a41de9c5b68b807f3ca9763d9'
VERSION_SHA='1fbe0d91fadd8625a95b82953a93aa318a8c940abc5fdb693be61c1664b8ffd5'
HELD='Operación retenida: política, bloqueo o código gestionado no comprobable. No ejecuté la operación solicitada.'
DENIED='Comando retenido: no ejecuté el control antiguo, proveedores, inventario, reparación ni cambio de servicios/canal. Usa estado, version, capacidades o probar --sin-red en el lanzador verificado.'
WRAPPER='Entrada histórica luna no comprobada; no la sustituí ni la ejecuté.'
HELP='Comandos gestionados: estado (por defecto), version, capacidades, probar --sin-red (ensayo local limitado). El canal automático permanece retenido. '+WRAPPER
READONLY=frozenset(((),('estado',),('version',),('--version',),('capacidades',),('ayuda',),('--help',),('probar','--sin-red')))

def authority(policy,receipt,pin,package):
    # All four are trusted launcher configuration, not command-line arguments.
    if not sys.flags.isolated or not sys.dont_write_bytecode or not isinstance(policy,ManagedPolicy) or policy.pin!=pin:
        raise PolicyHeld('trusted authority')
    finders=[f for f in sys.meta_path if isinstance(f,VerifiedFinder) and f.policy is policy]
    if len(finders)!=1:raise PolicyHeld('verified import boundary')
    finders[0].check_path()
    fresh=ManagedPolicy.load(policy.root,Path(receipt),pin,package)
    if (fresh.pin,fresh.root,fresh.managed,fresh.preserved,fresh.previous,fresh.modes)!=(policy.pin,policy.root,policy.managed,policy.preserved,policy.previous,policy.modes):
        raise PolicyHeld('policy receipt changed')
    raw,_=policy.read_managed(policy.root,'luna_control.py')
    if hashlib.sha256(raw).hexdigest()!=CONTROL_SHA:raise PolicyHeld('legacy control provenance')
    policy.ready()

def version(policy):
    src,_=policy.read_managed(policy.root,'sabiduria_luna.py')
    if hashlib.sha256(src).hexdigest()!=VERSION_SHA:raise PolicyHeld('version source')
    mod=importlib.import_module('sabiduria_luna')
    if mod.__file__!=str(policy.root/'sabiduria_luna.py') or mod.NUCLEO_VERSION!='8.0.44':raise PolicyHeld('version identity')
    return mod.NUCLEO_VERSION

def local_trial(policy,audit):
    """Real managed syntax and exact three reviewed pure local checks.
    Not the full unittest suite and not provider/voice/OCR/device QA.
    """
    poly=importlib.import_module('poliglota_luna');check_module(policy,'poliglota_luna',poly)
    cases=[row for row in audit.CASOS if row[2].__name__ in LOCAL_CASES]
    if tuple(row[2].__name__ for row in cases)!=LOCAL_CASES or any(row[1]!='local' or row[2].__module__!=audit.__name__ for row in cases):raise PolicyHeld('limited cases')
    with policy.stage(policy.root) as stage:
        results=poly.MotorPoliglota(stage).analizar_proyecto()
        count=sum(row.estado=='correcto' for row in results)
        if count!=len(policy.managed) or len(results)!=len(policy.managed):
            return 1,f'Validación gestionada limitada: {count}/{len(policy.managed)} correctos. No ejecuté suite completa ni proveedores.'
        outcome=audit.ejecutar(stage,casos=cases,notificar=False)
        if outcome!='terminada':return 1,f'Validación gestionada: {count}/{len(policy.managed)} correctos; ensayo de tres casos no completado. No ejecuté suite completa ni proveedores.'
        with g.directory(stage) as fd:raw,_,_=g.read_at(fd,audit.ARCHIVO,256*1024)
        data=json.loads(raw,object_pairs_hook=g.unique_pairs);rows=data.get('casos') if isinstance(data,dict) else None
        if not isinstance(rows,list) or len(rows)!=3 or [row['nombre'] for row in rows]!=[case[0] for case in cases] or any(row['estado'] not in ('ok','fallo','pendiente') for row in rows):raise PolicyHeld('audit result')
        passed=sum(row['estado']=='ok' for row in rows)
        detail='; '.join(row['nombre']+': '+row['estado'] for row in rows)
        return (0 if passed==3 else 1),f'Validación gestionada: {count}/{len(policy.managed)} correctos. Ensayo local sintético limitado: {passed}/3 ok ({detail}). No ejecuté suite completa, red, voz, OCR, modelo ni pruebas de datos o servicios reales.'

def dispatch(policy,receipt,pin,package,argv):
    """Trusted policy and receipt/pins supplied by launcher, only argv user-facing.
    Return code 0 = requested *limited* read-only/QA operation completed;
    1 = held/failed trial; 2 = invalid/denied command. Never indicates install.
    """
    try:
        authority(policy,receipt,pin,package)
        if type(argv) not in (tuple,list) or len(argv)>2 or any(type(a) is not str or len(a)>64 for a in argv) or tuple(argv) not in READONLY:
            print(DENIED);return 2
        command=tuple(argv)
        with policy.open_maintenance() as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            policy.check_maintenance(lock);authority(policy,receipt,pin,package)
            v=version(policy)
            if command in (('version',),('--version',)):
                code,text=0,f'Luna {v}: versión del núcleo gestionado verificado; no confirma instalación física ni servicios. '+WRAPPER
            elif command in ((),('estado',)):
                code,text=0,f'Luna {v}: código y sello gestionados verificados ({len(policy.managed)} archivos). Servicios, credenciales, datos y conectividad no comprobados. Canal automático retenido. '+WRAPPER
            elif command in (('ayuda',),('--help',)):
                code,text=0,HELP
            else:
                audit=install_audit_hold(policy);install_audit_reporting_hold(policy)
                if command==('capacidades',):code,text=0,audit.resumen(policy.root)
                else:code,text=local_trial(policy,audit)
            policy.check_maintenance(lock);authority(policy,receipt,pin,package)
        print(text);return code
    except (OSError,ValueError,TypeError,KeyError,AttributeError,g.Held,ImportError):
        print(HELD);return 1
