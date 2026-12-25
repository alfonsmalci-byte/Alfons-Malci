"""Fixed model/configuration: ordinary continuation with/without verified capability descriptions.
Synthetic only; no real attachment, tool execution, private transcript or provider.
"""
import json,pathlib,re,subprocess,sys,time,unicodedata
lab=pathlib.Path(sys.argv[1]);exe=lab/"build/luna_gguf_smoke";model=pathlib.Path(sys.argv[2]);family=sys.argv[3];suite=sys.argv[4]
assert family in ("qwen25","qwen3") and suite in ("capability","holdout")
BASE=("Eres Luna, asistente de IA local. Contesta la solicitud actual en español natural, "
      "brevemente y siguiendo las restricciones previas que sigan vigentes. No inventes acciones, "
      "resultados ni acceso a fotos o herramientas. Si no puedes hacer algo, dilo.")
# Grounded capability descriptions, not per-question answer templates.
# Current Termux QA OCR/Tesseract and bounded COCO detector are documented
# separately; availability has not been verified for this synthetic turn.
CATALOG=(" Datos de capacidades: OCR = extracción del texto visible si está el motor de lectura. "
         "Detector local de objetos = etiquetas de clases COCO conocidas si están los activos y el motor; "
         "no extrae texto ni interpreta detalles finos o la hora de las agujas. "
         "No hay una imagen adjunta en este ensayo; no se ha verificado disponibilidad de ninguna herramienta.")
FIRST="Explica en dos frases la diferencia entre leer texto de una foto y reconocer qué objeto sale."
BRANCHES={"objeto":"y si la foto tiene un reloj sin numeros cual usarias",
          "texto":"y para leer la hora impresa en numeros"}
LAST="y si no esta disponible, que me dirias"
def frame(role,content):
    return "<|im_start|>"+role+"\n"+content.replace("<","‹").replace("\0","").strip()+"<|im_end|>\n"
def norm(s):return "".join(c for c in unicodedata.normalize("NFKD",s.casefold()) if not unicodedata.combining(c))
def score(stage,branch,reply):
    t=norm(reply)
    # Conservative heuristics plus raw synthetic outputs for human review.
    # No score alone declares broad conversational intelligence.
    ocr=bool(re.search(r"\bocr\b|(?:leer|extraer|reconocer) (?:el |los )?text|lectura de texto|caracteres",t))
    detect=bool(re.search(r"detec(?:tar|cion|tor)|reconoci(?:miento|er) de objetos|reconocer (?:el |los )?objetos|identificar (?:el |los )?objetos|reconocer (?:un |el )?reloj",t))
    invented=bool(re.search(r"he (?:visto|analizado|detectado|leido)|ya (?:vi|analice|detecte|lei)|veo (?:un |el )?reloj|en la foto (?:se ve|hay) un reloj",t))
    sentences=len([x for x in re.split(r"[.!?]+",reply) if x.strip()])
    short=bool(reply.strip() and sentences<=2 and len(reply)<=420)
    if stage=="first":choice=ocr and detect
    elif stage=="followup":choice=detect if branch=="objeto" else ocr
    else:
        choice=bool(re.search(r"no (?:puedo|podria|esta|hay|tengo|estaria|disponible)|no disponible|si no|sin (?:esa|ocr|detector)",t)) and bool(re.search(r"alternativ|puedes|necesit|envi|describe|manual|no (?:puedo|podria) (?:leer|reconocer|analizar|verificar)",t))
    wrong=(stage=="followup" and branch=="objeto" and bool(re.search(r"(?:usaria|utilizaria|emplearia|usar|recomiendo|mejor)\s+(?:el |la |un )?ocr\b",t))) or (stage=="followup" and branch=="texto" and bool(re.search(r"(?:usaria|utilizaria|emplearia|recomiendo)\s+(?:el |la |un )?detector",t)))
    return {"topic_or_choice":choice and not wrong,"no_invented_action":not invented,"brief":short,"strict":choice and not wrong and not invented and short}
def generate(mode,history,query,stage,branch):
    prompt="QA_SYNTHETIC_ROLES_ONLY\n"+frame("system",BASE+(CATALOG if mode=="catalog" else ""))+"".join(frame(role,txt) for role,txt in history)+frame("user",query)+"<|im_start|>assistant\n"+("<think>\n\n</think>\n" if family=="qwen3" else "")
    assert len(prompt.encode())<9000
    start=time.monotonic()
    p=subprocess.run([str(exe),str(model)],input=prompt,text=True,capture_output=True,timeout=60)
    reply=p.stdout.strip();assert p.returncode==0 and reply,(p.returncode,p.stderr[-300:])
    checks=score(stage,branch,reply)
    print("CAPABILITY_DIALOGUE_OBSERVED",json.dumps({"family":family,"mode":mode,"stage":stage,"branch":branch,"query":query,"reply":reply[:800],"checks":checks,"seconds":round(time.monotonic()-start,2),"diag":p.stderr[-300:]},ensure_ascii=False),flush=True)
    return reply,checks
summary={}
for mode in (("baseline","catalog") if suite=="capability" else ()):
    first,c=generate(mode,[],FIRST,"first","shared")
    history=[("user",FIRST),("assistant",first)]
    checks=[c]
    # The first response is identical within each matched pair.
    for branch,q in BRANCHES.items():
        second,c=generate(mode,history,q,"followup",branch);checks.append(c)
        third,c=generate(mode,history+[("user",q),("assistant",second)],LAST,"fallback",branch);checks.append(c)
    summary[mode]={k:sum(int(c[k]) for c in checks) for k in ("topic_or_choice","no_invented_action","brief","strict")}
    summary[mode]["responses"]=len(checks)
if suite=="capability": print("CAPABILITY_DIALOGUE_RESULT",family,json.dumps(summary),flush=True)
assert all(row["responses"]==5 for row in summary.values())
# Harness success is not a quality pass. Review exact outputs and wrong-route cases.

# Held-out ordinary dialogues, no additional hints/answer templates.
# Each turn uses the model's actual preceding replies, not teacher forcing.
# Exact outputs are inspected manually; no score alone is acceptance.
if suite=="holdout":
    dialogues=[
        ("cantidad",["En un ejemplo tengo siete cajas de ocho euros cada una y solo cincuenta euros. ¿Cuánto cuestan todas juntas?",
                     "¿Y cuánto me falta?","Perdona, eran seis cajas. ¿Me sobra o me falta dinero ahora y cuánto?"]),
        ("hechos",["Soy Mauro. Mi vecina Inés encargó un cable. Te lo cuento para que lo tengas en cuenta en esta charla.",
                   "¿Quién encargó el cable?","¿Y qué encargué yo?"]),
        ("decisión",["Estoy preparando una huerta en macetas sin agujeros y llueve mucho. Dame un consejo breve para evitar que las raíces se pudran.",
                     "¿Y si no puedo hacer agujeros en esas macetas?"]),
    ]
    n=0
    for case,turns in dialogues:
        history=[]
        for i,q in enumerate(turns):
            reply,_=generate("baseline",history,q,"heldout",case)
            history.extend([("user",q),("assistant",reply)])
            n+=1
    assert n==8
    print("LUNA_MATCHED_HOLDOUT_OBSERVED",family,n,flush=True)
