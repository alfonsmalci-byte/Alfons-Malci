"""Android-15 native SAF preview of synthetic text, PDF text and image OCR.
No model, phone, real user file, or persisted document content.
"""
import pathlib,sys,subprocess,tempfile,time,re,base64,hashlib,zipfile
from core_rehearsal import APP,PRIVATE,adb,installed_activity,offline,read_history,restart,require_no_model_copy,edit,qa_root
from explicit_comparison_rehearsal import guest,turn
from ui_rehearsal import DOCS,click,find,need,tap,snapshot,label
DIR='/sdcard/Download/LunaPreviewQA';FOLDER='LunaPreviewQA'
DRAFT='BORRADOR_QA_NO_CAMBIAR'
TXT='LUNA TXT QA PRECIO 47 EUR';PDF='LUNA PDF QA PAGINA 1';OCR='LUNA OCR QA 47 EUROS'
DOCX='LUNA DOCX QA PRECIO 47 EUR'
NAMES={'txt':'LunaPreviewQA.txt','pdf':'LunaPreviewQA.pdf','image':'LunaPreviewQA.png','oversize':'LunaPreviewQA-Oversize.txt','docx':'LunaPreviewQA.docx','bad_docx':'LunaPreviewQA-DTD.docx'}
def make_docx(path,bad=False):
    types='<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/><Override PartName="/word/header1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.header+xml"/></Types>'
    rels='<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>'
    partrels='<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rIdStyles" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/><Relationship Id="rIdHeader" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/header" Target="header1.xml"/></Relationships>'
    ns='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
    styles='<w:styles xmlns:w="'+ns+'"><w:style w:type="character" w:styleId="HiddenBaseQA"><w:name w:val="Hidden base"/><w:rPr><w:vanish/></w:rPr></w:style><w:style w:type="character" w:styleId="HiddenInheritedQA"><w:name w:val="Hidden inherited"/><w:basedOn w:val="HiddenBaseQA"/></w:style></w:styles>'
    header='<w:hdr xmlns:w="'+ns+'"><w:p><w:r><w:t>ENCABEZADO_NO_LEIDO_QA</w:t></w:r></w:p></w:hdr>'
    declaration='<?xml version="1.0" encoding="UTF-8"?>'
    if bad:declaration+='<!DOCTYPE w:document [<!ENTITY x "NO_EXPANDIR_QA">]>'
    first='&x;' if bad else DOCX
    document=(declaration+'<w:document xmlns:w="'+ns+'" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><w:body>'
      '<w:p><w:r><w:t>'+first+'</w:t></w:r></w:p><w:p><w:r><w:t>Línea de prueba</w:t></w:r></w:p>'
      '<w:p><w:r><w:rPr><w:vanish/></w:rPr><w:t>OCULTO_DIRECTO_QA</w:t></w:r></w:p>'
      '<w:p><w:r><w:rPr><w:rStyle w:val="HiddenInheritedQA"/></w:rPr><w:t>OCULTO_HEREDADO_QA</w:t></w:r></w:p>'
      '<w:p><w:ins w:id="1" w:author="QA"><w:r><w:t>INSERCION_QA</w:t></w:r></w:ins>'
      '<w:del w:id="2" w:author="QA"><w:r><w:delText>ELIMINADO_NO_LEIDO_QA</w:delText></w:r></w:del></w:p>'
      '<w:tbl><w:tr><w:tc><w:p><w:r><w:t>Celda 5</w:t></w:r></w:p></w:tc></w:tr></w:tbl>'
      '<w:sectPr><w:headerReference w:type="default" r:id="rIdHeader"/></w:sectPr></w:body></w:document>')
    with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml',types);z.writestr('_rels/.rels',rels);z.writestr('word/document.xml',document)
        z.writestr('word/_rels/document.xml.rels',partrels);z.writestr('word/styles.xml',styles);z.writestr('word/header1.xml',header)
