import hashlib,json,pathlib,subprocess,sys
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
m=json.load(open(sys.argv[1]))["after"]
assert len(m["product_tree"])==62 and len(m["qa_tree"])==118
root=pathlib.Path("android-autonoma/app/src/main/java/org/luna/autonoma")
files={name:root/name for name in ("LunaContext.java","LunaBrain.java","MainActivity.java","LocalStore.java")}
expected={"LunaContext.java":"0b3fcaeb52d7175ae15bf2048e55676fb55c24b80d01a37e454d07887574fa08",
"LunaBrain.java":"2cb1ac1be6450745b9f87e38bc0ed15dd42521ad9c53638b6bbd3f3f6cd88896",
"MainActivity.java":"7f9f90523c85f5fbcbfb97e0c4d017b32071f6a34b3fcb70b408b5c70aaffa42",
"LocalStore.java":"7770fcb0d0b85f0ea2ed72ecb727e803af80fe332707499ce44456c213542e18"}
for n,p in files.items():assert sha(p)==m["product_tree"][str(p)]==expected[n],n
def apply(name,replacements):
    p=files[name];old=p.read_bytes();s=old.decode("utf-8")
    for a,b in replacements:
        assert s.count(a)==1,(name,a,s.count(a));s=s.replace(a,b,1)
    check=s
    for a,b in reversed(replacements):
        assert check.count(b)==1,(name,b);check=check.replace(b,a,1)
    assert check.encode("utf-8")==old
    p.write_bytes(s.encode("utf-8"))
marker="    private static final Pattern CLEAR_NEW_REQUEST=Pattern.compile("
add=r'''    // Explicit, bounded reference to one item of the immediately previous
    // acknowledged list. The context caller must independently verify its
    // committed direct provenance. Do not treat assistant text as factual authority.
    private static final Pattern ORDINAL_REQUEST=Pattern.compile(
        "(?iu)\\A *¿? *(?:(?:ahora|y) +)?(?:por favor +)?(?:explica|describe|detalla|ampl[ií]a|desarrolla) +"
        +"(?:el +(primer|segundo|tercer|cuarto|quinto) +(?:punto|paso|apartado)|"
        +"la +(primera|segunda|tercera|cuarta|quinta) +(?:opci[oó]n|propuesta)) *[?!.]? *\\z");
    private static final Pattern ORDINAL_ROW=Pattern.compile("^([1-5])[.)] +(.+)$");
    private static final Pattern ORDINAL_INLINE=Pattern.compile("(?<![\\p{L}\\p{N}])[1-5][.)] +");
    private static final Pattern ORDINAL_REDACTION=Pattern.compile(
        "(?iu)\\[(?:redacted|omitid[oa]|ocult[oa]|eliminad[oa])\\]|<redacted>|"
        +"\\(respuesta anterior omitida\\)|\\b(?:dato sensible omitido|texto omitido)\\b");
    private static final Pattern ORDINAL_CONTROL=Pattern.compile("(?iu)<\\||</?(?:tool_call|tool_response|tools)>");
    static boolean ordinalContextIntent(String user){
        return user!=null&&user.length()<=100&&ORDINAL_REQUEST.matcher(user).matches();
    }
    private static int ordinalNumber(String user){
        if(!ordinalContextIntent(user))return 0;
        Matcher m=ORDINAL_REQUEST.matcher(user);if(!m.matches())return 0;
        return switch(key(m.group(1)!=null?m.group(1):m.group(2))){
            case "primer","primera"->1;case "segundo","segunda"->2;case "tercer","tercera"->3;
            case "cuarto","cuarta"->4;case "quinto","quinta"->5;default->0;
        };
    }
    /**
     * Project only a literal complete item of a contiguous single-line numbered
     * list, with optional one-line intro. No guessing, scanning another turn,
     * partial item, or unlabeled context augmentation.
     */
    static List<String[]> ordinalExcerpt(String user,String[] verifiedPrior){
        int wanted=ordinalNumber(user);
        if(wanted==0||verifiedPrior==null||verifiedPrior.length!=2||verifiedPrior[0]==null||verifiedPrior[1]==null)return null;
        String request=verifiedPrior[0],reply=verifiedPrior[1];
        if(request.isBlank()||reply.isBlank()||count(request)>400||reply.length()>1600
                ||ORDINAL_REDACTION.matcher(request).find()||ORDINAL_REDACTION.matcher(reply).find()
                ||ORDINAL_CONTROL.matcher(request).find()||ORDINAL_CONTROL.matcher(reply).find()
                ||!clean(request,400,false).equals(request))return null;
        String[] lines=reply.split("\\r?\\n",-1);
        if(lines.length>12)return null;
        int next=1;boolean intro=false;String target=null;
        for(String raw:lines){
            String line=raw.strip();if(line.isEmpty())continue;
            Matcher row=ORDINAL_ROW.matcher(line);
            if(!row.matches()){
                if(next!=1||intro||!line.endsWith(":")||ORDINAL_INLINE.matcher(line).find()||count(line)>100||!clean(line,100,false).equals(line))return null;
                // The only non-item is one bounded intro; never quote it.
                intro=true;continue;
            }
            int label=Integer.parseInt(row.group(1));
            if(label!=next||row.group(2).isBlank()||ORDINAL_INLINE.matcher(row.group(2)).find())return null;
            next++;
            if(label==wanted)target=line;
        }
        if(next<3||target==null)return null;
        String excerpt="Extracto citado (no verificado): "+target;
        if(count(excerpt)>125||!clean(excerpt,125,false).equals(excerpt))return null;
        return List.<String[]>of(new String[]{request,excerpt});
    }

'''
apply("LunaContext.java",[(marker,add+marker)])
# The latest committed pair, not a same-text match from older history or an
# imported/derived prompt. Keep the existing source schema and all rows.
marker="    List<String> recentDirectSubmissions() {"
store_add='''    String[] acknowledgedOrdinalPrior(String uid,String expectedPrompt) {
        if(uid==null||expectedPrompt==null||!LiteralEvidence.eligible(expectedPrompt))return null;
        SQLiteDatabase db=getReadableDatabase();
        if(sourceState(db)!=1)return null;
        try(Cursor c=db.rawQuery("SELECT t.uid,t.prompt,t.reply,s.prompt_sha256,s.origin FROM turns t "
                +"LEFT JOIN turn_source s ON s.uid=t.uid ORDER BY t.id DESC LIMIT 1",null)){
            if(!c.moveToFirst()||!uid.equals(c.getString(0)))return null;
            String prompt=c.getString(1),reply=c.getString(2),hash=c.getString(3),origin=c.getString(4);
            if(!expectedPrompt.equals(prompt)||!digest(prompt).equals(hash)||!"direct_submission".equals(origin)
                    ||!validText(reply)||!LiteralEvidence.eligible(reply.replace("\\r\\n","\\n").replace('\\n',' ')))return null;
            return new String[]{prompt,reply};
        }catch(android.database.sqlite.SQLiteException issue){return null;}
    }

'''
# Python triple string above preserves Java escapes for newline folding.
apply("LocalStore.java",[(marker,store_add+marker)])
apply("MainActivity.java",[
("            String previousLocalInput=null;\n            try {",
 "            String previousLocalInput=null;\n            String[] verifiedOrdinalPrior=null;\n            try {\n                if(LunaContext.ordinalContextIntent(rawText)&&!containsAttachment&&LiteralEvidence.eligible(rawText)){\n                    SubmittedDraft.Entry previous=submittedDraft.read();\n                    if(previous!=null&&!previous.attachment)\n                        verifiedOrdinalPrior=store.acknowledgedOrdinalPrior(previous.id.toString(),previous.text.strip());\n                }"),
("LunaBrain.answer(text,recent,local,external);","LunaBrain.answer(text,recent,local,external,verifiedOrdinalPrior);"),
("answer.text,!draft.attachment && budgetEvidence","answer.text,!draft.attachment && !LunaContext.ordinalContextIntent(text) && budgetEvidence")
])
brain_start="    static Result answer(String user,List<String[]> recent,Answerer local,Answerer freeExternal)throws Exception{"
brain_over='''    static Result answer(String user,List<String[]> recent,Answerer local,Answerer freeExternal)throws Exception{
        return answer(user,recent,local,freeExternal,null);
    }

    // Only the activity's verified, acknowledged direct predecessor may supply
    // an explicit ordinal excerpt. The ordinary recent window is not authority.
    static Result answer(String user,List<String[]> recent,Answerer local,Answerer freeExternal,String[] verifiedOrdinalPrior)throws Exception{'''
