"""HELD QA only. Compose authenticated clock, audit, verified learning and calendar deltas into existing supervised lab.
No live root, installer, credentials, publication or provider activation.
"""
import ast
import hashlib
import json
import os
import pathlib
import sys

P=pathlib.Path
sha=lambda b:hashlib.sha256(b).hexdigest()
canon=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
OLD_PRODUCT='227c80cf1f9057f9dc79df498e2c7261bec73018b084ea3e8bad11c646c5798f'
NEW_PRODUCT='ab07e3c7a1c571ae509c842cb17411b29d03a301d0414c54bd4c445ec6ce05d5'
OLD_SOURCE='545b378a638f33219d0b302abbe916fe20123b0c51228e0315760400ee3a63ef'
NEW_SOURCE='3ac6195cc8a6056a8288770b62b3a8fb5a858c32b57f2c2b658e8c8db584287d'
OLD_MAP='6787c0b323d62994075e3099763913d6a1f898dd6c14eaaef3de99d7bbab9fbc'
OLD_DELTA='2e7b4b811e742d734ed08e8cce6df7527a9f389284f7d7161ba414f2a72e2fa9'
OLD_AUTO='a3f375626eca21091d440086defcd7242118242e5a23b870fec74cff1676d3ca'
NEW_AUTO='1f889837a20d42dad5e2c800b2a14229023d5935d0e77cbf2c628e4f523f2107'
OLD_MARK='NEW206_ACTUAL_SUPERVISED_WEB_PDF_OCR_MEMORY_CALC20_CURSOR511_PASS'
NEW_MARK='NEW206_ACTUAL_SUPERVISED_WEB_PDF_OCR_MEMORY_CALC20_CLOCK_CURSOR513_PASS'

def read(p,pin):
    assert p.is_file() and not p.is_symlink()
    b=p.read_bytes()
    assert sha(b)==pin,(p.name,'pin')
    return b

def replace(s,a,b):
    assert s.count(a)==1,(a[:100],s.count(a))
    return s.replace(a,b,1)