def make_pdf(path):
    # Nine real pages; the ninth must not be presented by the bounded native renderer.
    objects=[b'<< /Type /Catalog /Pages 2 0 R >>',b'<< /Type /Pages /Count 9 /Kids ['+b' '.join(f'{4+i*2} 0 R'.encode() for i in range(9))+b'] >>',b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>']
    for i in range(9):
        page=4+i*2;content=page+1;msg=f'LUNA PDF QA PAGINA {i+1}' if i<8 else 'PAGINA NUEVE NO LEIDA QA'
        data=f'BT /F1 24 Tf 20 100 Td ({msg}) Tj ET'.encode('ascii')
        objects.append(f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 500 180] /Resources << /Font << /F1 3 0 R >> >> /Contents {content} 0 R >>'.encode())
        objects.append(b'<< /Length '+str(len(data)).encode()+b' >>\nstream\n'+data+b'\nendstream')
    out=bytearray(b'%PDF-1.4\n');offsets=[0]
    for i,obj in enumerate(objects,1):offsets.append(len(out));out+=f'{i} 0 obj\n'.encode()+obj+b'\nendobj\n'
    xref=len(out);out+=f'xref\n0 {len(offsets)}\n0000000000 65535 f \n'.encode();out+=b''.join(f'{p:010d} 00000 n \n'.encode() for p in offsets[1:]);out+=f'trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n'.encode();path.write_bytes(out)
def create_fixtures():
    with tempfile.TemporaryDirectory() as d:
        d=pathlib.Path(d);(d/NAMES['txt']).write_text(TXT,encoding='utf-8');(d/NAMES['oversize']).write_text('X'*6001,encoding='utf-8');make_pdf(d/NAMES['pdf']);make_docx(d/NAMES['docx']);make_docx(d/NAMES['bad_docx'],bad=True)
        # Exact synthetic fixture generated in advance; no Pillow or ImageMagick on the runner.
        png=base64.b64decode((pathlib.Path(__file__).parent/'preview-ocr.png.b64').read_text().strip(),validate=True)
        assert hashlib.sha256(png).hexdigest()=='d8203d16f40a274862d30848b7e6b5127e81bd84d791400d74bb902c6b92884e'
        (d/NAMES['image']).write_bytes(png)
        adb('shell','mkdir','-p',DIR)
        for name in NAMES.values():adb('push',str(d/name),DIR+'/'+name,timeout=30)
        # Document provider discovers the actual local filesystem; no fabricated content URI.
        for name in NAMES.values():adb('shell','am','broadcast','-a','android.intent.action.MEDIA_SCANNER_SCAN_FILE','-d','file://'+DIR+'/'+name,check=False)

def unique_document_row(name,timeout):
    # DocumentsUI grid thumbnails may expose "filename, size, date" as
    # a content description, and a distinct "Preview the file filename"
    # action. Accept only the exact row or filename-comma row; never tap
    # the preview action or guess when duplicate candidates exist.
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        matches={}
        for node in snapshot():
            if node.get("package") not in DOCS or node.get("enabled")=="false":continue
            t=label(node).strip()
            if t==name or t.startswith(name+","):
                matches.setdefault(node.get("bounds",""),node)
        if len(matches)==1:return next(iter(matches.values()))
        if len(matches)>1:
            # One explicit accessible row takes precedence over separate
            # text descendants; distinct rows with the same prefix fail.
            rows={b:n for b,n in matches.items() if label(n).strip().startswith(name+",")}
            if len(rows)==1 and all(label(n).strip()==name for b,n in matches.items() if b not in rows):
                return next(iter(rows.values()))
        time.sleep(.35)
    return None

def bounds(node):
    vals=re.findall(r"\d+",node.get("bounds",""))
    if len(vals)!=4:return None
    l,t,r,b=map(int,vals)
    return (l,t,r,b) if r>l and b>t else None

def force_list_view():
    # Grid thumbnails have a separate image Preview hit target, sometimes
    # overlapping the row bounds. Switch to the actual system list first.
    switch=find(("List view",),DOCS,timeout=4)
    if switch is not None:tap(switch)
    need(("Grid view",),DOCS,timeout=10)
    print("SAF_IMAGE_SYSTEM_LIST_VIEW",flush=True)

def tap_document(name,node):
    if not name.endswith(".png"):
        tap(node);return
    current=snapshot()
    title={bounds(n):n for n in current if n.get("package") in DOCS and n.get("enabled")!="false" and n.get("text")==name and bounds(n)}
    rect=bounds(next(iter(title.values()))) if len(title)==1 else bounds(node)
    assert rect is not None,"No visible file row"
    l,t,r,b=rect
    # Target filename text if visible; otherwise middle of list row away
    # from leading thumbnail and trailing preview control. Never click
    # inside the independently labeled preview button's bounds.
    x=(l+r)//2 if len(title)==1 else l+int((r-l)*.48);y=(t+b)//2
    previews=[bounds(n) for n in current if n.get("package") in DOCS and label(n).strip()=="Preview the file "+name and bounds(n)]
    if any(a<=x<c and z<=y<d for a,z,c,d in previews):raise AssertionError("File target overlaps preview action")
    print("SAF_IMAGE_FILE_ROW_TAP",label(node),rect,(x,y),"preview_bounds",previews,flush=True)
    adb("shell","input","tap",str(x),str(y))

def select_folder(name):
    if name.endswith(".png"):force_list_view()
    n=unique_document_row(name,5)
    if n is not None:tap_document(name,n);return
    folder=find((FOLDER,),DOCS,timeout=3)
    if folder is not None:tap(folder)
    else:
        click(('Show roots','Open navigation drawer'),DOCS)
        downloads=find(('Downloads','Download'),DOCS,timeout=5)
        if downloads is not None:tap(downloads)
        else:
            product=adb('shell','getprop','ro.product.model').strip()
            root=find((product,'Internal storage','This device'),DOCS,timeout=5)
            if root is None:
                adb('shell','input','keyevent','4')
                click(('More options',),DOCS);click(('Show internal storage',),DOCS)
                click(('Show roots','Open navigation drawer'),DOCS)
                root=need((product,'Internal storage','This device'),DOCS)
            tap(root);click(('Download','Downloads'),DOCS)
        click((FOLDER,),DOCS)
    if name.endswith(".png"):force_list_view()
    n=unique_document_row(name,15)
    if n is None:raise AssertionError('Unique system document row not verified: '+name)
    tap_document(name,n)

def preview_pick(kind,name=None):
    guest();click(('Adjuntar',),{APP});click(('Leer sin añadir al chat',),{APP})
    click(({'txt':'Ver TXT local','pdf':'Ver PDF con texto local','image':'Ver texto de imagen local','docx':'Ver Word DOCX local'}[kind],),{APP})
    if kind=='pdf':click(('Elegir PDF',),{APP})
    if name is None:
        need(('Show roots','Open navigation drawer','Recent','Recientes',FOLDER),DOCS,timeout=12)
        # Back first exits a nested directory; DocumentsUI may remain.
        # Cancel only while the real picker is foreground, never back out
        # of Luna after it has returned or force-stop either app.
        for back in range(4):
            need(('Show roots','Open navigation drawer'),DOCS,timeout=8)
            adb('shell','input','keyevent','4')
            if find(('Adjuntar',),{APP},timeout=5) is not None:
                print('SAF_CANCEL_RETURNED_AFTER_BACK',back+1,flush=True)
                return
        raise AssertionError('System picker did not return after bounded Back navigation')
    select_folder(name)

def preview_text(prefix,token,partial=False):
    n=need((prefix,),{APP},timeout=45,prefix=True);s=label(n)
    assert token in s,(prefix,s[:400]);assert 'Sin modelo ni cambios en el chat o borrador' in s
    if partial:assert 'Fragmento limitado' in s and 'PAGINA NUEVE NO LEIDA QA' not in s
    else:assert 'Texto extraído' in s
    return s

def protected_draft():
    return subprocess.run(['adb','exec-out','su','0','cat',PRIVATE+'/no_backup/luna-submitted-draft.v1'],capture_output=True,check=True,timeout=15).stdout

def preserved(history,draft):
    assert read_history()==history;assert protected_draft()==draft
    assert label(edit()).strip()==DRAFT
    cached=qa_root('find '+PRIVATE+'/cache -name "luna_media_*" -type f')
    assert not cached.strip(),cached

def main(apk):
    guest();offline();assert f'package:{APP}' not in adb('shell','pm','list','packages',APP)
    create_fixtures();adb('install',str(apk),timeout=180);activity=installed_activity();restart(activity);assert not read_history()
    turn(activity,'calcula 6+7','= 13',());history=read_history();draft=protected_draft()
    tap(edit());adb('shell','input','text',DRAFT);assert label(edit()).strip()==DRAFT
    ime=adb('shell','dumpsys','input_method')
    if re.search(r'\b(?:mInputShown|mIsInputViewShown|mShowRequested)=true\b',ime) or any('inputmethod' in (n.get('package') or '') for n in snapshot()):
        adb('shell','input','keyevent','4')
    need(('Adjuntar',),{APP})
    preview_pick('docx',NAMES['docx']);shown=preview_text('Word DOCX local',DOCX)
    assert 'Línea de prueba' in shown and 'Celda 5' in shown
    assert 'Puede incluir texto oculto por el formato' in shown and 'No es una vista de Word' in shown
    assert all(t in shown for t in ('OCULTO_DIRECTO_QA','OCULTO_HEREDADO_QA','INSERCION_QA'))
    assert all(t not in shown for t in ('ELIMINADO_NO_LEIDO_QA','ENCABEZADO_NO_LEIDO_QA'))
    print('LUNA_DOCX_VISIBILITY_DISCLOSURE_PASS',flush=True)
    click(('Cerrar',),{APP});preserved(history,draft);print('LUNA_DOCX_REAL_SAF_BODY_PASS',flush=True)
    preview_pick('docx',NAMES['bad_docx']);need(('DOCX no compatible, dañado o fuera del límite local.',),{APP},timeout=20)
    assert not any(label(n).startswith('Word DOCX local') or 'NO_EXPANDIR_QA' in label(n) for n in snapshot() if n.get('package')==APP)
    preserved(history,draft);print('LUNA_DOCX_REAL_SAF_DTD_REJECT_PASS',flush=True)
    preview_pick('docx');preserved(history,draft);print('LUNA_DOCX_REAL_SAF_CANCEL_PASS',flush=True)
    preview_pick('txt',NAMES['txt']);preview_text('TXT local',TXT)
    click(('Cerrar',),{APP});preserved(history,draft);print('LUNA_READ_ONLY_ACTUAL_TXT_PASS',flush=True)
    preview_pick('pdf',NAMES['pdf']);preview_text('PDF con texto local',PDF,partial=True)
    click(('Cerrar',),{APP});preserved(history,draft);print('LUNA_READ_ONLY_ACTUAL_PDF_BOUND_PASS',flush=True)
    preview_pick('image',NAMES['image']);preview_text('OCR local de imagen',OCR)
    # Leaving the app closes the sensitive view; never put the text in saved state.
    adb('shell','input','keyevent','KEYCODE_HOME');time.sleep(.6);adb('shell','am','start','--activity-reorder-to-front','-n',activity)
    need(('Adjuntar',),{APP},timeout=20);assert find(('Lectura local sin chat',),{APP},timeout=2) is None
    preserved(history,draft);print('LUNA_READ_ONLY_ACTUAL_OCR_HOME_PASS',flush=True)
    preview_pick('txt',NAMES['oversize']);need(('El documento supera el límite local de 6000 bytes.',),{APP},timeout=20)
    preserved(history,draft);print('LUNA_READ_ONLY_OVERSIZE_NO_WRITE_PASS',flush=True)
    preview_pick('txt');preserved(history,draft);print('LUNA_READ_ONLY_CANCEL_NO_WRITE_PASS',flush=True)
    # Ordinary attachment flow remains available when the owner explicitly chooses it.
    click(('Adjuntar',),{APP});click(('Archivo TXT',),{APP});select_folder(NAMES['txt']);need(('Añadido al borrador. Revísalo antes de enviar.',),{APP},timeout=20)
    assert label(edit()).strip()==DRAFT+'\n\n'+TXT and read_history()==history and protected_draft()==draft
    restart(activity);assert read_history()==history and protected_draft()==draft;assert find(('Lectura local sin chat',),{APP},timeout=2) is None
    guest();offline();require_no_model_copy();print('LUNA_READ_ONLY_PREVIEW_REAL_SAF_PASS',flush=True);print('LUNA_DOCX_PRIVATE_PREVIEW_REGRESSIONS_PASS',flush=True)
if __name__=='__main__':
    try:main(pathlib.Path(sys.argv[1]).resolve(strict=True))
    except Exception:
        try:print('PREVIEW_UI_FAILURE_STATE',[(n.get('package'),label(n)[:160]) for n in snapshot() if label(n)][:30],flush=True)
        except Exception as diagnostic:print('PREVIEW_UI_DIAGNOSTIC_LIMIT',type(diagnostic).__name__,flush=True)
        raise
