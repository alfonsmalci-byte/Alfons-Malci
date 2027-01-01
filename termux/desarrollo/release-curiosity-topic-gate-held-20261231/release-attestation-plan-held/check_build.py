"""Reproducible zip gate, no signing or installation; disposable git objects."""
import tempfile,subprocess,os,json,io,zipfile,copy
from pathlib import Path
from build_public_bundle import *
import sys
fixtures=Path(sys.argv[1]).resolve(strict=True) if len(sys.argv)==2 else Path(__file__).resolve().parent.parent/'quickjs-inline-held'
with tempfile.TemporaryDirectory(prefix='luna-public-tar-held.') as t:
    root=Path(t);subprocess.run(['/usr/bin/git','init','-q',str(root)],check=True)
    env={**os.environ,'GIT_AUTHOR_NAME':'QA','GIT_AUTHOR_EMAIL':'qa@example.invalid','GIT_COMMITTER_NAME':'QA','GIT_COMMITTER_EMAIL':'qa@example.invalid','GIT_AUTHOR_DATE':'2027-01-01T00:00:00Z','GIT_COMMITTER_DATE':'2027-01-01T00:00:00Z'}
    def run(*a):return subprocess.check_output(['/usr/bin/git','-C',str(root),*a],env=env)
    paths=[]
    for name in ('luna_public_inline_js.c','public_inline_reader_held.py','check_inline_real.py','QUICKJS-LICENSE'):
        f=root/'termux/desarrollo/qa'/name;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes((fixtures/name).read_bytes());paths.append(f)
    # Test that nonpublic/private data is not captured even if present in git.
    private=root/'private-placeholder';private.write_bytes(b'QA synthetic excluded')
    run('add','.');run('commit','-qm','QA disposable');commit=run('rev-parse','HEAD').decode().strip()
    m={'schema':'LUNA-PUBLIC-SOURCE-BUNDLE-HELD-V1','commit':commit,'files':[{'path':str(x.relative_to(root)),'size':x.stat().st_size,'sha256':sha(x.read_bytes()),'mode':'100644'} for x in sorted(paths)]}
    raw=lambda d:json.dumps(d,sort_keys=True,separators=(',',':')).encode()
    a=build(root,raw(m));assert a==build(root,raw(m))
    paths[0].write_bytes(b'QA shadow working copy')
    assert a==build(root,raw(m))
    z=zipfile.ZipFile(io.BytesIO(a));assert z.namelist()==[x['path'] for x in m['files']]+['LUNA-PUBLIC-MANIFEST-HELD.json'] and z.testzip() is None
    tests=[]
    q=copy.deepcopy(m);q['files'][0]['sha256']='0'*64;tests.append(q)
    q=copy.deepcopy(m);q['files'][0]['size']+=1;tests.append(q)
    q=copy.deepcopy(m);q['files'][0]['mode']='100755';tests.append(q)
    q=copy.deepcopy(m);q['files'][0]['path']='private-placeholder';tests.append(q)
    q=copy.deepcopy(m);q['files'][0]['path']='termux/desarrollo/qa/../../private-placeholder';tests.append(q)
    q=copy.deepcopy(m);q['files'].insert(0,q['files'][0]);tests.append(q)
    q=copy.deepcopy(m);q['commit']='0'*40;tests.append(q)
    for q in tests:
        try:build(root,raw(q))
        except (Held,subprocess.CalledProcessError):pass
        else:raise AssertionError('unsafe bundle passed')
    print('PUBLIC_BUNDLE_REPRODUCIBLE_PASS FILES=4 HELD=7 WORKTREE_NOT_USED EXCLUDED_NO_PRIVATE',len(a),sha(a))
