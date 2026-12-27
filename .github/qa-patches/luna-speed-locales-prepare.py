import hashlib,json,pathlib,subprocess,sys
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
m=json.load(open(sys.argv[1]))["after"]
assert len(m["product_tree"])==62 and len(m["qa_tree"])==118
p=pathlib.Path("android-autonoma/app/src/main/java/org/luna/autonoma/SpeedConversion.java")
old=p.read_bytes()
assert sha(p)==m["product_tree"][str(p)]=="21799b8c5f479e0c65e1d05e02323b194186158b9cabef4516b816cea45b9988"
s=old.decode("utf-8")
def once(a,b):
    global s
    assert s.count(a)==1,(a,s.count(a))
    s=s.replace(a,b,1)
marker="    private static final String DISTANCE_QUESTION="
add=r'''    // Explicit standalone Italian/Albanian speed conversions. No language
    // expansion to distance, history binding, other units or implicit targets.
    // The existing exact international-mile factor is also tabulated by NIST
    // SP 811, Appendix B.8, mi/h to km/h: 1.609344.
    private static final Pattern LOCALE_TEXT=Pattern.compile("[A-Za-z0-9ÀÈÉÌÒÙàèéìòùËëÇç ,./?'’-]+");
    private static final Pattern IT_DIRECT=Pattern.compile("^(?:converti|convertire|quanto fa) +"+NUM+" *"+UNIT+" +in +"+UNIT+"$");
    private static final Pattern IT_KMH=Pattern.compile("^quanti +(?:km/h|chilometri orari|chilometri all['’]ora) +sono +"+NUM+" *mph$");
    private static final Pattern IT_MPH=Pattern.compile("^(?:quante|quanti) +(?:mph|miglia orarie|miglia all['’]ora) +sono +"+NUM+" *km/h$");
    private static final Pattern SQ_DIRECT=Pattern.compile("^(?:konverto|shnd[eë]rro|sa b[eë]n|sa b[eë]jn[eë]) +"+NUM+" *"+UNIT+" +n[eë] +"+UNIT+"$");
    private static final Pattern SQ_KMH=Pattern.compile("^sa +(?:km/h|kilometra n[eë] or[eë]) +jan[eë] +"+NUM+" *mph$");
    private static final Pattern SQ_MPH=Pattern.compile("^sa +(?:mph|milje n[eë] or[eë]) +jan[eë] +"+NUM+" *km/h$");
    private record LocaleInput(String number,String from,String to,int language){}
    private static LocaleInput parseLocalized(String input){
        // Keep units ASCII and do not accent-fold an arbitrary string. A quoted,
        // multiline, control-bearing or non-Latin homograph cannot gain authority.
        if(input==null||input.length()>120||!LOCALE_TEXT.matcher(input).matches())return null;
        String t=input.strip().toLowerCase(Locale.ROOT).replaceFirst("\\?$","").replaceAll(" +"," ").strip();
        var it=IT_DIRECT.matcher(t);
        if(it.matches())return new LocaleInput(it.group(1),it.group(2),it.group(3),1);
        var itK=IT_KMH.matcher(t);
        if(itK.matches())return new LocaleInput(itK.group(1),"mph","km/h",1);
        var itM=IT_MPH.matcher(t);
        if(itM.matches())return new LocaleInput(itM.group(1),"km/h","mph",1);
        var sq=SQ_DIRECT.matcher(t);
        if(sq.matches())return new LocaleInput(sq.group(1),sq.group(2),sq.group(3),2);
        var sqK=SQ_KMH.matcher(t);
        if(sqK.matches())return new LocaleInput(sqK.group(1),"mph","km/h",2);
        var sqM=SQ_MPH.matcher(t);
        if(sqM.matches())return new LocaleInput(sqM.group(1),"km/h","mph",2);
        return null;
    }
'''
once(marker,add+marker)
anchor="        if(p==null)return null;\n        if(p.to()==null)return"
replacement='''        if(p==null){
            LocaleInput local=parseLocalized(input);
            return local==null?null:convert(local.number(),local.from(),local.to(),local.language());
        }
        if(p.to()==null)return'''
once(anchor,replacement)
start=s.index("    private static String convert(String number,String from,String to){")
old_convert=s[start:]
new_convert='''    private static String convert(String number,String from,String to){return convert(number,from,to,0);}
    private static String convert(String number,String from,String to,int language){
        if(from.equals(to))return language==1?"Indica due unità diverse: mph e km/h."
            :language==2?"Trego dy njësi të ndryshme: mph dhe km/h.":"Indica dos unidades distintas: mph y km/h.";
        if(ambiguous(number))
            return language==1?"Il numero è ambiguo: può indicare decimali o migliaia. Scrivilo senza separatore delle migliaia o chiarisci il decimale."
                :language==2?"Numri është i paqartë: mund të tregojë shifra dhjetore ose mijëshe. Shkruaje pa ndarës mijëshe ose sqaro pjesën dhjetore."
                :"El número es ambiguo: puede indicar decimales o miles. Escríbelo sin separador de miles, o aclara el decimal.";
        BigDecimal n=new BigDecimal(number.replace(',','.'));
        if(n.signum()<0)return language==1?"Indica una velocità non negativa."
            :language==2?"Trego një shpejtësi jo negative.":"Indica una velocidad no negativa.";
        BigDecimal result=from.equals("mph")?n.multiply(FACTOR):n.divide(FACTOR,6,RoundingMode.HALF_UP);
        boolean rounded=from.equals("km/h")&&result.multiply(FACTOR).compareTo(n)!=0;
        String prefix=language==1?"Velocità: ":language==2?"Shpejtësia: ":"Velocidad: ";
        String suffix=language==1?". Non è una distanza.":language==2?". Kjo nuk është një distancë.":". No es una distancia.";
        return prefix+fmt(n)+" "+from+(rounded?" ≈ ":" = ")+fmt(result)+" "+to+suffix;
    }
}
'''
assert old_convert.count('BigDecimal result=from.equals("mph")?n.multiply(FACTOR):n.divide(FACTOR,6,RoundingMode.HALF_UP);')==1
assert old_convert.count('boolean rounded=from.equals("km/h")&&result.multiply(FACTOR).compareTo(n)!=0;')==1
s=s[:start]+new_convert
assert s.replace(add+marker,marker).replace(replacement,anchor).replace(new_convert,old_convert).encode("utf-8")==old
# Exact old parse/anchor/distance math untouched and original speed factor exact.
assert s.count('private static final BigDecimal FACTOR=new BigDecimal("1.609344");')==1
original=old.decode("utf-8")
assert s[s.index("    private static BigDecimal anchorKmh("):s.index("    private static String convert(")]==original[original.index("    private static BigDecimal anchorKmh("):original.index("    private static String convert(")]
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
print("LUNA_SPEED_LOCALES_EXACT_MAP_62_118_DELTA",json.dumps(changed,sort_keys=True),flush=True)
print("LUNA_SPEED_LOCALES_MAP_SHA256",sha(sys.argv[2]),flush=True)
