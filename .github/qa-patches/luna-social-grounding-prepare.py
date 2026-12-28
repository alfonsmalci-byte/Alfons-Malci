#!/usr/bin/env python3
"""HELD QA only: ground a short social follow-up in the verified immediate turn."""
import hashlib,json,pathlib,subprocess,sys
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
m=json.load(open(sys.argv[1]))["after"]
assert len(m["product_tree"])==62 and len(m["qa_tree"])==118
root=pathlib.Path("android-autonoma/app/src/main/java/org/luna/autonoma")
files={name:root/name for name in ("LunaContext.java","LunaBrain.java","MainActivity.java")}
for tree in m.values():
    for path,digest in tree.items():assert sha(path)==digest,path
def apply(name,replacements):
    p=files[name];old=p.read_bytes();s=old.decode("utf-8")
    for a,b in replacements:
        assert s.count(a)==1,(name,a,s.count(a))
        s=s.replace(a,b,1)
    check=s
    for a,b in reversed(replacements):
        assert check.count(b)==1,(name,b)
        check=check.replace(b,a,1)
    assert check.encode("utf-8")==old
    p.write_bytes(s.encode("utf-8"))

# Existing short-social grammar lacks the actual colloquial "Yo bien,y tú?".
# It formerly fabricated "Yo estoy bien." even for "¿Y tú?" without that claim.
# Add only the observed first-person form and predecessor, not a general fuzzy matcher.
old_cont='return key(user).matches("(?:(?:estoy )?(?:bien|muy bien|todo bien)(?: gracias)?(?: y tu)?|gracias|y tu)");'
new_cont='return key(user).matches("(?:(?:yo )?(?:estoy )?(?:bien|muy bien|todo bien)(?: gracias)?(?: y tu)?|gracias|y tu)");'
old_turn=r'''    static String shortSocialTurn(String user, boolean retry) {
        String current = clean(user, 100, true);
        boolean asksBack = key(user).matches("(?:.* )?y tu");
        // Resolve “¿y tú?” to its actual question rather than quoting a phrase
        // the small model can echo. The user asked about Luna, not for thanks.
        if (asksBack) return retry
            ? "Luna, describe cómo te encuentras hoy. Contesta en primera persona, sin hacer preguntas."
            : "Yo estoy bien. ¿Y tú, Luna, cómo te encuentras ahora? Contéstame en una frase, sin saludar.";
        return (retry ? "Contesta de forma natural, sin copiar el mensaje." : "Responde sin volver a saludar.")
            + " Agradece o reconoce el mensaje. Una frase, sin preguntas. Mensaje: «" + current + "»";
    }'''
new_turn=r'''    // Only the activity's verified latest acknowledged direct predecessor
    // may establish that this short form continues a social exchange.
    static boolean shortSocialVerified(String user, String[] prior) {
        if (!shortSocialContinuation(user) || !LiteralEvidence.eligible(user)
                || prior == null || prior.length != 2 || prior[0] == null || prior[1] == null
                || !LiteralEvidence.eligible(prior[0]) || prior[0].length() > 100) return false;
        // The extra predecessor is the actual prior question in the reported chat.
        return shortSocialOpeningQuestion(prior[0]) || shortSocialContinuation(prior[0])
            || key(prior[0]).equals("que tal te va");
    }

    static boolean asksSocialBack(String user) {
        return shortSocialContinuation(user) && key(user).matches("(?:.* )?y tu");
    }

    static String shortSocialTurn(String user, boolean retry) {
        return shortSocialTurn(user, null, retry);
    }

    static String shortSocialTurn(String user, String[] prior, boolean retry) {
        String current = clean(user, 100, false);
        String previous = shortSocialVerified(user, prior)
            ? "Mensaje anterior del usuario (referencia): «" + clean(prior[0], 100, false) + "»\n" : "";
        String quoted = previous + "Mensaje actual del usuario: «" + current + "»";
        if (asksSocialBack(user)) return (retry
            ? "Contesta sin copiar el mensaje ni volver a saludar."
            : "Responde a la pregunta social del usuario sobre cómo te encuentras.")
            + " Una frase en primera persona, sin hacer preguntas. No atribuyas al usuario un estado que no ha expresado.\n"
            + quoted;
        return (retry ? "Contesta de forma natural, sin copiar el mensaje." : "Responde sin volver a saludar.")
            + " Agradece o reconoce el mensaje. Una frase, sin preguntas.\n" + quoted;
    }'''
