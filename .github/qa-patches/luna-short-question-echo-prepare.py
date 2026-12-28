#!/usr/bin/env python3
"""HELD QA only: exact short standalone interrogative echo rejection."""
import hashlib,json,pathlib,subprocess,sys
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
m=json.load(open(sys.argv[1]))["after"]
assert len(m["product_tree"])==62 and len(m["qa_tree"])==118
p=pathlib.Path("android-autonoma/app/src/main/java/org/luna/autonoma/LunaBrain.java")
old=p.read_bytes()
assert sha(p)==m["product_tree"][str(p)]=="af41d2a5111cb03d8fcf9b6224521cd982d0ae9b6a06b4e48ec5a2eeb0fb3a1e"
s=old.decode("utf-8")
marker="    /** Detect a mostly contiguous transcription of the long request, not common vocabulary. */"
add=r'''    // A short, explicit standalone interrogative copied verbatim is a
    // non-answer even when it falls below the long-copy threshold. This
    // guard does NOT infer meaning or reject a paraphrase/substantive reply.
    // Preserve accents and internal characters; only normalize NFC, case,
    // ASCII spacing and one edge punctuation mark. Literal/meta tasks stay
    // outside this deliberately conservative surface grammar.
    private static final Pattern SHORT_Q_WORDS=Pattern.compile("[\\p{L}\\p{M}]+(?: +[\\p{L}\\p{M}]+){1,13}");
    private static final Pattern SHORT_Q_START=Pattern.compile(
        "^(?:que|como|cuando|donde|quien|quienes|cual|cuales|cuanto|cuanta|cuantos|cuantas|por que|"
        +"che|come|cosa|quale|qual|quali|quanto|quanta|quanti|quante|quando|dove|chi|perche|"
        +"cfare|cili|cila|cilet|cilat|si|sa|ku|kur|pse|a|what|how|why|when|where|who|which)\\b");
    private static final Pattern SHORT_Q_LITERAL=Pattern.compile(
        "\\b(?:cita|citar|citas|copiar?|copias|repite|repetir|repeticion|traduce|traducir|traduccion|transcribe|transcribir|"
        +"literal(?:mente)?|textualmente|palabras?|frases?|textos?|ortografia|pronuncia|pronunciacion|"
        +"quote|copy|repeat|translate|transcribe|verbatim|literal|word|words|phrase|phrases|text|pronounce|"
        +"cito|citare|citazione|copia|copiare|ripeti|ripetere|traduci|tradurre|traduzione|trascrivi|"
        +"parola|parole|frase|frasi|testo|letteralmente|pronuncia|"
        +"cito|kopjo|kopjim|perserit|perseritje|perkthe|perkthim|fjale|fjalia|fjali|tekst|shqipto)\\b");
    private static String shortQuestionCore(String value){
        return Normalizer.normalize(value,Normalizer.Form.NFC).toLowerCase(Locale.ROOT)
            .strip().replaceAll(" +"," ");
    }
    private static boolean copiesShortQuestion(String request,String reply){
        if(request==null||reply==null||request.length()>99||reply.length()>110)return false;
        if(request.codePoints().anyMatch(cp->Character.isISOControl(cp)||Character.getType(cp)==Character.FORMAT)
                ||reply.codePoints().anyMatch(cp->Character.isISOControl(cp)||Character.getType(cp)==Character.FORMAT))return false;
        String asked=request.strip();
        if(!asked.endsWith("?")||asked.indexOf('?')!=asked.length()-1)return false;
        asked=asked.substring(0,asked.length()-1);
        if(asked.startsWith("¿"))asked=asked.substring(1);
        asked=shortQuestionCore(asked);
        if(!SHORT_Q_WORDS.matcher(asked).matches())return false;
        String intent=fold(asked);
        if(!SHORT_Q_START.matcher(intent).find()||SHORT_Q_LITERAL.matcher(intent).find()
                ||COPY_ALLOWED.matcher(intent).find())return false;
        String got=reply.strip();
        if(got.startsWith("¿")||got.startsWith("¡"))got=got.substring(1);
        if(got.endsWith("?")||got.endsWith("!")||got.endsWith("."))got=got.substring(0,got.length()-1);
        got=shortQuestionCore(got);
        return asked.equals(got);
    }

'''
assert s.count(marker)==1
s=s.replace(marker,add+marker,1)
a="    private static boolean copiesRequest(String request,String reply){\n"
b=a+"        if(copiesShortQuestion(request,reply))return true;\n"
assert s.count(a)==1
s=s.replace(a,b,1)
assert s.replace(b,a,1).replace(add+marker,marker,1).encode("utf-8")==old
# Exact previous map and scope checked before candidate publication.
for tree in m.values():
    for path,digest in tree.items():assert sha(path)==digest,path
p.write_bytes(s.encode("utf-8"))
changed={}
for tree in m.values():
    for path,digest in tree.items():
        v=sha(path)
        if v!=digest:changed[path]=v;tree[path]=v
assert set(changed)=={str(p)},changed
names=subprocess.check_output(["git","ls-files","--cached","--others","--exclude-standard","-z","--","android-autonoma","android-cognitive-qa"]).decode().split("\0")
listed={n for n in names if n and pathlib.Path(n).is_file() and not any(part in {"build",".gradle",".cxx","__pycache__"} for part in pathlib.Path(n).parts)}
assert listed==set(m["product_tree"])|set(m["qa_tree"])
pathlib.Path(sys.argv[2]).write_text(json.dumps({"after":m,"changed_from_prior":changed},sort_keys=True,indent=2)+"\n")
print("LUNA_SHORT_ECHO_EXACT_MAP_62_118_DELTA",json.dumps(changed,sort_keys=True),flush=True)
print("LUNA_SHORT_ECHO_MAP_SHA256",sha(sys.argv[2]),flush=True)
