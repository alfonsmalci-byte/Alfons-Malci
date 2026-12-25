"""Real Android SAF and native protected literal comparison (synthetic data only)."""
import pathlib,sys,tempfile,time,zipfile,re
from core_rehearsal import APP,PRIVATE,adb,installed_activity,offline,read_history,restart,require_no_model_copy,edit,qa_root
from explicit_comparison_rehearsal import guest,turn
from ui_rehearsal import click,find,need,tap,snapshot,label
from docx_preview_ui_qa import create_fixtures,preview_pick,preview_text,preserved,protected_draft,NAMES,DIR,DRAFT,DOCX
CLIPPED="LunaPreviewQA-Literal-Clipped.docx"
COMPLETE="LUNA LINEA COMPLETA QA"
PARTIAL="RECORTE_QA_"+("Y"*100)
FILL="X"*5945
CUT=6000-(len(COMPLETE)+1+len(FILL)+1)
FRAGMENT=PARTIAL[:CUT]
assert 0<len(FRAGMENT)<len(PARTIAL)

def create_clipped():
    with tempfile.TemporaryDirectory() as d:
        path=pathlib.Path(d)/CLIPPED
        types='<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>'
        rels='<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>'
        doc='<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'+''.join('<w:p><w:r><w:t>'+s+'</w:t></w:r></w:p>' for s in (COMPLETE,FILL,PARTIAL))+'</w:body></w:document>'
        with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_DEFLATED) as z:
            z.writestr('[Content_Types].xml',types);z.writestr('_rels/.rels',rels);z.writestr('word/document.xml',doc)
        adb('push',str(path),DIR+'/'+CLIPPED,timeout=30)
        adb('shell','am','broadcast','-a','android.intent.action.MEDIA_SCANNER_SCAN_FILE','-d','file://'+DIR+'/'+CLIPPED,check=False)

def assert_secure_dialog():
    # The focused app window and its exact attributes, not another app or task's window.
    # No screenshot or document payload is saved in this check.
    end=time.monotonic()+12
    while time.monotonic()<end:
        out=adb('shell','dumpsys','window')
        focus=re.search(r'mCurrentFocus=Window\{([0-9a-f]+)\s+[^}]*org\.luna\.autonoma[^}]*\}',out)
        if focus:
            blocks=re.split(r'(?m)^\s*Window #\d+ Window\{',out)
            target=[b for b in blocks[1:] if b.startswith(focus.group(1)+' ')]
            if len(target)==1:
                attrs=target[0].split('mAttrs=',1)[1][:1200] if 'mAttrs=' in target[0] else ''
                if re.search(r'\bSECURE\b',attrs):
                    print('LUNA_PREVIEW_LINE_WINDOW_SECURE_PASS',flush=True);return
        time.sleep(.5)
    raise AssertionError('No verified FLAG_SECURE on exact focused app dialog')

def input_node():
    end=time.monotonic()+12
    while time.monotonic()<end:
        rows=[n for n in snapshot() if n.get('package')==APP and n.get('class')=='android.widget.EditText' and n.get('enabled')!='false']
        # Android exposes dialog content only, not the underlying chat editor.
        if len(rows)==1 and (label(rows[0]) in ("Línea exacta (máximo 240 caracteres)","") or "Línea exacta" in label(rows[0])):
            return rows[0]
        time.sleep(.4)
    raise AssertionError('Exact empty dialog input not found')

def open_tool():
    click(('Contrastar línea',),{APP});need(('Contraste literal local',),{APP})
    need(('Escribe tú una línea que hayas revisado',),{APP},prefix=True)
    assert_secure_dialog()

def type_query(q):
    assert re.fullmatch(r'[A-Za-z0-9_ ]+',q)
    tap(input_node());adb('shell','input','text',q.replace(' ','%s'))
    # Read the actual typed text from the unique dialog input, not a log string.
    need((q,),{APP})
