"""QA-only adapter; trust only exact managed sources and pinned policy.
Does not activate channel, providers, pending full audit or arbitrary CLI.
Install in both verified Telegram and automejora launchers before their loop.
"""
import ast
import fcntl
import hashlib
import importlib
import json
from pathlib import Path
import textwrap
from contextlib import contextmanager
from adaptive_managed_maintenance_qa import PolicyHeld, g

PINS={
 'telegram_luna':'7ac37f4f895f8292afdd6d1fee00f105be47794be545d20325ca6b064caed5ca',
 'luna_auditoria_capacidades':'bc11872ccc3a7116190903446a9c4ff4993d71f5239010a9201ad237bef90798',
 'luna_mejora_continua':'bec92af46b8d2ca485592d1a211d8a7569f3edad69a05a46f9922928c6dd37f4',
 'poliglota_luna':'a287db35e8b4f332167d08a06ae1fc7f91287aad518f6381dd6a596349bddb8a',
 'automejora_luna':'73bfe0d22877e9ec4e0525925c9df5767eb8388a9903a19640b6c97c4bd35dee'}
COMMANDS=frozenset(('/lenguajes','/reparar','/probar_capacidades','/reanudar_actualizaciones','/pausar_actualizaciones'))
HELD='Operación retenida: política gestionada, bloqueo o código no comprobable. No se inició la operación no verificada.'
AUDIT_HELD='Auditoría completa retenida: coste y privacidad no comprobados; no se lanzó proceso. Usa /probar_capacidades para ensayo local limitado.'
CHANNEL_HELD='Canal automático retenido por seguridad. No modifiqué la pausa ni reanudé actualizaciones.'
# Explicitly reviewed pure arithmetic/optimizer/metacognition functions. No
# generic "local" tag (voice/OCR can call native executables), model or web.
LOCAL_CASES=('calculo','soluciones','metacognicion')

def check_module(policy,name,module):
    p=policy.root/(name+'.py');raw,_=policy.read_managed(policy.root,p.name)
    if hashlib.sha256(raw).hexdigest()!=PINS[name] or module.__file__!=str(p):raise PolicyHeld('unexpected exact source')
    return raw

@contextmanager
def maintenance(policy):
    with policy.open_maintenance() as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        policy.check_maintenance(lock)
        yield
        policy.check_maintenance(lock)

def install_audit_hold(policy):
    """Both module references; no nested lock or automatic subprocess."""
    policy.ready()
    audit=importlib.import_module('luna_auditoria_capacidades')
    mejora=importlib.import_module('luna_mejora_continua')
    check_module(policy,'luna_auditoria_capacidades',audit)
    check_module(policy,'luna_mejora_continua',mejora)
    def held(raiz,forzar=False):
        return AUDIT_HELD
    audit.lanzar=mejora.lanzar=held
    return audit

def install_telegram_routes(policy,telegram):
    policy.ready()
    raw=check_module(policy,'telegram_luna',telegram)
    audit=install_audit_hold(policy)
    poly=importlib.import_module('poliglota_luna');check_module(policy,'poliglota_luna',poly)
    auto=importlib.import_module('automejora_luna');check_module(policy,'automejora_luna',auto)
    cases=[row for row in audit.CASOS if row[2].__name__ in LOCAL_CASES]
    if tuple(row[2].__name__ for row in cases)!=LOCAL_CASES or any(row[1]!='local' or row[2].__module__!=audit.__name__ for row in cases):raise PolicyHeld('unexpected limited cases')
    def dispatch(self,original,chat_id,text,command,derived,new):
        if command not in COMMANDS:return False
        direct=(not derived and not new and self.propietario.chat_id==chat_id and text.split()==[text]
                and telegram.evidencia_chat.direct_owner_command(original,chat_id,text,command,telegram.proteger_secretos,getattr(self.telegram,'verified_username',None)))
        if not direct:
            self.telegram.enviar(chat_id,'No ejecuté el comando: necesito una petición directa y exacta del propietario, sin argumentos, citas, reenvíos ni adjuntos.')
            return True
        if command in ('/reanudar_actualizaciones','/pausar_actualizaciones'):
            self.telegram.enviar(chat_id,CHANNEL_HELD);return True
        try:
            with maintenance(policy):
                if command=='/reparar':
                    # No full cycle, provider, sync, service change or replace
                    # modified file. Restoration only from exact managed seal.
                    policy.observe();policy.seal()
                    system=auto.SistemaAutomejora(policy.root)
                    _,detail=policy.restore_missing(system.verificar_directorio)
                    policy.ready()
                    response='Reparación limitada al código gestionado: '+detail+'. No inicié el ciclo general ni actualicé datos/servicios.'
                else:
                    policy.ready()
                    with policy.stage(policy.root) as stage:
                        if command=='/lenguajes':
                            response=f'Validación de los {len(policy.managed)} archivos gestionados solamente (extras excluidos).\n'+poly.resumen_poliglota(stage)
                        else:
                            outcome=audit.ejecutar(stage,casos=cases,notificar=False)
                            if outcome!='terminada':response='Ensayo local limitado no completado; no lancé auditoría de red o modelo.'
                            else:
                                rows=json.loads((stage/audit.ARCHIVO).read_text())['casos']
                                if len(rows)!=len(cases) or [r['nombre'] for r in rows]!=[r[0] for r in cases] or any(r['estado'] not in ('ok','fallo','pendiente') for r in rows):raise PolicyHeld('invalid audit result')
                                response='Ensayo local sintético limitado (no prueba red, modelo, voz, OCR ni datos reales; no sustituye /capacidades):\n'+'\n'.join(r['nombre']+': '+r['estado'] for r in rows)
                    policy.ready()
        except (OSError,ValueError,g.Held):response=HELD
        self.telegram.enviar(chat_id,response)
        return True
    tree=ast.parse(raw)
    cls=next(x for x in tree.body if isinstance(x,ast.ClassDef) and x.name=='Aplicacion')
    node=next(x for x in cls.body if isinstance(x,ast.FunctionDef) and x.name=='manejar')
    method=textwrap.dedent(''.join(raw.decode('utf-8').splitlines(keepends=True)[node.lineno-1:node.end_lineno]))
    anchor='    if comando in {"/recordar","/aprender","/corregir","/variante","/aprender_ultima",'
    if method.count(anchor)!=1:raise PolicyHeld('handler anchor')
    method=method.replace(anchor,'    if _managed_dispatch(self, original_mensaje, chat_id, texto_comando, comando, _derivado, nuevo):\n        return\n'+anchor)
    namespace=dict(telegram.Aplicacion.manejar.__globals__);namespace['_managed_dispatch']=dispatch
    exec(compile(method,'<exact-managed-handler-QA>','exec'),namespace)
    telegram.Aplicacion.manejar=namespace['manejar']
    return telegram.Aplicacion
