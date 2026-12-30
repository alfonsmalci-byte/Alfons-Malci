"""Authenticated binding of known adaptive bytes to identity migration.
No production entry point. Profile is local-only, bound to existing HMAC anchor.
"""
from pathlib import Path
import json
import adaptive_managed_stage_qa as s
import adaptive_actual_descriptor_qa as d
import adaptive_lifecycle_seal_qa as g
import adaptive_code_transaction_qa as tx
class Held(RuntimeError):pass

def catalog():
    # Payload is exact and already pinned; use the companion map only after
    # checking its cryptographic identity, not a local mutable JSON claim.
    with g.directory(Path(__file__).parent) as fd:raw,_,_=g.read_at(fd,'map.json',g.MAX_MANIFEST)
    if s.sha(raw)!=s.NEW_PIN_MAP:raise Held('adaptive map pin')
    value=json.loads(raw,object_pairs_hook=g.unique_pairs)
    if set(value)!={'old','new'} or len(value['old'])!=112 or len(value['new'])!=206:raise Held('adaptive map shape')
    return value['old'],value['new']

def validate(p):
    old,new=catalog()
    if type(p) is not dict or set(p)!={'schema','package','managed_old','managed_new','preserved_top','old_seals'} or p['schema']!=1 or p['package']!=s.DELTA_PIN or p['package']!=tx.PACKAGE_PIN:raise Held('adaptation profile')
    a,b,e=g.check_policy(p['managed_old'],p['managed_new'],p['preserved_top'])
    if set(a)!=set(old) or set(b)!=set(new):raise Held('adaptation map shape')
    for n,h in a.items():
        if h!=old[n] and h not in d.VARIANTS.get(n,()):raise Held('unknown old variant')
    expected={n:(a[n] if n in old and old[n]==h else h) for n,h in new.items()}
    if b!=expected:raise Held('adaptation target drift')
    if any(h not in d.EXTRAS.get(n,()) for n,h in e.items()):raise Held('unknown preserved role')
    seals=p['old_seals']
    if type(seals) is not dict or set(seals)!=set(g.SEALS) or seals[g.SEALS[0]] is None:raise Held('adaptation seals')
    for role,receipt in seals.items():
        if receipt is None:continue
        if type(receipt) is not dict or set(receipt)!={'version','root_mode','dirs','files'} or 'manifest.json' not in receipt['files'] or receipt['dirs']:raise Held('adaptation seal paths')
        if role==g.SEALS[0] and receipt['version']!='8.0.43':raise Held('adaptation seal version')
        for n,v in receipt['files'].items():
            if type(v) is not dict or set(v)!={'size','sha256','mode'} or not isinstance(v['sha256'],str):raise Held('adaptation seal schema')
            if n!='manifest.json' and not d.safe_legacy_relative(n,v['sha256'],old,new,previous=role!=g.SEALS[0]):raise Held('unknown seal path')
    active=seals[g.SEALS[0]]['files']
    if any(active.get(n,{}).get('sha256')!=h for n,h in {**a,**e}.items()):raise Held('adaptation seal coverage')
    return a,b,e,seals

def make(desc):
    if type(desc) is not d.Descriptor or desc.pin!=d.descriptor_pin(desc) or desc.package!=s.DELTA_PIN:raise Held('adaptation descriptor')
    p={'schema':1,'package':desc.package,'managed_old':dict(desc.stage.managed_old),'managed_new':dict(desc.stage.managed_new),'preserved_top':dict(desc.stage.preserved_top),'old_seals':desc.old_seals}
    validate(p)
    return p

def pin(p):
    validate(p)
    return g.sha(g.json_bytes(p))

def verify_phase(root,p,phase):
    old,new,extra,seals=validate(p);canonical_old,canonical_new=catalog()
    root=Path(root)
    if phase not in ('commit','rollback'):raise Held('adaptation phase')
    plan=tx.read_plan(root/tx.TXN)
    # After code release the journal is gone. Plan must still exist, pinned to
    # this payload. Verify actual top and both seals before identity release.
    if plan['package']!=p['package']:raise Held('adaptation plan package')
    expected={**(new if phase=='commit' else old),**extra}
    with g.directory(root) as fd:
        if s.code_names(fd)!=set(expected):raise Held('adaptation executable map scope')
        top=g.top_snapshot(root,allowed=expected)
        if {n:x['sha256'] for n,x in top.items()}!=expected:raise Held('adaptation executable map bytes')
        old_modes={n:seals[g.SEALS[0]]['files'][n]['mode'] for n in set(old)|set(extra)}
        expected_modes={n:old_modes.get(n,0o600) for n in expected}
        if {n:x['mode'] for n,x in top.items()}!=expected_modes:raise Held('adaptation executable map mode')
        prior,_=d.checked_tree(fd,g.SEALS[1],canonical_old,canonical_new)
        if prior!=seals[g.SEALS[1]]:raise Held('adaptation previous seal')
        if phase=='rollback':
            active,_=d.checked_tree(fd,g.SEALS[0],canonical_old,canonical_new,active=True)
            if active!=seals[g.SEALS[0]]:raise Held('adaptation old seal')
        else:
            active,listed=d.checked_tree(fd,g.SEALS[0],new,new,active=True,active_version='8.0.44')
            if listed!=new or active!=plan['new_seals'][g.SEALS[0]] or prior!=plan['new_seals'][g.SEALS[1]] or any(active['files'][n]['mode']!=expected_modes[n] for n in new):raise Held('adaptation new seal')
    return True

def verify_managed_policy(policy):
    old,new=catalog()
    if set(policy.managed)!=set(new):raise Held("adapted managed policy scope")
    for n,h in policy.managed.items():
        if h!=new[n] and not (old.get(n)==new[n] and h in d.VARIANTS.get(n,())):
            raise Held("adapted managed policy bytes")
    if any(h not in d.EXTRAS.get(n,()) for n,h in policy.preserved.items()):raise Held("adapted preserved policy bytes")
    return policy.ready()
