#!/usr/bin/env python3
"""HELD QA only: do not infer capability dialogue branch from stale committed row."""
import hashlib,json,pathlib,subprocess,sys
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
m=json.load(open(sys.argv[1]))["after"]
assert len(m["product_tree"])==62 and len(m["qa_tree"])==118
for tree in m.values():
    for path,digest in tree.items():assert sha(path)==digest,path
p=pathlib.Path("android-autonoma/app/src/main/java/org/luna/autonoma/MainActivity.java")
assert sha(p)=="7deb84bbfb81b1cbe3a5cb155a4ec586cbd15438739125b26cae03f9aebe2c6f"
old=p.read_bytes()
s=old.decode("utf-8")
replacements=[
("if((LunaContext.ordinalContextIntent(rawText)||LunaContext.shortSocialContinuation(rawText))&&!containsAttachment&&LiteralEvidence.eligible(rawText)){",
 """String earlyCapability=CapabilityDialogue.intent(rawText);
                if((LunaContext.ordinalContextIntent(rawText)||LunaContext.shortSocialContinuation(rawText)
                        ||"seleccion".equals(earlyCapability)||"alternativa".equals(earlyCapability))
                        &&!containsAttachment&&LiteralEvidence.eligible(rawText)){"""),
('''String prior=capabilityDialogue.equals("comparacion")?null:store.latestDirectSubmission();
                        literal=CapabilityDialogue.reply(text,prior);''',
 '''// Use the latest acknowledged direct submitted draft, not a row
                        // left by an earlier turn when a newer draft failed.
                        String prior=capabilityDialogue.equals("comparacion")||verifiedOrdinalPrior==null
                            ?null:verifiedOrdinalPrior[0];
                        literal=CapabilityDialogue.reply(text,prior);
                        if(literal==null)literal="No pude comprobar a qué herramienta te refieres. Dime si hablas del OCR o del detector; no analicé ninguna foto con esta consulta.";''')
]
for a,b in replacements:
    assert s.count(a)==1,(a,s.count(a))
    s=s.replace(a,b,1)
check=s
for a,b in reversed(replacements):
    assert check.count(b)==1,(b,check.count(b))
    check=check.replace(b,a,1)
assert check.encode("utf-8")==old
p.write_bytes(s.encode("utf-8"))
changed={}
for tree in m.values():
    for path,digest in tree.items():
        v=sha(path)
        if v!=digest:changed[path]=v;tree[path]=v
assert changed=={str(p):sha(p)},changed
names=subprocess.check_output(["git","ls-files","--cached","--others","--exclude-standard","-z","--","android-autonoma","android-cognitive-qa"]).decode().split("\0")
listed={name for name in names if name and pathlib.Path(name).is_file() and not any(part in {"build",".gradle",".cxx","__pycache__"} for part in pathlib.Path(name).parts)}
assert listed==set(m["product_tree"])|set(m["qa_tree"])
pathlib.Path(sys.argv[2]).write_text(json.dumps({"after":m,"changed_from_prior":changed},sort_keys=True,indent=2)+"\n")
print("LUNA_CAPABILITY_RECEIPT_EXACT_MAP_180_REVERSIBLE_DELTA",json.dumps(changed,sort_keys=True),flush=True)
print("LUNA_CAPABILITY_RECEIPT_MAP_SHA256",sha(sys.argv[2]),flush=True)
