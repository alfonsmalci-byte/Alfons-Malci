"""Directed managed PDF entry gate, synthetic only; no owner files or providers."""
import hashlib,json,os,sys,shutil,tempfile,types
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from adaptive_managed_maintenance_qa import ManagedPolicy,make_policy,save_policy,verified_imports
import adaptive_lifecycle_seal_qa as g
from pdf_binding_qa import bind,known,MAP_PIN,PACKAGE_PIN,ReaderHeld
source,authority,package=map(lambda p:Path(p).resolve(strict=True),sys.argv[1:4])
native='--native' in sys.argv[4:]
runtime_env=None
if native:
    assert os.getuid()>=10000 and sys.version_info[:3]==(3,14,11)
    assert os.environ['LUNA_QA_APP_PREFIX']=='/data/data/com.termux/files/usr'
    prefix=Path(os.environ['PREFIX'])
    runtime_env={'PREFIX':str(prefix),'LUNA_QA_APP_PREFIX':os.environ['LUNA_QA_APP_PREFIX'],'PATH':str(prefix/'bin')+':/data/data/com.termux/files/usr/bin:/system/bin','LD_LIBRARY_PATH':str(prefix/'lib')+':/data/data/com.termux/files/usr/lib'}
sha=lambda b:hashlib.sha256(b).hexdigest()
raw=known(authority/'product-map.json',MAP_PIN,65536);expected=json.loads(raw);assert len(expected)==206
assert {p.name:sha(p.read_bytes()) for p in source.iterdir()}==expected
fixture=types.ModuleType('_pinned_pdf_fixture');exec(compile(known(authority/'pdf_fixture_qa.py','88e656345ec5723550604fe1ac3a0f0946022ff937ca04eca0f1c2dc0a37d669',16384),'<pdf fixture>','exec'),fixture.__dict__)
pdf=fixture.make_pdf([fixture.content(b'PRICE 87 EUR')],False)
with tempfile.TemporaryDirectory(prefix='luna-pdf-managed-fixture.',dir=here) as d:
    base=Path(d);root=base/'root';root.mkdir(mode=0o700);work=base/'work';work.mkdir(mode=0o700)
    seal=root/g.SEALS[0];seal.mkdir(mode=0o700);tx=root/'policy';tx.mkdir(mode=0o700)
    for n,h in expected.items():
        b=(source/n).read_bytes();assert sha(b)==h
        for dst in (root/n,seal/n):
            with dst.open('xb') as f:f.write(b)
            dst.chmod(0o600)
    def put(path,data):
        with g.directory(path.parent) as fd:g.write_private_new(fd,path.name,data)
    put(seal/'manifest.json',g.json_bytes({'version':'8.0.44','creado':'synthetic QA','files':expected}))
    policy_path=tx/'policy.json';pin=save_policy(policy_path,make_policy(expected,{},PACKAGE_PIN,None,{n:0o600 for n in expected}))
    pol=ManagedPolicy.load(root,policy_path,pin,PACKAGE_PIN)
    assert pol.ready()
    def refuse_bind():
        try:bind(pol,policy_path,'0'*64,authority,package,work,runtime_env=runtime_env)
        except (ReaderHeld,g.Held):print('WRONG_POLICY_PIN_REFUSED')
        else:raise AssertionError('policy pin accepted')
    refuse_bind()
    reader=bind(pol,policy_path,pin,authority,package,work,runtime_env=runtime_env)
    with verified_imports(pol) as finder:
        from telegram_luna import extraer_texto_documento,LunaError
        from luna_auditoria_capacidades import pdf as pdf_audit
        def read(b=pdf):return extraer_texto_documento(b,'synthetic.pdf','application/pdf',lector_pdf=reader)
        def refused(label,b=pdf):
            try:read(b)
            except LunaError as exc:
                assert 'ReaderHeld' in str(exc),str(exc)
                assert not list(work.iterdir())
                print(label,flush=True)
            else:raise AssertionError('unsafe admitted '+label)
        assert read()=='PRICE 87 EUR';assert not list(work.iterdir());print('MANAGED_REAL_PRODUCT_PDF_PASS',flush=True)
        assert pdf_audit(root,lector_pdf=reader)=='PDF sintético extraído';print('ACTUAL_AUDIT_PDF_PASS',flush=True)
        refused('MANAGED_INVALID_PDF_REFUSED',b'%PDF-1.7\ninvalid\n%%EOF')
        extra=package/'pypdf/extra-dir';extra.mkdir(mode=0o700)
        try:
            (extra/'nested-empty').mkdir(mode=0o700)
            refused('MANAGED_EXACT_PACKAGE_EXTRA_DIR_REFUSED')
        finally:
            (extra/'nested-empty').rmdir();extra.rmdir()
        live=root/'luna_recursos.py';b=live.read_bytes()
        try:
            live.write_bytes(b+b'\n')
            refused('MANAGED_PRODUCT_CHANGE_REFUSED')
        finally:live.write_bytes(b)
        journal=root/g.JOURNAL
        try:
            put(journal,b'{}')
            refused('MANAGED_PENDING_REFUSED')
        finally:journal.unlink()
        assert pol.ready() and read()=='PRICE 87 EUR' and not list(work.iterdir())
        assert 'telegram_luna.py' in finder.loaded and 'luna_auditoria_capacidades.py' in finder.loaded
        print('MANAGED_PDF_RESTORED_EXACT_PASS',len(finder.loaded),flush=True)
    assert {p.name:sha(p.read_bytes()) for p in source.iterdir()}==expected
    print('MANAGED_PDF_GATE_PASS',flush=True)