def compare(q,prefix,extra=()):
    type_query(q)
    click(('Comprobar línea',),{APP})
    n=need((prefix,),{APP},timeout=25,prefix=True);result=label(n)
    assert all(x in result for x in extra),(prefix,result)
    assert 'No confirma ni descarta' in result and 'Sin modelo ni chat' in result
    assert q not in result, 'The checker echoed the document line'
    input_node() # typed field was cleared immediately
    print('LUNA_PREVIEW_LINE_ASSERTED',prefix,flush=True)
def main(apk):
    guest();offline();assert f'package:{APP}' not in adb('shell','pm','list','packages',APP)
    create_fixtures();create_clipped()
    adb('install',str(apk),timeout=180);activity=installed_activity();restart(activity);assert not read_history()
    turn(activity,'calcula 6+7','= 13',());history=read_history();draft=protected_draft()
    tap(edit());adb('shell','input','text',DRAFT);assert label(edit()).strip()==DRAFT
    ime=adb('shell','dumpsys','input_method')
    if re.search(r'\b(?:mInputShown|mIsInputViewShown|mShowRequested)=true\b',ime) or any('inputmethod' in (n.get('package') or '') for n in snapshot()):
        adb('shell','input','keyevent','4')
    need(('Adjuntar',),{APP})
    preview_pick('docx',NAMES['docx']);shown=preview_text('Word DOCX local',DOCX)
    assert 'Puede incluir texto oculto por el formato' in shown
    open_tool()
    compare(DOCX,'Coincidencias de línea exacta: 1.',('Primera línea extraída: 1.',))
    compare("LUNA DOCX QA PRECIO 147 EUR",'No hay coincidencia de línea exacta')
    compare("PRECIO 47 EUR",'No hay coincidencia de línea exacta')
    print('LUNA_PREVIEW_LINE_ACTUAL_MATCH_NEGATIVE_PASS',flush=True)
    click(('Volver',),{APP});preview_text('Word DOCX local',DOCX)
    click(('Cerrar',),{APP});preserved(history,draft)
    print('LUNA_PREVIEW_LINE_RETURN_NO_WRITE_PASS',flush=True)
    preview_pick('docx',CLIPPED);shown=preview_text('Word DOCX local',COMPLETE,partial=True)
    assert FRAGMENT in shown and PARTIAL not in shown
    open_tool();compare(COMPLETE,'Coincidencias de línea exacta: 1.',('última línea',))
    compare(FRAGMENT,'No hay coincidencia de línea exacta',('última línea',))
    print('LUNA_PREVIEW_LINE_CLIPPED_LAST_EXCLUDED_PASS',flush=True)
    type_query("BORRADOR_PRIVADO_DIALOGO_QA")
    adb('shell','input','keyevent','KEYCODE_HOME');time.sleep(.6)
    adb('shell','am','start','--activity-reorder-to-front','-n',activity)
    need(('Adjuntar',),{APP},timeout=20)
    assert find(('Contraste literal local','Lectura local sin chat'),{APP},timeout=2) is None
    assert not any('BORRADOR_PRIVADO_DIALOGO_QA' in label(n) for n in snapshot() if n.get('package')==APP)
    preserved(history,draft)
    restart(activity);assert read_history()==history and protected_draft()==draft
    assert not any('BORRADOR_PRIVADO_DIALOGO_QA' in label(n) for n in snapshot() if n.get('package')==APP)
    assert find(('Contraste literal local','Lectura local sin chat'),{APP},timeout=2) is None
    guest();offline();require_no_model_copy()
    print('LUNA_PREVIEW_LINE_LIFECYCLE_NO_WRITE_PASS',flush=True)
    print('LUNA_PREVIEW_LINE_ACTUAL_SAF_PASS',flush=True)
if __name__=='__main__':
    try:main(pathlib.Path(sys.argv[1]).resolve(strict=True))
    except Exception:
        try:print('PREVIEW_LINE_UI_FAILURE_STATE',[(n.get('package'),label(n)[:160]) for n in snapshot() if label(n)][:30],flush=True)
        except Exception as diagnostic:print('PREVIEW_LINE_UI_DIAGNOSTIC_LIMIT',type(diagnostic).__name__,flush=True)
        raise
