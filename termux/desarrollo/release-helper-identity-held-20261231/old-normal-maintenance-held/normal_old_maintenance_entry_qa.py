"""HELD native old normal cycle after actual authenticated rollback."""
import os,sys,json,hashlib,fcntl,re
from pathlib import Path
root=Path.home();base=Path(sys.argv[2]);here=Path(__file__).parent.resolve()
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and root.name.startswith('luna-old-normal-home.') and base.name.startswith('luna-maintenance-normal-qa.')
assert root.resolve()==root and base.resolve()==base and 'QA_OLD_VERIFY' in globals() and 'QA_OLD_PROFILE' in globals() and 'QA_OLD_ADAPTER' in globals()
profile=QA_OLD_PROFILE;verify=QA_OLD_VERIFY;q=QA_OLD_ADAPTER
assert verify();managed=profile['managed_old'];extras=profile['preserved_top'];assert len(managed)==112
finder=q.OldFinder(root,managed,extras);assert not any(not p or Path(p).resolve()==root or root in Path(p).resolve().parents for p in sys.path)
sys.meta_path.insert(0,finder)
try:
    import automejora_luna as m,luna_curiosidad as cur,luna_objetivos as obj,luna_ciclos as cyc
    assert m.version_directorio(root)=='8.0.43' and verify()
    before={n:(root/n).read_bytes() for n in ('.telegram_owner','memoria_telegram_offset.json','memoria_telegram.json')};old=json.loads((root/'recuerdos_luna.json').read_text());assert old['extra']=='conservar'
    Bound,execute,calls=q.bound_old(m,managed,extras,root,base,verify,pause=QA_PAUSE)
    class Recording:
        def __init__(self):self.messages=[]
        def enviar(self,text):self.messages.append(text);return True
    sender=Recording();system=Bound(root,prefix=base/'absent-service-prefix',python=sys.executable,ejecutor=execute,notificador=sender)
    assert 'pausadas' in cur.Curiosidad(root).agregar('pausa')
    objective=obj.Objetivos(root);s=objective.crear('calcular 17+35*2');ident=re.search(r'Objetivo #([0-9]+)',s).group(1);objective.control('autorizar',ident)
    c=cyc.Ciclos(root);c.proponer('13*17','Resultado local: 221')
    with system._old_open_lock() as stream:
        fcntl.flock(stream.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        assert 'omitido' in system.ciclo(avisar=False) and not calls
    r=system.ciclo(avisar=False,forzar_verificacion=True)
    assert r['modo_verificacion']=='completas' and calls==[0] and 'superadas' in r['agentes']['verificacion'] and '87' in objective.estado(ident),r
    assert 'pausa solicitada' in r['curiosidad'] and c.recuperar('13*17')=='Resultado local: 221'
    r2=system.ciclo(avisar=False);assert r2['modo_verificacion']=='reutilizadas' and calls==[0] and 'completado; 2/2' in objective.estado(ident),r2
    assert 'pausa solicitada' in r2['curiosidad'] and not sender.messages and verify() and {n:(root/n).read_bytes() for n in before}==before
    assert json.loads((root/'recuerdos_luna.json').read_text())['extra']=='conservar' and not set(finder.loaded)&set(extras) and not any(n.startswith('test_') for n in finder.loaded)
    assert json.loads((root/'estado_automejora.json').read_text())['modo_verificacion']=='reutilizadas'
    print('OLD_REAL_TWO_CYCLES_CURATED_VERIFIER_OBJECTIVE_CACHE_MAP_PASS',len(finder.loaded),flush=True)
finally:
    sys.meta_path.remove(finder)