apply("LunaContext.java",[(old_cont,new_cont),(old_turn,new_turn)])
# Reuse the already audited local latest direct-turn receipt, named for
# its first caller (ordinal). No schema, write, lookup of older content or
# new authority. The current draft is not eligible when derived/attached.
apply("MainActivity.java",[
("if(LunaContext.ordinalContextIntent(rawText)&&!containsAttachment&&LiteralEvidence.eligible(rawText)){",
 "if((LunaContext.ordinalContextIntent(rawText)||LunaContext.shortSocialContinuation(rawText))&&!containsAttachment&&LiteralEvidence.eligible(rawText)){")
])
brain=files["LunaBrain.java"].read_text()
choices=["boolean socialExchange=LunaContext.shortSocialExchange(user,recent);",
         "boolean socialExchange=LunaContext.shortSocialExchange(user,modelRecent);"]
matching=[x for x in choices if brain.count(x)==1]
assert len(matching)==1,matching
# All original and corrective local prompts use the same verified predecessor.
# Avoid the unanchored asks-back retry that assumed the topic is wellbeing.
old_retry='&&LunaContext.shortSocialContinuation(user)'
new_retry='&&LunaContext.shortSocialContinuation(user)&&!LunaContext.asksSocialBack(user)'
assert brain.count(old_retry)==1,brain.count(old_retry)
old_true="LunaContext.shortSocialTurn(user,true)"
assert brain.count(old_true)==2,brain.count(old_true)
# Apply the two identical retry occurrences explicitly, making the reverse
# transform injective within this hash-verified input.
p=files["LunaBrain.java"];old=p.read_bytes();s=old.decode("utf-8")
replacements=[(matching[0],"boolean socialExchange=LunaContext.shortSocialVerified(user,verifiedOrdinalPrior);",1),
("LunaContext.shortSocialTurn(user,false)","LunaContext.shortSocialTurn(user,verifiedOrdinalPrior,false)",1),
(old_true,"LunaContext.shortSocialTurn(user,verifiedOrdinalPrior,true)",2),
(old_retry,new_retry,1)]
for a,b,n in replacements:
    assert s.count(a)==n,(a,s.count(a))
    s=s.replace(a,b)
check=s
for a,b,n in reversed(replacements):
    assert check.count(b)==n,(b,check.count(b))
    check=check.replace(b,a)
assert check.encode("utf-8")==old
p.write_bytes(s.encode("utf-8"))
changed={}
for tree in m.values():
    for path,digest in tree.items():
        v=sha(path)
        if v!=digest:changed[path]=v;tree[path]=v
assert set(changed)=={str(p) for p in files.values()},changed
names=subprocess.check_output(["git","ls-files","--cached","--others","--exclude-standard","-z","--","android-autonoma","android-cognitive-qa"]).decode().split("\0")
listed={name for name in names if name and pathlib.Path(name).is_file() and not any(part in {"build",".gradle",".cxx","__pycache__"} for part in pathlib.Path(name).parts)}
assert listed==set(m["product_tree"])|set(m["qa_tree"])
pathlib.Path(sys.argv[2]).write_text(json.dumps({"after":m,"changed_from_prior":changed},sort_keys=True,indent=2)+"\n")
print("LUNA_SOCIAL_VERIFIED_180_REVERSIBLE_DELTA",json.dumps(changed,sort_keys=True),flush=True)
print("LUNA_SOCIAL_MAP_SHA256",sha(sys.argv[2]),flush=True)