brain_anchor="        HeadlineShape headline=HeadlineShape.detect(user);"
brain_add='''        boolean ordinal=LunaContext.ordinalContextIntent(user);
        List<String[]> ordinalHistory=null;
        if(ordinal){
            if(verifiedOrdinalPrior!=null&&verifiedOrdinalPrior.length==2
                    &&LiteralEvidence.eligible(verifiedOrdinalPrior[0])&&verifiedOrdinalPrior[1]!=null
                    &&LiteralEvidence.eligible(verifiedOrdinalPrior[1].replace("\\r\\n","\\n").replace('\\n',' ')))
                ordinalHistory=LunaContext.ordinalExcerpt(user,verifiedOrdinalPrior);
            if(ordinalHistory==null)
                return new Result("No pude identificar ese elemento en una lista anterior directa y comprobable. Indícame el punto u opción concretos; no voy a elegirlos por ti.",Route.TOOL);
        }
'''
apply("LunaBrain.java",[
(brain_start,brain_over),
(brain_anchor,brain_add+brain_anchor),
("                List<String[]> modelRecent=LunaContext.relevantLocalHistory(user,recent);","                List<String[]> modelRecent=ordinal?ordinalHistory:LunaContext.relevantLocalHistory(user,recent);"),
("                   List<String[]> correctionHistory=(repeated(user,response,recent)||generic)","                   List<String[]> correctionHistory=ordinal?modelRecent:(repeated(user,response,recent)||generic)"),
("        if(freeExternal!=null){\n            // Deliberately omit the SQLite history, device memory, and attached system metadata.",
 "        if(ordinal){\n            if(localFailure!=null)throw localFailure;\n            throw new NoModelAvailable(); // the selected prior excerpt is local-only\n        }\n        if(freeExternal!=null){\n            // Deliberately omit the SQLite history, device memory, and attached system metadata.")
])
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
print("LUNA_ORDINAL_EXACT_MAP_62_118_DELTA",json.dumps(changed,sort_keys=True),flush=True)
print("LUNA_ORDINAL_MAP_SHA256",sha(sys.argv[2]),flush=True)
