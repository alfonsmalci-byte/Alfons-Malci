import hashlib,json,pathlib,subprocess,sys
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
m=json.load(open(sys.argv[1]))["after"]
assert len(m["product_tree"])==62 and len(m["qa_tree"])==118
p=pathlib.Path("android-autonoma/app/src/main/java/org/luna/autonoma/LocalTools.java")
old=p.read_bytes()
assert sha(p)==m["product_tree"][str(p)]=="5122b9627f29728aa401c49deb04245ae291d7238b07432433b7c63fbb3a5c5d"
s=old.decode("utf-8")
def once(a,b):
    global s
    assert s.count(a)==1,(a,s.count(a))
    s=s.replace(a,b,1)
marker="    private static final DateTimeFormatter TIME = DateTimeFormatter.ofPattern(\"HH:mm\", SPANISH);\n"
extra=r'''    // Explicit device-local clock queries; no remote clocks, location inference
    // or accent-folded arbitrary text. Only the new IT/SQ forms use this route.
    private static final Pattern CLOCK_LOCALE_TEXT=Pattern.compile("[A-Za-zÀÈÉÌÒÙàèéìòùËëÇç '’?]+");
    private static final Pattern CLOCK_IT_TIME=Pattern.compile("^(?:(?:che ore sono|che ora [èe])(?: adesso| sul mio telefono)?|dimmi l['’]ora)$");
    private static final Pattern CLOCK_IT_DATE=Pattern.compile("^(?:che giorno [èe] oggi|che data [èe] oggi|qual [èe] la data di oggi|dimmi la data di oggi)$");
    private static final Pattern CLOCK_SQ_TIME=Pattern.compile("^sa [eë]sht[eë] ora(?: tani| n[eë] telefonin tim)?$");
    private static final Pattern CLOCK_SQ_DATE=Pattern.compile("^(?:[cç]far[eë] dat[eë] [eë]sht[eë] sot|[cç]far[eë] dit[eë] [eë]sht[eë] sot|cila [eë]sht[eë] data e sotme)$");
    private static final DateTimeFormatter CLOCK_DATE=DateTimeFormatter.ofPattern("dd/MM/uuuu",Locale.ROOT);
    private static final DateTimeFormatter CLOCK_TIME=DateTimeFormatter.ofPattern("HH:mm",Locale.ROOT);
    // ISO weekday 1 (Monday) through 7 (Sunday); no platform-locale drift.
    private static final String[] CLOCK_IT_DAYS={"lunedì","martedì","mercoledì","giovedì","venerdì","sabato","domenica"};
    private static final String[] CLOCK_SQ_DAYS={"e hënë","e martë","e mërkurë","e enjte","e premte","e shtunë","e diel"};
'''
once(marker,marker+extra)
hook="    static String route(String input, Clock clock) {"
method=r'''    private static String localizedClock(String input,Clock clock){
        // Inspect original input before stripping; do not make a quoted,
        // multiline, malformed or compound request into a clock lookup.
        if(input==null||input.length()>100||!CLOCK_LOCALE_TEXT.matcher(input).matches())return null;
        String t=input.strip().toLowerCase(Locale.ROOT).replaceFirst("\\?$","").replaceAll(" +"," ").strip();
        boolean itTime=CLOCK_IT_TIME.matcher(t).matches(),itDate=CLOCK_IT_DATE.matcher(t).matches();
        boolean sqTime=CLOCK_SQ_TIME.matcher(t).matches(),sqDate=CLOCK_SQ_DATE.matcher(t).matches();
        if(!itTime&&!itDate&&!sqTime&&!sqDate)return null;
        // One sample in the clock's device zone. The zone setting is not a
        // physical location, and the offset disambiguates the DST overlap.
        ZonedDateTime now=ZonedDateTime.now(clock);
        String zone=now.getZone().getId();
        String offset=now.getOffset().getId();
        if(offset.equals("Z"))offset="+00:00";
        int weekday=now.getDayOfWeek().getValue()-1;
        if(itTime)return "Sono le "+now.format(CLOCK_TIME)+" (ora del dispositivo, fuso impostato: "+zone+", UTC"+offset+").";
        if(itDate)return "Oggi è "+CLOCK_IT_DAYS[weekday]+" "+now.format(CLOCK_DATE)+" (data del dispositivo, fuso impostato: "+zone+", UTC"+offset+").";
        if(sqTime)return "Ora është "+now.format(CLOCK_TIME)+" (ora e pajisjes, zona orare e caktuar: "+zone+", UTC"+offset+").";
        return "Sot është "+CLOCK_SQ_DAYS[weekday]+", "+now.format(CLOCK_DATE)+" (data e pajisjes, zona orare e caktuar: "+zone+", UTC"+offset+").";
    }

'''
once(hook,method+hook)
anchor="        var root = SIMPLE_ROOT.matcher(raw);"
insertion="        String deviceClock=localizedClock(input,clock);\n        if(deviceClock!=null)return deviceClock;\n\n"
once(anchor,insertion+anchor)
assert s.replace(marker+extra,marker).replace(method+hook,hook).replace(insertion+anchor,anchor).encode("utf-8")==old
# Exact previous Spanish switch, calculator, and historical paths untouched.
original=old.decode("utf-8")
assert s[s.index("        switch (normalized) {"):s.index(insertion)]==original[original.index("        switch (normalized) {"):original.index(anchor)]
assert s[s.index(anchor):]==original[original.index(anchor):]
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
print("LUNA_CLOCK_LOCALES_EXACT_MAP_62_118_DELTA",json.dumps(changed,sort_keys=True),flush=True)
print("LUNA_CLOCK_LOCALES_MAP_SHA256",sha(sys.argv[2]),flush=True)
