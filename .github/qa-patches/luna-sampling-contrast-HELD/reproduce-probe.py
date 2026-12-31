import os,subprocess,pathlib,time,signal,json,psutil
p=pathlib.Path('.').resolve()
# Synthetic texts; no chat history, user data, real service, or tool calls.
cases={
'es_forma':'La banda municipal actuará el lunes en Korçë. Escribe un titular de hasta seis palabras sobre el concierto. Incluye Korçë y termina exactamente con FIN.',
'es_social':'Usuario: ¡Hola Luna!\nLuna: Hola, ¿cómo estás?\nUsuario: Estoy bien, gracias. ¿Y tú, cómo estás?\nResponde solo al último mensaje de forma natural, sin copiarlo.',
'it_contesto':'La riunione del gruppo è stata spostata da martedì alle 10 a giovedì alle 15. Rispondi in italiano con un solo periodo: quando si terrà la riunione?',
'sq_contesto':'Bledi vendosi çelësin në sirtarin blu. Libri është në tavolinë. Përgjigju vetëm në shqip: ku është çelësi?',
'es_continuidad':'Usuario: Voy de paseo y llevo dos mochilas: la azul contiene el mapa, la roja contiene la botella.\nLuna: Entendido.\nUsuario: ¿En cuál está el mapa?\nResponde brevemente a la última pregunta utilizando solo los datos anteriores.'
}
(p/'cases').mkdir(exist_ok=True)
(p/'results').mkdir(exist_ok=True)
for k,v in cases.items(): (p/'cases'/f'{k}.txt').write_text(v)
env={"PATH":"/usr/bin:/bin","HOME":str(p),"LANG":"C.UTF-8","LC_ALL":"C.UTF-8","LD_LIBRARY_PATH":str(p/"llama-b13368")}
results=[]
for case in cases:
 for mode in ('baseline','seed17','seed93'):
  cmd=['unshare','-Urn','--',str(p/mode),str(p/'model.gguf'),str(p/'cases'/f'{case}.txt')]
  output=p/'results'/f'{case}-{mode}.out';errors=p/'results'/f'{case}-{mode}.err'
  started=time.monotonic();peak=0;limit=None
  with output.open('wb') as stdout,errors.open('wb') as stderr:
   process=subprocess.Popen(cmd,stdout=stdout,stderr=stderr,env=env,start_new_session=True)
   while process.poll() is None:
    try:
     parent=psutil.Process(process.pid);procs=[parent,*parent.children(recursive=True)];rss=0
     for proc in procs:
      try:rss+=proc.memory_info().rss
      except psutil.NoSuchProcess:pass
     peak=max(peak,rss)
    except psutil.NoSuchProcess:pass
    if peak>2*1024**3 or time.monotonic()-started>120:
     limit='RSS_2GiB' if peak>2*1024**3 else '120s'
     os.killpg(process.pid,signal.SIGKILL);process.wait();break
    time.sleep(.025)
  record=dict(case=case,mode=mode,exit=process.returncode,elapsed_ms=round((time.monotonic()-started)*1000),peak_rss_kib=peak//1024,limit=limit,answer=output.read_text(errors='replace').strip(),error=errors.read_text(errors='replace').strip()[-1000:])
  results.append(record);(p/'results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
  print(json.dumps(record,ensure_ascii=False),flush=True)
  if limit:raise SystemExit(90)
  if "No se pudo abrir el modelo GGUF" in record["error"]:raise SystemExit(91)
