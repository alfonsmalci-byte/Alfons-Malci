import hashlib,json,pathlib,subprocess,sys
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
m=json.load(open(sys.argv[1]))["after"]
assert len(m["product_tree"])==62 and len(m["qa_tree"])==118
p=pathlib.Path("android-autonoma/app/src/main/java/org/luna/autonoma/ExplicitMemory.java")
old=p.read_bytes()
assert sha(p)==m["product_tree"][str(p)]=="7b61a1d1322af39fd23b939a123368baf168b2f21a24e100ce3a058272f5787f"
s=old.decode("utf-8")
# Scope Spanish misspelling to this existing explicit preference recall only.
oldline=next(x for x in s.splitlines() if "private static final Pattern SCOPED_RECALL=" in x)
newline=oldline.replace(" +mi +"," +m[iy] +")
assert oldline!=newline and s.count(oldline)==1
s=s.replace(oldline,newline)
marker="    private static final Pattern TEACH=Pattern.compile("
add=r'''    // Exact read-only localized aliases for four existing ordinary preference keys.
    // No translation of values, fuzzy key matching, writes, or arbitrary field mapping.
    private static final Pattern SCOPED_IT=Pattern.compile("(?iu)\\A *ti +ricordi +qual +è +(il +mio +colore +preferito|il +mio +animale +preferito|la +mia +città +preferita|il +mio +frutto +preferito) *\\??\\z");
    private static final Pattern SCOPED_SQ=Pattern.compile("(?iu)\\A *a +të +kujtohet +(ngjyra +ime +e +preferuar|kafsha +ime +e +preferuar|qyteti +im +i +preferuar|fruti +im +i +preferuar) *\\??\\z");
'''
assert s.count(marker)==1
s=s.replace(marker,add+marker)
anchor="        Matcher q=FIELD_QUERY.matcher(t);"
insertion='''        if(raw.length()<=240){
            Matcher it=SCOPED_IT.matcher(raw),sq=SCOPED_SQ.matcher(raw);
            String f=null,language="";
            if(it.matches()){
                language="it";f=switch(key(it.group(1))){
                    case "il mio colore preferito" -> "color favorito";
                    case "il mio animale preferito" -> "animal favorito";
                    case "la mia città preferita" -> "ciudad favorita";
                    case "il mio frutto preferito" -> "fruta favorita";
                    default -> null;
                };
            }else if(sq.matches()){
                language="sq";f=switch(key(sq.group(1))){
                    case "ngjyra ime e preferuar" -> "color favorito";
                    case "kafsha ime e preferuar" -> "animal favorito";
                    case "qyteti im i preferuar" -> "ciudad favorita";
                    case "fruti im i preferuar" -> "fruta favorita";
                    default -> null;
                };
            }
            if(f!=null)return new Intent("query",f,"",language);
        }
'''
assert s.count(anchor)==1
s=s.replace(anchor,insertion+anchor)
# Existing answer/state and replay untouched except the exact recognized query locale branch.
ans='        if(data.conflicting().contains(i.field()))return new Result("Encontré textos incompatibles sobre ese campo. No elijo uno ni modifico el anterior."+LIMIT,false);'
localized='''        if(i.kind().equals("query")&&i.previous().equals("it")){
            String limit=" Uso solo insegnamenti accettati localmente o recuperati da una copia cifrata scelta da te, fino a 512 registrazioni senza rimuovere le precedenti. Non verifico che siano fatti o autorizzazioni.";
            String label=switch(i.field()){
                case "color favorito" -> "colore preferito";
                case "animal favorito" -> "animale preferito";
                case "ciudad favorita" -> "città preferita";
                case "fruta favorita" -> "frutto preferito";
                default -> null;
            };
            if(label!=null){
                if(data.conflicting().contains(i.field()))return new Result("Ho trovato dati incompatibili per questo campo. Non scelgo né modifico il valore precedente."+limit,false);
                if(current==null)return new Result("Non ho trovato un dato esplicito accettato per questo campo."+limit,false);
                return new Result("Ho annotato, "+label+": «"+current+"»."+limit,false);
            }
        }
        if(i.kind().equals("query")&&i.previous().equals("sq")){
            String limit=" Përdor vetëm të dhëna të pranuara lokalisht ose të rikthyera nga një kopje e enkriptuar e zgjedhur nga ti, deri në 512 regjistrime pa hequr të mëparshmet. Nuk verifikoj nëse janë fakte ose autorizime.";
            String label=switch(i.field()){
                case "color favorito" -> "ngjyra e preferuar";
                case "animal favorito" -> "kafsha e preferuar";
                case "ciudad favorita" -> "qyteti i preferuar";
                case "fruta favorita" -> "fruti i preferuar";
                default -> null;
            };
            if(label!=null){
                if(data.conflicting().contains(i.field()))return new Result("Gjeta të dhëna të papajtueshme për këtë fushë. Nuk zgjedh dhe nuk ndryshoj vlerën e mëparshme."+limit,false);
                if(current==null)return new Result("Nuk gjeta të dhëna të pranuara shprehimisht për këtë fushë."+limit,false);
                return new Result("Kam shënuar, "+label+": «"+current+"»."+limit,false);
            }
        }
'''
assert s.count(ans)==1
s=s.replace(ans,localized+ans)
assert s.replace(newline,oldline).replace(add+marker,marker).replace(insertion+anchor,anchor).replace(localized+ans,ans).encode("utf-8")==old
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
print("LUNA_LOCALE_RECALL_EXACT_MAP_62_118_DELTA",json.dumps(changed,sort_keys=True),flush=True)
print("LUNA_LOCALE_RECALL_MAP_SHA256",sha(sys.argv[2]),flush=True)
