"""Actual bounded engine gate. All HTML fixtures are synthetic, no owner data."""
import argparse,hashlib,os,tempfile,time
from pathlib import Path
from public_inline_reader_held import Authority,Held
def digest(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def run():
    p=argparse.ArgumentParser()
    p.add_argument('binary',type=Path);p.add_argument('sha256')
    a=p.parse_args()
    binary=a.binary.absolute()
    assert digest(binary)==a.sha256
    def html(js,extra=''):
        return '<html><head><title>Test</title></head><body><span id="r">pending</span>'+extra+'<script>'+js+'</script></body></html>'
    with tempfile.TemporaryDirectory(prefix='inline-check-') as name:
        work=Path(name).resolve()
        gate=Authority(binary,a.sha256,work)
        assert gate.preflight()
        cases=[
            (html('document.getElementById("r").textContent=String(7*13)'),None,'91'),
            (html('Promise.resolve(42).then(v=>document.getElementById("r").textContent=String(v));'),None,'42'),
            (html('document.getElementById("go").addEventListener("click",()=>document.getElementById("r").textContent="91")','<button id="go">Go</button>'),'Go','91'),
            (html('void 0','<button id="go" onclick="document.getElementById(\'r\').textContent=\'91\'">Go</button>'),'Go','91'),
        ]
        for body,click,expected in cases:
            r=gate.render(body,click)
            assert r['texto_ids']['r']==expected and r['javascript_ejecutado'] and r['clic_local_ejecutado']==bool(click)
            assert r['red_motor'] is False and r['navegador_completo'] is False and r['visibilidad_css_comprobada'] is False
        held=[
            (html('while(true){}'),None),
            (html('let a=[];while(true)a.push(new Array(65536).fill(1));'),None),
            (html('fetch("https://example.invalid")'),None),
            (html('import("os")'),None),
            (html('Atomics.wait(new Int32Array(new SharedArrayBuffer(4)),0,0)'),None),
            (html('document.createElement("div")'),None),
            (html('document.getElementById("r").style.display="none"'),None),
            (html('Promise.reject("unsupported")'),None),
            (html('void 0','<script src="https://example.invalid/x.js"></script>'),None),
            (html('void 0','<button id="go" class="hidden">Go</button>'),'Go'),
            (html('void 0','<style>button{display:none}</style><button id="go">Go</button>'),'Go'),
            (html('void 0','<button id="go">Go</button><button id="go2">Go</button>'),'Go'),
            (html('void 0','<form></form>'),None),
        ]
        for b,c in held:
            t=time.monotonic()
            try: gate.render(b,c)
            except Held:pass
            else:raise AssertionError('unsupported fixture admitted')
            assert time.monotonic()-t<4.9
        bad=Authority(binary,'0'*64,work)
        try:bad.preflight()
        except Held:pass
        else:raise AssertionError('wrong binary admitted')
        assert gate.preflight()
        assert not list(work.iterdir())
    print('LUNA_INLINE_JS_REAL_PASS=1 POSITIVE=5 HOLD=14 RECOVERY=1 NO_NETWORK=1 FULL_BROWSER=0')
if __name__=='__main__':run()
