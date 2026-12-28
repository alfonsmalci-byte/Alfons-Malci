"""QA-only truthful held-audit state. Install after direct route/alias adapter.
Do not reclassify old full reports as current; preserve their bytes.
"""
import ast
import importlib
import json
from pathlib import Path
from adaptive_direct_routes_qa import AUDIT_HELD, check_module
from adaptive_managed_maintenance_qa import PolicyHeld, g


def install_audit_reporting_hold(policy):
    policy.ready()
    audit=importlib.import_module('luna_auditoria_capacidades')
    mejora=importlib.import_module('luna_mejora_continua')
    check_module(policy,'luna_auditoria_capacidades',audit)
    raw=check_module(policy,'luna_mejora_continua',mejora)
    # Prior trusted route adapter must have patched both launch references.
    if audit.lanzar is not mejora.lanzar or audit.lanzar.__module__!='adaptive_direct_routes_qa':raise PolicyHeld('audit launch hold not installed')
    node=next(x for x in ast.parse(raw).body if isinstance(x,ast.FunctionDef) and x.name=='ciclo')
    code=''.join(raw.decode('utf-8').splitlines(keepends=True)[node.lineno-1:node.end_lineno])
    def rep(a,b):
        nonlocal code
        if code.count(a)!=1:raise PolicyHeld('exact periodic status anchor')
        code=code.replace(a,b)
    # Do not use any historical full report as active evidence. The original
    # coordinator continues maintenance queue, bounded launch request and
    # repair counts, but the only launch callback is the explicit held alias.
    rep('    audit = auditoria(raiz)','    audit = {}')
    rep('    estado = "esperando verificación de mantenimiento"','    estado = "esperando verificación de mantenimiento; " + _audit_held')
    rep('            estado = "auditoría vigente; revisión periódica automática"','            estado = _audit_held')
    rep('"estado": estado, "auditoria_version": audit.get("version"),','"estado": estado, "auditoria_retenida": True, "auditoria_version": audit.get("version"),')
    def read_state(root,name):
        try:
            with g.directory(Path(root)) as fd:raw,_,_=g.read_at(fd,name,256*1024)
        except FileNotFoundError:return {}
        d=json.loads(raw,object_pairs_hook=g.unique_pairs)
        if not isinstance(d,dict):raise ValueError('state object')
        return d
    namespace=dict(mejora.ciclo.__globals__);namespace['_audit_held']=AUDIT_HELD
    namespace['leer']=lambda root:read_state(root,mejora.ARCHIVO)
    exec(compile(code,'<exact-periodic-report-hold-QA>','exec'),namespace)
    original_cycle=namespace['ciclo']
    def cycle(root,informe,*,ahora=None):
        try:return original_cycle(root,informe,ahora=ahora)
        except (OSError,ValueError,TypeError,g.Held):return {'estado':AUDIT_HELD,'auditoria_retenida':True}
    mejora.ciclo=cycle
    def summary(root):
        try:d=read_state(root,mejora.ARCHIVO)
        except (OSError,ValueError,TypeError,g.Held):d={}
        if d.get('version')!=mejora.NUCLEO_VERSION or d.get('auditoria_retenida') is not True:
            return 'Mejora continua: estado de auditoría actual no comprobado. '+AUDIT_HELD
        rows=d.get('cola');count=len(rows) if isinstance(rows,list) and len(rows)<=256 else 0
        return f'Mejora continua Luna {mejora.NUCLEO_VERSION}: {AUDIT_HELD} {count} tareas en la cola sin acreditar por auditoría completa actual. /capacidades distingue registros históricos de pruebas actuales.'
    mejora.resumen=summary
    def historical(root):
        # Read original persisted report directly without promoting a previous
        # row from another maintenance result. Expose bounded counts only; no
        # potentially false historic cost statement or diagnostic detail.
        try:
            d=read_state(root,audit.ARCHIVO);rows=d.get('casos')
            if not isinstance(rows,list) or len(rows)>128 or any(not isinstance(row,dict) for row in rows):raise ValueError('historical rows')
            n=sum(row.get('estado')=='ok' for row in rows)
            return f'Auditoría completa retenida. Registro histórico sin revalidar: {n} de {len(rows)} casos figuraban como ok; no acreditan el estado actual. /probar_capacidades ejecuta solo tres ensayos locales limitados.'
        except (OSError,ValueError,TypeError,g.Held):return 'Auditoría completa retenida. No hay informe histórico comprobable. /probar_capacidades ejecuta solo tres ensayos locales limitados.'
    audit.resumen=historical
