"""HELD source-data bridge for the already proven inline/voice candidate.
Produces a new package/delta/role ledger; never installs or executes Luna.
Run in the existing isolated exact-source lab, before retargeting the launcher.
"""
import ast, hashlib, json, re, stat, sys
from pathlib import Path

OLD_SOURCE='eea5f7b5e3a65dcfee90f115e7877d3d8974399c0451d4cad97c8bf6440b8ae2'
NEW_SOURCE='a511d1e5d1574a56060cb54ffd87cfa59e3eb9a82872c8ae8d8c7e0630741e07'
OLD_PACKAGE='61283835eb6174e9d719d86b98b60558623aa391200555b10f585c1d0457a645'
OLD_DELTA='fcde5cd0c9d81865387306ec6a2b108a4ec0577c9a4c15e56229aa0952c5b4fc'
OLD_ROLES='b5124794e6b599ec6d01340a99d9d9a7856445fb72bcec08f0644e8b0c7f9d2e'
HELPER='7467380b6428ede97220f617ebb0fa31e8fa9c1c343f47423fd94c1813c44ffb'
SEAL='a294cb099ce8bc7eb899db80d6ae10f82abfd873b8f7506e1cba5ecce6e868ce'
CHANGED={'luna_navegacion.py','luna_navigator_js.py','luna_web_real.py','telegram_luna.py'}
sha=lambda b:hashlib.sha256(b).hexdigest()
canon=lambda d:json.dumps(d,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')

def unique(items):
    out=dict(items);assert len(out)==len(items),'duplicate map entry';return out

def pinned(path,pin):
    raw=path.read_bytes();assert sha(raw)==pin,path.name;return raw

def read_map(path,pin):
    raw=pinned(path,pin);m=json.loads(raw,object_pairs_hook=unique)
    assert type(m) is dict and len(m)==206 and canon(m)==raw
    assert all(re.fullmatch(r'[A-Za-z0-9_]+[.]py',n) and re.fullmatch(r'[0-9a-f]{64}',h) for n,h in m.items())
    return m

def stage_bytes(root,m,meta=()):
    assert {p.name for p in root.iterdir()}==set(m)|set(meta),'stage scope'
    data={}
    for n,h in m.items():
        p=root/n;s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_nlink==1 and 0<s.st_size<=2*1024*1024
        data[n]=pinned(p,h)
    return data

def imports(tree,operational):
    names=set()
    for node in ast.walk(tree):
        if isinstance(node,ast.Import):names.update(x.name.split('.')[0]+'.py' for x in node.names)
        elif isinstance(node,ast.ImportFrom) and node.level==0 and node.module:names.add(node.module.split('.')[0]+'.py')
    return sorted(names&operational)

def dynamic(tree):
    return [x for x in ast.walk(tree) if isinstance(x,ast.Call) and ast.unparse(x.func) in ('subprocess.run','subprocess.Popen')]

def calls(tree,name):
    return [{'file':name,'line':x.lineno,'operation':ast.unparse(x.func)} for x in dynamic(tree)]

def guard(tree):
    return any(isinstance(x,ast.If) and ast.unparse(x.test) in ("__name__ == '__main__'","'__main__' == __name__") for x in tree.body)

def retarget_roles(roles,before,after,oldbytes,newbytes):
    assert roles['canonical_product_map_sha256']==OLD_SOURCE
    assert {n:r['sha256'] for n,r in roles['roles'].items()}==before
    operational={n for n,r in roles['roles'].items() if r['role']=='operational-or-support'}
    sites=roles['dynamic_call_sites_to_review']
    for n in sorted(CHANGED):
        assert n in operational
        left,right=(ast.parse(data[n],filename=n) for data in (oldbytes,newbytes))
        previous=[s for s in sites if s['file']==n];new=calls(right,n)
        assert previous==calls(left,n),'prior dynamic inventory mismatch'
        assert [ast.dump(x) for x in dynamic(left)]==[ast.dump(x) for x in dynamic(right)],'dynamic call changed; separate review required'
        assert guard(left)==guard(right)==(n in roles['main_guard_candidates']),'main guard changed'
        for a,b in zip(previous,new):a['line']=b['line']
        direct=roles['static_direct_operational_imports']
        assert direct[n]==imports(left,operational),'prior import inventory mismatch'
        direct[n]=imports(right,operational)
        roles['roles'][n]['sha256']=after[n]
    roles['canonical_product_map_sha256']=NEW_SOURCE
    assert {n:r['sha256'] for n,r in roles['roles'].items()}==after
    return canon(roles)

def run(prior,new,closure,base,out):
    assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
    assert all(p.is_absolute() and p.resolve(strict=True)==p for p in (prior,new,closure,base))
    lab=new.parent
    assert prior==lab/'p1-curiosity-private-gate-held/fixture-stage' and new==lab/'voice-inline-stage' and closure==lab/'final-composed' and base==lab/'exact43'
    assert out==lab/'inline-voice-transition-closure' and not out.exists() and not out.is_symlink()
    before=read_map(prior.parent/'source-map.json',OLD_SOURCE);after=read_map(new/'source-map.json',NEW_SOURCE)
    assert set(before)==set(after) and {n for n in after if after[n]!=before[n]}==CHANGED
    oldbytes=stage_bytes(prior,before);newbytes=stage_bytes(new,after,('source-map.json',))
    pinned(closure/'adaptive_lifecycle_seal_qa.py',SEAL);pinned(closure/'adaptive_managed_stage_qa.py',HELPER)
    sys.path.insert(0,str(closure));import adaptive_managed_stage_qa as a;sys.path.pop(0)
    old,previous,baseid,entries=a.maps_and_delta(pinned(closure/'map.json',OLD_PACKAGE),pinned(closure/'delta.literal',OLD_DELTA))
    assert previous==before and len(old)==112
    canonical=stage_bytes(base,old)
    assert a.apply_delta_canonical(canonical,old,before,baseid,entries)==oldbytes
    delta=dict(entries)
    for n in sorted(CHANGED):
        source=newbytes[n].decode('utf-8');compile(source,n,'exec',dont_inherit=True)
        if n in old:
            delta[n]={'base':old[n],'final':after[n],'ediciones':[(0,len(a.normalize(canonical[n].decode()).splitlines(keepends=True)),source)]}
        else:
            delta[n]={'base':None,'final':after[n],'nuevo':source}
    assert all(delta[n]==v for n,v in entries.items() if n not in CHANGED)
    assert a.apply_delta_canonical(canonical,old,after,baseid,delta)==newbytes
    rawdelta=('BASES = '+repr({baseid:delta})+'\n').encode();assert len(rawdelta)<2*1024*1024
    assert ast.literal_eval(ast.parse(rawdelta.decode()).body[0].value)=={baseid:delta}
    ledger=retarget_roles(json.loads(pinned(closure/'role-ledger.json',OLD_ROLES),object_pairs_hook=unique),before,after,oldbytes,newbytes)
    outputs={'source-map.json':canon(after),'map.json':canon({'old':old,'new':after}),'delta.literal':rawdelta,'role-ledger.json':ledger}
    receipt={'held':True,'schema':'luna-inline-voice-transition-source-v1','old_source':OLD_SOURCE,'new_source':NEW_SOURCE,'source_delta':{n:[before[n],after[n]] for n in sorted(CHANGED)},'outputs':{n:sha(b) for n,b in outputs.items()}}
    out.mkdir(mode=0o700)
    for n,b in {**outputs,'composition-receipt.json':canon(receipt)}.items():
        with (out/n).open('xb') as f:f.write(b)
        (out/n).chmod(0o600)
    print('HELD_INLINE_VOICE_TRANSITION_DATA_ONLY_PASS',json.dumps(receipt,sort_keys=True),flush=True)

if __name__=='__main__':
    assert len(sys.argv)==6
    run(*map(Path,sys.argv[1:]))
