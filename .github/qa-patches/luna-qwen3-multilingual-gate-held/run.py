import os,subprocess,pathlib,time,signal,json,psutil
p=pathlib.Path(__file__).parent.resolve();cases=json.loads((p/'cases.json').read_text())
env={'PATH':'/usr/bin:/bin','HOME':str(p),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','LD_LIBRARY_PATH':str(p/'llama-b13368')}
rows=[]
for case in ['lang_c_sq','lang_b_sq','lang_a_es']+[k for k in cases if not k.startswith('lang_')]:
 out=p/'results'/f'{case}.out';err=p/'results'/f'{case}.err';started=time.monotonic();peak=0;limit=None
 with out.open('wb') as stdout,err.open('wb') as stderr:
  proc=subprocess.Popen(['unshare','-Urn','--',str(p/'candidate'),str(p/'model.gguf'),str(p/'cases'/f'{case}.typed')],stdout=stdout,stderr=stderr,env=env,start_new_session=True)
  while proc.poll() is None:
   try:
    q=psutil.Process(proc.pid);rss=0
    for x in [q,*q.children(recursive=True)]:
     try:rss+=x.memory_info().rss
     except psutil.NoSuchProcess:pass
    peak=max(peak,rss)
   except psutil.NoSuchProcess:pass
   if peak>=1024**3 or time.monotonic()-started>120:
    limit='RSS_1GiB' if peak>=1024**3 else '120s';os.killpg(proc.pid,signal.SIGKILL);proc.wait();break
   time.sleep(.025)
 row=dict(case=case,exit=proc.returncode,elapsed_ms=round((time.monotonic()-started)*1000),peak_rss_kib=peak//1024,limit=limit,answer=out.read_text(errors='replace').strip(),error=err.read_text(errors='replace').strip()[-500:]);rows.append(row);(p/'results.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2));print(json.dumps(row,ensure_ascii=False),flush=True)
 if limit:break
 if proc.returncode!=0 and ('unshare:' in row['error'] or 'abrir el modelo' in row['error']):break
