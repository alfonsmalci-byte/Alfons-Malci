"""HELD QA only: normal receipt and inherited admission gate, no production service."""
import ast,fcntl,hashlib,json,os,stat,sys,types
from pathlib import Path
AUDIT_PIN='3dcdce72aa1587448cf25d0b29ad7f0ba58fdde7a044c6f1261c5ca9be6f1985'
PACKAGE='5649c7a878ab158d755e8df768ffd4c55527c4bfdd9896758e98cf943a936c26'
LOCKS=('.luna_canal.lock','.luna_automejora.lock','.luna_telegram.lock','.luna_auditoria.lock')
TXN='.luna_adaptive_code_HELD_QA'
POLICY='managed-policy-pending.json'
FIELDS={'schema','phase','profile','profile_pin','plan_sha','policy_pin','source','root','base','bundle','gate','locks','worker','reap_sha','cursor','owner_sha','history_sha'}
class Held(ValueError):pass
def require(ok,detail):
    if not ok:raise Held(detail)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def identity(path):
    s=path.lstat();require(s.st_uid==os.getuid() and not stat.S_ISLNK(s.st_mode),'identity')
    return [s.st_dev,s.st_ino]
def private_read(g,path,limit):
    with g.directory(path.parent) as fd:raw,mode,_=g.read_at(fd,path.name,limit)
    require(mode==0o600,'receipt mode')
    return raw
def gate_check(g,base,gatefd,want):
    path=base/'admission';s=os.fstat(gatefd);g.owner_regular(s,8)
    require(stat.S_IMODE(s.st_mode)==0o600 and [s.st_dev,s.st_ino]==want==identity(path),'gate identity')
    require(os.pread(gatefd,8,0)==b'OPEN\n','gate closed')
    probe=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    try:
        require(g.ident(os.fstat(probe))==g.ident(s),'gate replaced')
        try:fcntl.flock(probe,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:pass
        else:raise Held('missing inherited admission lease')
        fcntl.flock(gatefd,fcntl.LOCK_EX|fcntl.LOCK_NB)
    finally:os.close(probe)
def normal_scope(g,root,base,bundle,policyfile,pin,releasepin,gatefd):
    # This is a separate scope; historic standalone audit fixture remains strict.
    for p,prefix in ((root,'luna-old-normal-home.'),(base,'luna-maintenance-normal-qa.'),(bundle,'luna-key-recovery-')):
        require(p.resolve(strict=True)==p and p.name.startswith(prefix) and stat.S_IMODE(p.stat().st_mode)==0o700 and p.stat().st_uid==os.getuid(),'normal fixture')
    require(len({root,base,bundle})==3 and all(a not in b.parents for a in (root,base,bundle) for b in (root,base,bundle) if a!=b),'normal roots')
    require(Path.home()==root and not (root/'.env').exists(),'fixture HOME')
    require(policyfile==root/TXN/POLICY,'normal policy path')
    raw=private_read(g,base/'release.json',1024*1024)
    require(sha(raw)==releasepin,'release pin')
    doc=json.loads(raw,object_pairs_hook=g.unique_pairs)
    require(g.json_bytes(doc)==raw and set(doc)==FIELDS and doc['schema']==1 and doc['phase']=='commit' and doc['source']=='new','normal release')
    require(doc['root']==identity(root) and doc['base']==identity(base) and doc['bundle']==identity(bundle),'release scope')
    require(doc['policy_pin']==pin and sha(private_read(g,policyfile,g.MAX_MANIFEST))==pin,'policy receipt')
    require(g.sha(g.json_bytes(doc['profile']))==doc['profile_pin'],'profile pin')
    require(sha(private_read(g,root/TXN/'plan.json',g.MAX_MANIFEST))==doc['plan_sha'],'plan pin')
    require(sha(private_read(g,bundle/'parent-reap.json',g.MAX_MANIFEST))==doc['reap_sha'],'parent reap pin')
    require(set(doc['locks'])==set(LOCKS),'lock scope')
    for lock in LOCKS:
        s=(root/lock).lstat();g.owner_regular(s,128)
        require(stat.S_IMODE(s.st_mode)==0o600 and identity(root/lock)==doc['locks'][lock],'root lock identity')
    require(not any(os.path.lexists(root/n) for n in ('.luna_adaptive_lifecycle_HELD_QA.json','.luna_manual_lifecycle_qa.json','.luna_transaccion_actualizacion.json')),'pending journal')
    require(private_read(g,root/'memoria_telegram_offset.json',128).decode()==doc['cursor'],'cursor pin')
    require(sha(private_read(g,root/'.telegram_owner',128))==doc['owner_sha'] and sha(private_read(g,root/'memoria_telegram.json',8*1024*1024))==doc['history_sha'],'owner history pin')
    gate_check(g,base,gatefd,doc['gate'])
    return doc
