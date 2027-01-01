"""Derive isolated test-only transport from exact reviewed public helper.

Only trust root and DNS/socket destination differ. Real product HTTPS request,
certificate hostname verification, framing, redirect and body guard unchanged.
Never imported from production binder or distributed as a production route.
"""
from pathlib import Path
import hashlib,re
def sha(x):return hashlib.sha256(x).hexdigest()
def build_fixture(parent,child,cert):
    old='e356a5219f234da64b8589947e3a6f1ed9fc0906358c8d354d804bf3c0ff2f12'
    assert sha(parent)== 'fb5f1d49f43d709f0636a635afc25ae0b38be2458df886703ec4faed4082c952'
    assert sha(child)=='f62507a63b42574c39dbefffe203f7548241e029fd6735b8e5eeb8959fd7e849'
    assert cert.count(b'-----BEGIN CERTIFICATE-----')==1 and cert.count(b'-----END CERTIFICATE-----')==1
    t=child.decode().replace(old,sha(cert))
    t=t.replace("len(blocks)!=113","len(blocks)!=1").replace(")!=113",")!=1").replace("len(expected)!=113","len(expected)!=1").replace("['x509_ca']!=113","['x509_ca']!=1")
    anchor="    return req,n,w\n"
    assert t.count(anchor)==1
    t=t.replace(anchor,'''    # Synthetic local test endpoint, no DNS or alternative destination.
    def fixture_destino(url):
        p=n.validar_url_inline(url)
        if p.hostname!='inline.example.invalid':raise n.NavegacionError('fixture origin')
        return p,'inline.example.invalid',443,[(socket.AF_INET,socket.SOCK_STREAM,socket.IPPROTO_TCP,'',('127.0.0.1',8443))]
    n.destino=fixture_destino
'''+anchor)
    t=t.replace("a[1] not in (80,443)","a[1]!=8443").replace("if not p.is_global or p.is_reserved or p.is_multicast:raise OSError(\"non-public IP denied\")","if str(p)!='127.0.0.1':raise OSError(\"fixture-only IP\")")
    assert "fixture-only IP" in t and "!=113" not in t and "LUNA_QA_APP_PREFIX" in t
    new_child=t.encode()
    new_parent=parent.decode().replace(old,sha(cert)).replace(sha(child),sha(new_child)).encode()
    return new_parent,new_child
