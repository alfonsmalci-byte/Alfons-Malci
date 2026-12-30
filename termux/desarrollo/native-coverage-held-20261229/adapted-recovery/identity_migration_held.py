"""Private HELD QA transaction for the legacy Telegram identity/receipt.
Only synthetic fixtures; no CLI, production authorization or install path.
Caller supplies independently authenticated closure/snapshot in the lab.
"""
import os,json,hmac,hashlib,stat,re
from pathlib import Path
import adaptive_lifecycle_seal_qa as g
import triple_fence_held_qa as fence
import luna_entrega_telegram as ent
import luna_historial_guard as hist
import telegram_luna as telegram
import adaptive_identity_profile_qa as ap
MARK='.luna_synthetic_fixture_ONLY'
MARK_RAW=b'LUNA_ADAPTIVE_QA_SYNTHETIC_20261228\n'
TX='.luna_identity_migration_HELD_QA'
JOURNAL='.luna_manual_lifecycle_qa.json'
OWNER='.telegram_owner'
CURSOR='memoria_telegram_offset.json'
HISTORY='memoria_telegram.json'
RESERVE=hist.RESERVE_NAME
NAMES=(OWNER,CURSOR,HISTORY,RESERVE)
OLD_PIN='b5e40334be8faae3162792cc6f72abf04d43d3869f125844f0ba2afac54ca808'
NEW_PIN='1a6c138bae69371cb35859ee44323f43f2194dd3bbead76e2e3944a767fca684'
NEW_MAP_PIN='b4186904c5cb9796253b75995dc2cf8bd5ab64624734a17422de4833d8207368'
OLD_MAP_PIN='81cbfa9eec073cac1e77ce515b116974d760ade234bea1b3e735ef491c570614'
class Held(RuntimeError):pass
def canon(d):return json.dumps(d,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def snapshot(root):
    root=Path(root)
    with g.directory(root) as fd:
        mark,mode,_=g.read_at(fd,MARK,64)
        if mark!=MARK_RAW or mode!=0o600:raise Held('synthetic fixture only')
        result={}
        for n in NAMES:
            try:raw,mode,st=g.read_at(fd,n, hist.RESERVE_LIMIT if n==RESERVE else hist.LIMIT if n==HISTORY else 32)
            except FileNotFoundError:
                if n!=RESERVE:raise Held('missing prior identity')
                result[n]=None;continue
            if mode!=0o600:raise Held('not private')
            result[n]=sha(raw)
            if n==OWNER:
                if re.fullmatch(rb'[1-9][0-9]{0,18}\n?',raw) is None or int(raw)>ent.MAX_ID:raise Held('owner invalid')
                owner=int(raw)
            elif n==CURSOR:
                cursor=ent._offset(raw)
                if cursor is None:raise Held('legacy cursor invalid')
            elif n==HISTORY:
                hist.parse(raw);history=sha(raw)
            else:
                record=hist.validate_reserve(raw)
                if record[1]!=history:raise Held('history reserve unresolved')
        return {'files':result,'root':list(fence.inode(os.fstat(fd))),'owner':owner,'cursor':cursor}
def code_map(path):
    return {n:x['sha256'] for n,x in g.top_snapshot(path).items()}
def code_phase(root,a,phase,profile=None):
    if a["schema"]==2:
        if a["adaptation_pin"]!=ap.pin(profile):raise Held("adaptation anchor pin")
        return ap.verify_phase(root,profile,phase)
    if a['code_mode']=='separate':return
    if not (root/'.luna_adaptive_code_HELD_QA'/'plan.json').is_file():raise Held('outer transaction plan missing')
    expected=code_map(Path(telegram.__file__).parent) if phase=='commit' else code_map(root)
    if phase=='rollback' and sha(canon(expected))!=OLD_MAP_PIN:raise Held('old map mismatch')
    if code_map(root)!=expected:raise Held('outer code phase mismatch')
    seal=g.tree_snapshot(root/g.SEALS[0],want_version='8.0.44' if phase=='commit' else '8.0.43')
    if set(seal['files'])!=set(expected)|{'manifest.json'} or any(seal['files'][n]['sha256']!=v for n,v in expected.items()):raise Held('outer seal mismatch')
def auth(root,raw,tag,key,verify,profile=None):
    verify()
    if type(raw) is not bytes or len(raw)>10000 or type(tag) is not bytes or not hmac.compare_digest(hmac.digest(key,raw,'sha256'),tag):raise Held('anchor authentication')
    a=json.loads(raw,object_pairs_hook=g.unique_pairs)
    base={'schema','snapshot','bot','closed','empty_cursor','old_pin','new_pin','new_map_pin','old_map_pin','code_mode'}
    if canon(a)!=raw or a.get('closed') is not True:raise Held('anchor schema/closure')
    if a.get('schema')==1:
        if set(a)!=base or profile is not None:raise Held('anchor schema/closure')
    elif a.get('schema')==2:
        if set(a)!=base|{'adaptation_pin'} or a.get('code_mode')!='adapted' or not isinstance(profile,dict) or a['adaptation_pin']!=ap.pin(profile):raise Held('adaptation anchor pin')
    else:raise Held('anchor schema/closure')
    if a['old_pin']!=OLD_PIN or a['new_pin']!=NEW_PIN or sha(Path(telegram.__file__).read_bytes())!=NEW_PIN:raise Held('source pin')
    if a['code_mode'] not in (('separate','composed') if a['schema']==1 else ('adapted',)) or a['old_map_pin']!=OLD_MAP_PIN or a['new_map_pin']!=NEW_MAP_PIN or sha(canon(code_map(Path(telegram.__file__).parent)))!=NEW_MAP_PIN:raise Held('new source map')
    if type(a['bot']) is not int or not 0<a['bot']<=ent.MAX_ID:raise Held('bot id')
    if a['snapshot']!=snapshot(root):raise Held('snapshot mismatch')
    # No proof of drained old queue => no migration release or fabricated
    # empty-queue clock. Old cursor after an ambiguous effect is insufficient.
    if type(a['empty_cursor']) is not int or a['empty_cursor']!=a['snapshot']['cursor']:raise Held('old queue boundary unproved')
    verify()
    return a
def receipt(a):
    s=ent._fresh();s.update(bot=a['bot'],cursor=a['snapshot']['cursor'],cola_vacia=True)
    ent._validate(s);return canon(s)
def exact(root,n,expected):
    with g.directory(root) as fd:
        try:b,m,_=g.read_at(fd,n,max(len(expected),1)+1)
        except FileNotFoundError:return False
        if b!=expected or m!=0o600:raise Held('unexpected transaction bytes')
    return True
def absent(root,n):
    if os.path.lexists(Path(root)/n):raise Held('unexpected existing path')
def relocate(src,name,dst,target,raw):
    if not exact(src,name,raw):raise Held('missing expected file')
    absent(dst,target)
    with g.directory(src) as sf,g.directory(dst) as df:g.move_noreplace(sf,name,df,target)
    if not exact(dst,target,raw):raise Held('publication not verified')
def begin(root,raw,tag,key,verify,checkpoint=lambda _:None,*,profile=None):
    root=Path(root);a=auth(root,raw,tag,key,verify,profile)
    tx=root/TX;absent(root,TX);absent(root,JOURNAL);absent(root,ent.ARCHIVO)
    with g.directory(root) as fd:os.mkdir(TX,0o700,dir_fd=fd);os.fsync(fd)
    journal=canon({'schema':1,'anchor_sha':sha(raw),'receipt_sha':sha(receipt(a))})
    with g.directory(tx) as fd:
        g.write_private_new(fd,'plan',journal)
        g.write_private_new(fd,'prepared',receipt(a))
        g.write_private_new(fd,'pending-journal',journal)
    auth(root,raw,tag,key,verify,profile);relocate(tx,'pending-journal',root,JOURNAL,journal);verify()
    checkpoint('journal_durable')
def pending(root,raw,tag,key,verify,*,profile=None):
    a=auth(root,raw,tag,key,verify,profile);tx=Path(root)/TX;r=receipt(a)
    journal=canon({'schema':1,'anchor_sha':sha(raw),'receipt_sha':sha(r)})
    if not exact(tx,'plan',journal) or not exact(root,JOURNAL,journal):raise Held('no pending journal')
    absent(tx,'committed');absent(tx,'rolledback')
    return tx,r,journal
def apply(root,raw,tag,key,verify,checkpoint=lambda _:None,*,profile=None):
    root=Path(root);tx,r,j=pending(root,raw,tag,key,verify,profile=profile)
    # A process death after the rename has an exact recoverable endpoint.
    if not exact(root,ent.ARCHIVO,r):
        relocate(tx,'prepared',root,ent.ARCHIVO,r)
        checkpoint('receipt_published')
    elif os.path.lexists(tx/'prepared'):raise Held('ambiguous receipt copies')
    pending(root,raw,tag,key,verify,profile=profile)
def finish(root,raw,tag,key,verify,phase,checkpoint=lambda _:None,*,profile=None):
    root=Path(root);tx,r,j=pending(root,raw,tag,key,verify,profile=profile)
    # This marker is the final service-admission fence. It may not be
    # removed while the exact outer code/seal transaction remains pending.
    absent(root,g.JOURNAL)
    a=auth(root,raw,tag,key,verify,profile)
    code_phase(root,a,phase,profile)
    if phase=='rollback':
        if exact(root,ent.ARCHIVO,r):
            relocate(root,ent.ARCHIVO,tx,'rolled-back-receipt',r);checkpoint('receipt_archived')
        elif not exact(tx,'prepared',r) and not exact(tx,'rolled-back-receipt',r):raise Held('receipt endpoint unknown')
        absent(root,ent.ARCHIVO);target='rolledback'
    elif phase=='commit':
        if not exact(root,ent.ARCHIVO,r):raise Held('receipt not ready')
        absent(tx,'prepared');target='committed'
    else:raise Held('phase')
    pending(root,raw,tag,key,verify,profile=profile)
    checkpoint('before_release')
    pending(root,raw,tag,key,verify,profile=profile)
    absent(root,g.JOURNAL)
    a=auth(root,raw,tag,key,verify,profile)
    code_phase(root,a,phase,profile)
    if phase=='commit' and not exact(root,ent.ARCHIVO,r):raise Held('receipt changed')
    if phase=='rollback':absent(root,ent.ARCHIVO)
    relocate(root,JOURNAL,tx,target,j);verify()
    return target
