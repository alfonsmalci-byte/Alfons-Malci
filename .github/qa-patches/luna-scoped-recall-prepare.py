import hashlib,json,pathlib,subprocess,sys
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
m=json.load(open(sys.argv[1]))["after"]
assert len(m["product_tree"])==62 and len(m["qa_tree"])==118
p=pathlib.Path("android-autonoma/app/src/main/java/org/luna/autonoma/ExplicitMemory.java")
old=p.read_bytes()
assert sha(p)==m["product_tree"][str(p)]=="0884b0c07c52e8f54c32431c49813051eb08bdc97639a3c41b19f3b33d208fb1"
s=old.decode("utf-8")
marker="    private static final Pattern TEACH=Pattern.compile("
add=r'''    // Additional colloquial direct-owner recall is restricted to ordinary preference
    // fields. No expansion of summary, learning, name, private facts or receipt rules.
    private static final Pattern SCOPED_RECALL=Pattern.compile("(?iu)\\A *¿? *(?:y +)?(?:te +acuerdas +de|recuerdas) +mi +([\\p{IsLatin}\\p{M}][\\p{IsLatin}\\p{M}0-9 -]{1,59}?) *\\??\\z");
    private static final Pattern SCOPED_PREFERENCE=Pattern.compile("^(?:(?:color|animal|deporte|libro|idioma|pasatiempo|g[eé]nero musical) favorito(?: secundario)?|(?:comida|bebida|fruta|ciudad|pel[ií]cula|canci[oó]n|estaci[oó]n|afici[oó]n) favorita(?: secundaria)?)$");
'''
assert s.count(marker)==1
s=s.replace(marker,add+marker)
anchor="        Matcher q=FIELD_QUERY.matcher(t);"
insertion='''        // Match the original text so stripping cannot turn a line/control/quote
        // wrapper into an owner question; keep the existing exact field key.
        Matcher scoped=SCOPED_RECALL.matcher(raw);
        if(raw.length()<=240&&scoped.matches()){
            String f=key(scoped.group(1));
            if(f.equals("nombre"))return null; // existing accepted-profile route only
            return field(f)&&SCOPED_PREFERENCE.matcher(f).matches()
                ?new Intent("query",f,"",""):new Intent("invalid-query","","","");
        }
'''
assert s.count(anchor)==1
s=s.replace(anchor,insertion+anchor)
assert s.replace(add+marker,marker).replace(insertion+anchor,anchor).encode("utf-8")==old
# Protected pre-existing authoritativeness and answer/state logic are byte-unchanged.
assert s[s.index("    static Result answer(Intent"):]==old.decode("utf-8")[old.decode("utf-8").index("    static Result answer(Intent"):]
p.write_bytes(s.encode("utf-8"))
changed={}
for tree in m.values():
    for path,digest in tree.items():
        v=sha(path)
        if v!=digest:changed[path]=v;tree[path]=v
assert set(changed)=={str(p)},changed
names=subprocess.check_output(["git","ls-files","--cached","--others","--exclude-standard","-z","--","android-autonoma","android-cognitive-qa"]).decode().split("\0")
listed={name for name in names if name and pathlib.Path(name).is_file() and not any(part in {"build",".gradle",".cxx","__pycache__"} for part in pathlib.Path(name).parts)}
assert listed==set(m["product_tree"])|set(m["qa_tree"])
pathlib.Path(sys.argv[2]).write_text(json.dumps({"after":m,"changed_from_prior":changed},sort_keys=True,indent=2)+"\n")
print("LUNA_SCOPED_RECALL_EXACT_MAP_62_118_DELTA",json.dumps(changed,sort_keys=True),flush=True)
print("LUNA_SCOPED_RECALL_MAP_SHA256",sha(sys.argv[2]),flush=True)
