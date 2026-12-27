import hashlib,json,pathlib,re,subprocess,sys
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
base=pathlib.Path("android-autonoma/app/src/main/java/org/luna/autonoma")
main=base/"MainActivity.java";brain=base/"LunaBrain.java";new=base/"OfflineCapitals.java"
snapshot=pathlib.Path(".github/qa-patches/luna-offline-capitals-snapshot.json")
code=pathlib.Path(".github/qa-patches/luna-offline-capitals-OfflineCapitals.java")
assert subprocess.check_output(["git","hash-object",str(snapshot)]).decode().strip()=="8d7c123c572443a861b1018e8771ff3442a4dc0e"
assert subprocess.check_output(["git","hash-object",str(code)]).decode().strip()=="e9b04f15f226c5ee8d054d1345f8842f5ceba76c"
data=json.loads(snapshot.read_text());rows=data["rows"]
assert data["captured"]=="2026-12-27" and len(rows)==16
assert data["geonames_sha256"]=="79f8f59ea01cbb40438bf1856dd6c2ff201f03f8fc72d0530b2646aaf603ef04"
s=code.read_text();seen=[]
matches=re.findall(r"// Wikidata (Q\d+) rev (\d+), P36 ([^;]+); (Q\d+) rev (\d+)\. GeoNames ([A-Z]{2}) corroborated\.\n\s*new Country\(new String\[\]\[\](\{\{.*?\}\}),new String\[\](\{.*?\})\),",s)
assert len(matches)==16,len(matches)
for row,match in zip(rows,matches):
    q,rev,claim,c,crev,iso,aliases,labels=match
    assert (q,int(rev),claim,c,int(crev),iso)==(row["country"],row["country_rev"],row["p36"],row["capital"],row["capital_rev"],row["iso"])
    assert re.fullmatch(r"[a-f0-9]{64}",row["country_sha"]) and re.fullmatch(r"[a-f0-9]{64}",row["capital_sha"])
    assert row["geonames_sha"]==data["geonames_sha256"]
    a=json.loads(aliases.replace("{","[").replace("}","]"));l=json.loads(labels.replace("{","[").replace("}","]"))
    assert [a[0][0],a[1][0]]==[row["country_labels"]["es"],row["country_labels"]["it"]]
    assert l==[row["capital_labels"][k] for k in ("es","it","sq")]
    seen.append(q)
assert len(set(seen))==16
assert code.stat().st_size<16384 and snapshot.stat().st_size<16384
print("LUNA_OFFLINE_CAPITALS_16_SOURCE_ROWS_EXACT_48_LABELS",sha(snapshot),sha(code),flush=True)
m=json.load(open(sys.argv[1]))["after"]
assert len(m["product_tree"])==61 and len(m["qa_tree"])==118
assert sha(brain)==m["product_tree"][str(brain)]=="1401bd70699460a63081f73766f593178e93ba9ed6826e7ae1daebf8ffd22f6a"
assert sha(main)==m["product_tree"][str(main)]=="3137ae4c794b4446b0ca6d2988c02943c47a182539ec45774317a4e3113dc9ef"
def apply(p,replacements):
    old=p.read_text();value=old
    for a,b in replacements:
        assert value.count(a)==1,(str(p),a,value.count(a))
        value=value.replace(a,b)
    checked=value
    for a,b in reversed(replacements):
        assert checked.count(b)==1;checked=checked.replace(b,a)
    assert checked==old
    p.write_text(value,encoding="utf-8")
apply(brain,[
("enum Route { TOOL, IDENTITY, LOCAL, FREE_EXTERNAL }","enum Route { TOOL, OFFLINE_CAPITAL, IDENTITY, LOCAL, FREE_EXTERNAL }"),
("        if(comparison!=null)return new Result(comparison,Route.TOOL);","        if(comparison!=null)return new Result(comparison,Route.TOOL);\n        String capital=OfflineCapitals.route(user);\n        if(capital!=null)return new Result(capital,Route.OFFLINE_CAPITAL);"),
('Sin modelo puedo hacer cálculos y dar la fecha y hora del móvil. Desde Adjuntar','Sin modelo puedo hacer cálculos, dar la fecha y hora del móvil y consultar una tabla local de capitales de "+OfflineCapitals.coverage()+" países (Wikidata y GeoNames, corte 2026-12-27). Desde Adjuntar')
])
apply(main,[('case TOOL -> "Herramienta local";','case TOOL -> "Herramienta local";\n                case OFFLINE_CAPITAL -> OfflineCapitals.STATUS;')])
assert not new.exists();new.write_bytes(code.read_bytes())
changed={}
for tree in m.values():
    for path,digest in tree.items():
        v=sha(path)
        if v!=digest:changed[path]=v;tree[path]=v
assert set(changed)=={str(brain),str(main)},changed
m["product_tree"][str(new)]=sha(new);changed[str(new)]=sha(new)
names=subprocess.check_output(["git","ls-files","--cached","--others","--exclude-standard","-z","--","android-autonoma","android-cognitive-qa"]).decode().split("\0")
listed={name for name in names if name and pathlib.Path(name).is_file() and not any(part in {"build",".gradle",".cxx","__pycache__"} for part in pathlib.Path(name).parts)}
assert listed==set(m["product_tree"])|set(m["qa_tree"])
assert len(m["product_tree"])==62 and len(m["qa_tree"])==118
pathlib.Path(sys.argv[2]).write_text(json.dumps({"after":m,"changed_from_prior":changed},sort_keys=True,indent=2)+"\n")
print("LUNA_CAPITALS_EXACT_MAP_62_118_DELTA",json.dumps(changed,sort_keys=True),flush=True)
print("LUNA_CAPITALS_MAP_SHA256",sha(sys.argv[2]),flush=True)
