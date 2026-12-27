import hashlib,json,sys
from pathlib import Path
root,mf,delta=map(Path,sys.argv[1:4])
assert hashlib.sha256(mf.read_bytes()).hexdigest()=="0b09512b45298e6960bf9b9f394bbf7c0aa64a59474febca46531b1ab7d4bf9e"
m=json.loads(mf.read_bytes())
expected={**m["new"]["product"],**m["new"]["test_fixture"]}
def actual():return {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in root.glob("*.py")}
assert len(expected)==204 and actual()==expected
print("DURABLE_CONTEXT_EXACT_204_PARENT_PASS",flush=True)
def once(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b,1)
p=root/"luna_entrega_telegram.py";s=p.read_text()
a="    def tomar_aviso(self,actual):\n"
s=once(s,a,delta.read_text()+a)
a='        self.d["active"]=None\n        self._save()\n'
s=once(s,a,a+'        self._context_finalized=(active["id"],active["owner"],self.d["epoca"]) if ok else None\n')
compile(s,str(p),"exec");p.write_text(s)
assert hashlib.sha256(p.read_bytes()).hexdigest()=="56df0aa24dc22533ab01067c7bf753809e97f4b60dc1348ffd0668101a059214"
p=root/"telegram_luna.py";s=p.read_text()
a='        previo=aplicacion.__dict__.pop("_local_confirmado",None) if local else None\n'
s=once(s,a,"        if local:aplicacion.__dict__.pop(\"_local_confirmado\",None)\n")
a='        registro.reservar(uid,owner,firma,fecha)\n'
s=once(s,a,'        previo=registro.tomar_contexto_local(owner,fecha) if local else None\n'+a)
a='''            scope=(registro.d["bot"],registro.d["epoca"],owner)
            now=time.monotonic()
            fact=previo[2] if (isinstance(previo,tuple) and len(previo)==3
                    and previo[0]==scope and 0<=now-previo[1]<=600) else None
            turno={"chat":owner,"message":mensaje,"previous":fact,"fact":None}
'''
s=once(s,a,'            turno={"chat":owner,"message":mensaje,"previous":previo,"fact":None}\n')
a='                aplicacion._local_confirmado=(scope,time.monotonic(),turno["fact"])\n'
s=once(s,a,'                registro.guardar_contexto_local(owner,uid,fecha,firma,turno["fact"])\n')
a='        if local:aplicacion.__dict__.pop("_local_confirmado",None)\n        raise\n'
s=once(s,a,'        if local:\n            aplicacion.__dict__.pop("_local_confirmado",None)\n            registro.olvidar_contexto_local()\n        raise\n')
a='                aplicacion.__dict__.pop("_local_confirmado",None)\n'
assert s.count(a)==3,s.count(a)
s=s.replace(a,a+'                registro.olvidar_contexto_local()\n')
a='        if not hasattr(self,"_local_turno"):self.__dict__.pop("_local_confirmado",None)\n'
s=once(s,a,'''        if not hasattr(self,"_local_turno"):
            self.__dict__.pop("_local_confirmado",None)
            reg=getattr(self,"registro_entrega",None)
            if type(reg) is RegistroEntrega:reg.olvidar_contexto_local()
''')
compile(s,str(p),"exec");p.write_text(s)
after=actual()
assert set(after)==set(expected) and {n for n in expected if after[n]!=expected[n]}=={"luna_entrega_telegram.py","telegram_luna.py"}
(root.parent/"durable-context-source-map.json").write_text(json.dumps(after,sort_keys=True))
print("DURABLE_CONTEXT_TWO_EXACT_SOURCE_DELTAS",after["luna_entrega_telegram.py"],after["telegram_luna.py"],flush=True)