def main():
    assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
    assert len(sys.argv)==3 and os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted'
    lab=P(sys.argv[1]).resolve(strict=True)
    target=P(sys.argv[2]).resolve(strict=True)
    assert lab.name=='luna-termux-official' and lab.is_relative_to(P(os.environ['RUNNER_TEMP']).resolve(strict=True))
    stage=lab/'qa-src';comp=lab/'composed';prior=lab/'exact43'
    oldproduct=read(lab/'source-map.json',OLD_PRODUCT)
    newproduct=read(target,NEW_PRODUCT)
    old=json.loads(oldproduct);new=json.loads(newproduct)
    assert len(old)==len(new)==206 and set(old)==set(new)
    changed_source={'telegram_luna.py','luna_auditoria_capacidades.py','test_telegram_luna.py','automejora_luna.py','luna_mejora_continua.py','test_luna_mejora_839.py','test_automejora_luna.py','viajes_luna.py','test_viajes_luna.py'}
    assert {n for n in old if old[n]!=new[n]}==changed_source
    assert old['telegram_luna.py']==OLD_SOURCE and new['telegram_luna.py']==NEW_SOURCE
    assert old['automejora_luna.py']==OLD_AUTO and new['automejora_luna.py']==NEW_AUTO
    assert canon(old)==oldproduct and canon(new)==newproduct
    assert {p.name:sha(p.read_bytes()) for p in stage.glob('*.py')}==new
    oldmap=read(comp/'map.json',OLD_MAP)
    olddelta=read(comp/'delta.literal',OLD_DELTA)
    # Pinned applicator is already admitted by the original workflow's
    # composition manifest. Parse literal data and independently reconstruct.
    read(comp/'adaptive_managed_stage_qa.py','3cc94a22a911a6b3f3ca85be8d8dc23f5091ec7a3cde43f3f0f9df2a1d49ef2c')
    sys.path.insert(0,str(comp))
    import adaptive_managed_stage_qa as a
    before,after,base,delta=a.maps_and_delta(oldmap,olddelta)
    assert after==old
    canonical={p.name:p.read_bytes() for p in prior.glob('*.py')}
    oldbytes=a.apply_delta_canonical(canonical,before,after,base,delta)
    assert {n:sha(b) for n,b in oldbytes.items()}==old
    revised=dict(delta)
    for name in sorted(changed_source):
        src=read(stage/name,new[name]).decode('utf-8')
        prev=delta[name]
        assert name in before and set(prev)=={'base','final','ediciones'} and prev['final']==old[name]
        assert sha(canonical[name])==before[name]
        revised[name]={'base':prev['base'],'final':new[name],
                       'ediciones':[(0,len(a.normalize(canonical[name].decode('utf-8')).splitlines(keepends=True)),src)]}
    assert {n for n in revised if revised[n]!=delta[n]}==changed_source
    raw_delta=('BASES = '+repr({base:revised})+'\n').encode('utf-8')
    raw_map=canon({'old':before,'new':new})
    assert len(raw_delta)<2*1024*1024
    tree=ast.parse(raw_delta.decode('utf-8'))
    assert len(tree.body)==1 and ast.literal_eval(tree.body[0].value)=={base:revised}
    out=a.apply_delta_canonical(canonical,before,new,base,revised)
    assert {n:sha(b) for n,b in out.items()}==new
    assert all(out[n]==(stage/n).read_bytes() for n in new)
    mp,dp=sha(raw_map),sha(raw_delta)
    assert mp!=OLD_MAP and dp!=OLD_DELTA
    # The original composition and authenticated PDF closure are verified before
    # this script. Only exact pins and directed QA stimuli/receipt expectations
    # change. Reject unexpected pin consumers rather than silently rewriting.
    allowed={
      'adaptive_managed_stage_qa.py':{OLD_MAP,OLD_DELTA},
      'adaptive_code_transaction_qa.py':{OLD_DELTA},
      'adaptive_managed_maintenance_qa.py':{OLD_AUTO},
      'identity_migration_held.py':{OLD_PRODUCT,OLD_SOURCE},
      'pdf_binding_qa.py':{OLD_PRODUCT,OLD_DELTA},
      'test_new_normal.py':{OLD_SOURCE},
    }
    texts={p.name:p.read_text() for p in comp.glob('*.py')}
    substitutions={OLD_MAP:mp,OLD_DELTA:dp,OLD_PRODUCT:NEW_PRODUCT,OLD_SOURCE:NEW_SOURCE,OLD_AUTO:NEW_AUTO}
    actual={n:{k for k in substitutions if k in s} for n,s in texts.items()}
    actual={n:v for n,v in actual.items() if v}
    assert actual==allowed,('unexpected pin consumers',actual)
    for n,keys in allowed.items():
        for k in sorted(keys):
            texts[n]=replace(texts[n],k,substitutions[k])
    n='adaptive_managed_maintenance_qa.py';s=texts[n]
    read(comp/n,'48c1163dfffd868d8c3c580c3558bf4c80aa90a776111bb51ba602cd7d3ae2f6')
    # The accumulated learning change gates every cognitive action on both verified code and seal.
    # Rebind exact adapter anchors, retaining fail-closed guard before the first local action.
    s=replace(s,'    replace(\'huella_verificacion(self.root,self.ejecutor)\',\'self._managed_fingerprint()\',4)\n    replace(\'        if verificado:\\n            objetivo,investigacion=integracion.ciclo_autorizado()\',\n            \'        if verificado and not self._managed_ready():\\n            return {"ok":False,"held":"política cambió antes de acción local"}\\n        if verificado:\\n            objetivo,investigacion=integracion.ciclo_autorizado()\')\n','    replace(\'huella_verificacion(self.root,self.ejecutor)\',\'self._managed_fingerprint()\',6)\n    replace(\'        if verificado and sellado_ok:\\n            integracion=Integracion(self.root)\',\n            \'        if verificado and sellado_ok and not self._managed_ready():\\n            return {"ok":False,"held":"política cambió antes de acción local"}\\n        if verificado and sellado_ok:\\n            integracion=Integracion(self.root)\')\n')
    texts[n]=s
    n='test_new_normal.py';s=texts[n]
    s=replace(s,'import os,sys,pathlib,time,hashlib,json,tempfile,types,shutil\n','import os,sys,pathlib,time,hashlib,json,tempfile,types,shutil\nfrom datetime import datetime\n')
    s=replace(s,'    ops=[];sent=[];poll=0\n','    ops=[];sent=[];poll=0;clock_start=[];clock_end=[];clock_before={}\n    clock_state=lambda:{n:(root/n).read_bytes() for n in (".telegram_owner","memoria_telegram.json","recuerdos_luna.json")}\n')
    s=replace(s,"            assert cuerpo['chat_id']==owner;sent.append(cuerpo['text']);return {'ok':True,'result':{'message_id':len(sent),'chat':{'id':owner}}}\n","            assert cuerpo['chat_id']==owner;sent.append(cuerpo['text'])\n            if poll in (10,11):clock_end.append(datetime.now().astimezone())\n            return {'ok':True,'result':{'message_id':len(sent),'chat':{'id':owner}}}\n")
    s=replace(s,'            if poll<=9:\n','            if poll<=11:\n')
    s=replace(s,"                else:msg['text']='Lee el texto de la foto en albanés'\n","                elif poll==9:msg['text']='Lee el texto de la foto en albanés'\n                else:\n                    if poll==10:clock_before.update(clock_state())\n                    msg['text']=('Sabes que día es hoy?','Y que hora es?')[poll-10]\n                    clock_start.append(datetime.now().astimezone())\n")
    s=replace(s,"            assert cuerpo['offset']==511\n","            assert cuerpo['offset']==513 and clock_before==clock_state()\n")
    s=replace(s,"    assert len(sent)==9 and '20' in sent[0] and t.OFFSET_FILE.read_text()=='511'\n",'''    assert len(sent)==11 and '20' in sent[0] and t.OFFSET_FILE.read_text()=='513'
    assert len(clock_start)==len(clock_end)==2
    days="lunes martes miércoles jueves viernes sábado domingo".split()
    months="enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
    def zone(d):
        z=d.strftime('%z');assert len(z)==5
        return 'UTC'+z[:3]+':'+z[3:]
    assert any(sent[9]==f"Hoy es {days[d.weekday()]}, {d.day} de {months[d.month-1]} de {d.year} (reloj del sistema donde se ejecuta Luna, {zone(d)})." for d in (clock_start[0],clock_end[0]))
    assert any(sent[10]==f"Son las {d.hour:02d}:{d.minute:02d} (reloj del sistema donde se ejecuta Luna, {zone(d)})." for d in (clock_start[1],clock_end[1]))
    assert clock_before==clock_state()
    print('NORMAL_TELEGRAM_REAL_CLOCK_TWO_TURNS_STATE_INTACT',flush=True)
''')
    s=replace(s,OLD_MARK,NEW_MARK);texts[n]=s
    n='normal_telegram_supervisor_qa.py';s=texts[n]
    s=replace(s,"else '511')","else '513')")
    s=replace(s,OLD_MARK,NEW_MARK)
    s=replace(s,"'NORMAL_TELEGRAM_ACTUAL_OCR_REFERENCE_7_CHILDREN',marker","'NORMAL_TELEGRAM_ACTUAL_OCR_REFERENCE_7_CHILDREN','NORMAL_TELEGRAM_REAL_CLOCK_TWO_TURNS_STATE_INTACT',marker")
    s=replace(s,"        assert delta.count(marker)==1 and (r/m.CURSOR).read_text()==cursor\n","        assert delta.count(marker)==1 and (r/m.CURSOR).read_text()==cursor\n        if source=='new':assert delta.splitlines().count('NORMAL_TELEGRAM_REAL_CLOCK_TWO_TURNS_STATE_INTACT')==1\n")
    texts[n]=s
    n='normal_maintenance_supervisor_qa.py';texts[n]=replace(texts[n],"assert cursor=='511'","assert cursor=='513'")
    n='normal_maintenance_entry_qa.py';s=texts[n]
    s=replace(s," assert len(sender.messages)==int(bool(pending_codes(r)-previous)),sender.messages\n",
              " assert r.get('verificacion_codigo_ok') is True,r\n assert len(sender.messages)==int(bool(pending_codes(r)-previous)),sender.messages\n")
    s=replace(s," assert len(sender.messages)==first_count+int(bool(pending_codes(r2)-pending_codes(r))),sender.messages\n",
              " assert r2.get('verificacion_codigo_ok') is True,r2\n assert len(sender.messages)==first_count+int(bool(pending_codes(r2)-pending_codes(r))),sender.messages\n")
    s=replace(s," assert json.loads((root/'estado_automejora.json').read_text())['modo_verificacion']=='reutilizadas'\n",
              """ assert json.loads((root/'estado_automejora.json').read_text())['modo_verificacion']=='reutilizadas'
 assert json.loads((root/'estado_automejora.json').read_text())['verificacion_codigo_ok'] is True
 # Use the actual verified report as coordinator input. A synthetic functional
 # pending must not forbid audit; the only synthetic seam is the launcher,
 # which executes the actual named clock case in a separate disposable root.
 import luna_mejora_continua as mc,luna_auditoria_capacidades as audit
 from unittest.mock import patch
 from datetime import datetime,timezone
 import viajes_luna as travel
 synthetic=base/'clock-autoaudit-synthetic';synthetic.mkdir(mode=0o700)
 case=next(x for x in audit.CASOS if x[0]=='Fecha y hora local')
 launches=[]
 def launch(path,forzar=False):
  assert path==synthetic and not forzar
  launches.append(path)
  return audit.ejecutar(path,casos=[case],notificar=False)
 report=dict(r,ok=False,pendientes=[{'codigo':'qa_operacional_pendiente'}])
 assert report['verificacion_codigo_ok'] is True
 with patch.object(mc,'lanzar',side_effect=launch):
  result=mc.ciclo(synthetic,report)
 assert launches==[synthetic] and result['estado']=='terminada',result
 ar=audit.estado(synthetic);assert ar['fuente']=='control aislado' and ar['casos'][0]['estado']=='ok',ar
 # Direct check without any ambient zoneinfo data or provider. The library
 # must load the pinned IANA fallback and label the calendar on date output.
 import zoneinfo
 from unittest.mock import patch
 instant=datetime(2026,12,31,23,30,tzinfo=timezone.utc)
 class Frozen(datetime):
  @classmethod
  def now(cls,tz=None):return instant.astimezone(tz)
 original_zone=zoneinfo.ZoneInfo
 with patch.object(travel,'ZoneInfo',side_effect=zoneinfo.ZoneInfoNotFoundError('synthetic missing')) as tz:
  tz.from_file.side_effect=original_zone.from_file
  with patch.object(travel,'datetime',Frozen):
   assert travel.analizar_consulta_vuelo('vuelo TIA a MXP mañana')['fecha']=='2027-01-02'
 print('NORMAL_MAINTENANCE_ACTUAL_VERIFIED_REPORT_CLOCK_AUDIT_AND_TZIF_PASS',flush=True)
""")
    texts[n]=s
    n='normal_maintenance_supervisor_qa.py';s=texts[n]
    s=replace(s,"        assert delta.count(marker)==1 and delta.count('NORMAL_MAINTENANCE_QUIET_ACTUAL_SENDER')==1 and (r/m.CURSOR).read_text()==cursor\n","        assert delta.count(marker)==1 and delta.count('NORMAL_MAINTENANCE_QUIET_ACTUAL_SENDER')==1 and (r/m.CURSOR).read_text()==cursor\n        assert delta.splitlines().count('NORMAL_MAINTENANCE_ACTUAL_VERIFIED_REPORT_CLOCK_AUDIT_AND_TZIF_PASS')==1\n")
    s=replace(s,"'managed PDF extraction refused'}","'managed PDF extraction refused','automejora source','exact cycle anchor'}")
    s=replace(s,"'NORMAL_MAINTENANCE_QUIET_ACTUAL_SENDER',marker","'NORMAL_MAINTENANCE_QUIET_ACTUAL_SENDER','NORMAL_MAINTENANCE_ACTUAL_VERIFIED_REPORT_CLOCK_AUDIT_AND_TZIF_PASS',marker")
    texts[n]=s
    n='recovery_scope_qa.py';texts[n]=replace(texts[n],"(r/m.CURSOR).read_text()=='511'","(r/m.CURSOR).read_text()=='513'")
    # Check every changed QA file compiles before writing anything.
    changed={n for n,s in texts.items() if s!=(comp/n).read_text()}
    assert changed==set(allowed)|{'normal_telegram_supervisor_qa.py','normal_maintenance_supervisor_qa.py','normal_maintenance_entry_qa.py','recovery_scope_qa.py'}
    for n in changed:compile(texts[n],n,'exec')
    # No stale old pins or cursor in executable QA assertions.
    for n,s in texts.items():
        assert not any(k in s for k in substitutions),(n,'stale pin')
        assert OLD_MARK not in s and "'511'" not in s,(n,'stale cursor')
    for folder in ('web-qa','pdf-qa','ocr-qa'):
        read(lab/folder/'product-map.json',OLD_PRODUCT)
    # No writes to original repo or existing product. All paths are the lab.
    (comp/'map.json').write_bytes(raw_map);(comp/'delta.literal').write_bytes(raw_delta)
    for n in sorted(changed):(comp/n).write_text(texts[n],encoding='utf-8')
    (lab/'source-map.json').write_bytes(newproduct)
    for folder in ('web-qa','pdf-qa','ocr-qa'):(lab/folder/'product-map.json').write_bytes(newproduct)
    assert {p.name:sha(p.read_bytes()) for p in stage.glob('*.py')}==new
    receipt={'schema':'luna-cumulative-clock-automation-travel-joint-held-qa-v1','product_map':NEW_PRODUCT,'package_map':mp,'delta':dp,'qa_delta':{n:sha((comp/n).read_bytes()) for n in sorted(changed)},'old_package_map':OLD_MAP,'old_delta':OLD_DELTA}
    (comp/'clock-composition-receipt.json').write_bytes(canon(receipt))
    print('CUMULATIVE_JOINT_AUTHENTICATED_DERIVATION_PASS',json.dumps(receipt,sort_keys=True),flush=True)

if __name__=='__main__':main()
