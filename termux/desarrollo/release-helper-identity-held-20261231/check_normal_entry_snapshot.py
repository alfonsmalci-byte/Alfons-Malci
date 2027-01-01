"""Directed execution of exact receipt read/entry execution fragments; no product state."""
import ast, hashlib, pathlib, runpy, sys, tempfile, types
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
HERE=Path(__file__).parent
PINS={
 'baseline/normal_maintenance_worker_qa.py':'717270889f6623624abceca754319de8ef482abf091e4c0443b84743f77b14df',
 'baseline/normal_telegram_worker_qa.py':'aee96071df77f512135ea401d942eeb6dcc109e127101dc3511dfec0281c4873',
 'candidate/normal_maintenance_worker_qa.py':'a8f8adfd437d2129465c7e55d6096ce7cdf164da1f5a7733eaa61bc1c4d95eef',
 'candidate/normal_telegram_worker_qa.py':'0889bba30ffcfd0d7796758f099484ecbd8733662595dc0039d1dfff5a1bfde9',
}
def sha(data): return hashlib.sha256(data).hexdigest()
def require(ok, detail):
    if not ok: raise ValueError(detail)
def chunks(name):
    raw=(HERE/name).read_bytes()
    assert sha(raw)==PINS[name]
    top=ast.parse(raw)
    body=next(x.body for x in top.body if isinstance(x,ast.Try))
    def is_call(x, name):
        return isinstance(x,ast.Expr) and isinstance(x.value,ast.Call) and isinstance(x.value.func,ast.Name) and x.value.func.id==name
    first=next(i for i,x in enumerate(body) if isinstance(x,ast.Assign) and isinstance(x.targets[0],ast.Name) and x.targets[0].id=='entry')
    end=next(i for i in range(first,len(body)) if is_call(body[i],'require') and isinstance(body[i].value.args[-1],ast.Constant) and body[i].value.args[-1].value=='worker pin')
    begin=next(i for i,x in enumerate(body) if isinstance(x,ast.Assign) and isinstance(x.targets[0],ast.Attribute) and ast.unparse(x.targets[0])=='sys.argv')
    finish=next(i for i in range(begin,len(body)) if is_call(body[i],'closure'))
    return tuple(compile(ast.Module(body=b,type_ignores=[]),name,'exec',dont_inherit=True) for b in (body[first:end+1],body[begin:finish]))
def check(variant,worker,phase,change):
    pre,launch=chunks(f'{variant}/normal_{worker}_worker_qa.py')
    original_main=sys.modules['__main__']; original_argv=sys.argv
    with tempfile.TemporaryDirectory() as t:
        here=Path(t); root=here/'root'; base=here/'base'
        file=here/('normal_maintenance_entry_qa.py' if worker=='maintenance' else 'test_old_normal.py' if phase=='rollback' else 'test_new_normal.py')
        marker=here/'executed'
        # No product/private data: inert local marker, main role/argv and pause verified.
        expected=[str(file),str(root),'resume'] if phase=='rollback' else [str(file),'synthetic-policy',str(base)] if worker=='maintenance' else [str(file),'synthetic-policy']
        src=f"import sys\nfrom pathlib import Path\nassert __name__=='__main__' and __file__=={str(file)!r}\nassert sys.argv=={expected!r}\nassert sys.modules['__main__'].__dict__ is globals()\nQA_PAUSE()\nPath({str(marker)!r}).write_text('ORIGINAL')\n"
        if change=='raise': src+="raise RuntimeError('inert failure')\n"
        raw=src.encode(); file.write_bytes(raw if change!='badpin' else b"raise AssertionError('not admitted')\n")
        count=[]
        ns=dict(here=here,root=root,base=base,sys=sys,runpy=runpy,types=types,require=require,sha=sha,doc={'worker':sha(raw),'phase':phase,'policy_pin':'synthetic-policy'},source='old' if phase=='rollback' else 'new',pause=lambda: count.append(1))
        try:
            if change=='badpin':
                try:exec(pre,ns)
                except ValueError as exc:assert str(exc)=='worker pin'
                else:raise AssertionError('invalid pin accepted')
                assert not marker.exists() and not count;return 'rejected'
            exec(pre,ns)
            if change=='replace':
                # Simulated replacement exactly between admission and execution.
                tmp=here/'replaced';tmp.write_text(f"from pathlib import Path\nPath({str(marker)!r}).write_text('REPLACED')\n");tmp.replace(file)
            if change=='raise':
                try:exec(launch,ns)
                except RuntimeError as err:assert str(err)=='inert failure'
                else:raise AssertionError('expected failure')
            else:exec(launch,ns)
            assert sys.modules['__main__'] is original_main
            outcome=marker.read_text()
            expected_marker='REPLACED' if variant=='baseline' and change=='replace' else 'ORIGINAL'
            assert outcome==expected_marker and count==([] if expected_marker=='REPLACED' else [1])
            return outcome
        finally:
            sys.argv=original_argv
for worker,phase in [('maintenance','commit'),('telegram','commit'),('telegram','rollback')]:
    for v in ('baseline','candidate'):
        for c in ('clean','replace','badpin','raise'):
            print(v,worker,phase,c,check(v,worker,phase,c))
print('DIRECTED_NORMAL_ENTRY_SNAPSHOT_CONTRAST_24_PASS')
