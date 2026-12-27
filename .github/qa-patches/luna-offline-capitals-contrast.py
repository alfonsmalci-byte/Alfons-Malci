import hashlib,json,subprocess,re,time,sys
# Explicit curated regional scope; all P36 and label values are fetched from Wikidata.
# Genitives in Albanian are separately reviewed by the app; they are not dataset claims.
prior=json.loads("[{\"capital\":\"Q19689\",\"capital_labels\":{\"es\":\"Tirana\",\"it\":\"Tirana\",\"sq\":\"Tirana\"},\"capital_rev\":2583290508,\"capital_sha\":\"82d44c831992d404ba72c9eb6d82244180219044ae52b82e1c40172edc25a225\",\"country\":\"Q222\",\"country_labels\":{\"es\":\"Albania\",\"it\":\"Albania\",\"sq\":\"Shqipëria\"},\"country_rev\":2588589979,\"country_sha\":\"633197bb971752bb0f9dc7b035e1368d8521a5c304fcc0d3fb626e3c9608dfb0\",\"p36\":\"q222$10130659-B24B-4A50-B2B1-5E216B3ED30E\",\"rank\":\"normal\",\"references\":1},{\"capital\":\"Q220\",\"capital_labels\":{\"es\":\"Roma\",\"it\":\"Roma\",\"sq\":\"Romë\"},\"capital_rev\":2588500142,\"capital_sha\":\"3ff3fdf4653d59f1b4fb83bb53c4bb7b7f22284f986ed7ac66318c4ebac3aa27\",\"country\":\"Q38\",\"country_labels\":{\"es\":\"Italia\",\"it\":\"Italia\",\"sq\":\"Italia\"},\"country_rev\":2588323841,\"country_sha\":\"5ef0231923836746b049a841e475637c3ab95d92c618c6590b9e332431f754aa\",\"p36\":\"q38$D5EB0888-3275-4B9F-A371-ED66DA7CAAB2\",\"rank\":\"preferred\",\"references\":1},{\"capital\":\"Q2807\",\"capital_labels\":{\"es\":\"Madrid\",\"it\":\"Madrid\",\"sq\":\"Madridi\"},\"capital_rev\":2588675943,\"capital_sha\":\"20d58fec5de03669dd0044c53c144dbf4034e8a4013fcc6978cf54da7b02fe00\",\"country\":\"Q29\",\"country_labels\":{\"es\":\"España\",\"it\":\"Spagna\",\"sq\":\"Spanja\"},\"country_rev\":2587509186,\"country_sha\":\"8e534afb53d40f27a89c24f5c24da67ccf5d198c4f74b764eb7412bb31b00061\",\"p36\":\"q29$946C671C-6198-4B49-B8E5-A9E616E125BF\",\"rank\":\"preferred\",\"references\":2},{\"capital\":\"Q19660\",\"capital_labels\":{\"es\":\"Bucarest\",\"it\":\"Bucarest\",\"sq\":\"Bukureshti\"},\"capital_rev\":2588695187,\"capital_sha\":\"ad8c32e1b25eacfcc95ff1567cc3627ab02e394e713244141fb32c5a5b050065\",\"country\":\"Q218\",\"country_labels\":{\"es\":\"Rumania\",\"it\":\"Romania\",\"sq\":\"Rumania\"},\"country_rev\":2587511498,\"country_sha\":\"f5685589ab4c9839263f4b3f00e3e51a8348e6cfe4eb04935933a0ae437b17ab\",\"p36\":\"q218$B9CA8F0B-6E15-4F28-9FF6-297D55DC3A93\",\"rank\":\"normal\",\"references\":0},{\"capital\":\"Q1741\",\"capital_labels\":{\"es\":\"Viena\",\"it\":\"Vienna\",\"sq\":\"Vjena\"},\"capital_rev\":2588332062,\"capital_sha\":\"7f44246a962dc2f3e677a885e9c34b17680139318c408d70c8ebeeb484572c25\",\"country\":\"Q40\",\"country_labels\":{\"es\":\"Austria\",\"it\":\"Austria\",\"sq\":\"Austria\"},\"country_rev\":2589026058,\"country_sha\":\"a3b32669eeb89429bcf5dca5e62502c466976aed13af6662a591eca91d076117\",\"p36\":\"q40$5FCB125A-CAA5-4351-82AD-4ABD595E7A98\",\"rank\":\"normal\",\"references\":1},{\"capital\":\"Q1757\",\"capital_labels\":{\"es\":\"Helsinki\",\"it\":\"Helsinki\",\"sq\":\"Helsinki\"},\"capital_rev\":2588572278,\"capital_sha\":\"a269ba33ce260edc403d34ce7af5262c7f8ac237068e30b6fe677d33caae3c65\",\"country\":\"Q33\",\"country_labels\":{\"es\":\"Finlandia\",\"it\":\"Finlandia\",\"sq\":\"Finlanda\"},\"country_rev\":2588323588,\"country_sha\":\"118ff6ad53a42b8f657c1892b622e53e0572d481c328d299a7113f14e7345d22\",\"p36\":\"q33$D0472690-0F96-4CD5-9275-01DE9246835A\",\"rank\":\"preferred\",\"references\":1},{\"capital\":\"Q1754\",\"capital_labels\":{\"es\":\"Estocolmo\",\"it\":\"Stoccolma\",\"sq\":\"Stokholmi\"},\"capital_rev\":2588332092,\"capital_sha\":\"38bcdf21361df1c3e700c5c56873faaf10c602a396583eba5fc924d211ace753\",\"country\":\"Q34\",\"country_labels\":{\"es\":\"Suecia\",\"it\":\"Svezia\",\"sq\":\"Suedia\"},\"country_rev\":2588323636,\"country_sha\":\"1a1f70f5b7b787d98ac57dd5d6389cccd34a14f34d3b5c38038e0bce519fc4ea\",\"p36\":\"Q34$29dffe8a-4325-956d-eb86-87b763bfb638\",\"rank\":\"normal\",\"references\":0},{\"capital\":\"Q1930\",\"capital_labels\":{\"es\":\"Ottawa\",\"it\":\"Ottawa\",\"sq\":\"Ottawa\"},\"capital_rev\":2588607649,\"capital_sha\":\"6ad6cca99f1ba61fd525deb62d7828fe1ea7481e88f5d031697b2a2c9b7d41aa\",\"country\":\"Q16\",\"country_labels\":{\"es\":\"Canadá\",\"it\":\"Canada\",\"sq\":\"Kanadaja\"},\"country_rev\":2588585159,\"country_sha\":\"9ac43b9dce1c2286c7db8d11ee57348548ba2a30ea62a54ef3df1bb0dcadcdb2\",\"p36\":\"q16$B77FAC7C-4711-4C6E-8500-37A0F6EB5590\",\"rank\":\"normal\",\"references\":1}]")
fixed={r["country"]:r for r in prior}
ids=list(fixed)+"Q31 Q224 Q215 Q214 Q213 Q35 Q28 Q27".split()
geo_url="https://download.geonames.org/export/dump/countryInfo.txt"
geo_raw=subprocess.check_output(["curl","-q","--proto","=https","--proto-redir","=https","-fLsS","--connect-timeout","10","--max-time","25","--max-filesize","262144",geo_url]);assert len(geo_raw)<=262144 and hashlib.sha256(geo_raw).hexdigest()=="79f8f59ea01cbb40438bf1856dd6c2ff201f03f8fc72d0530b2646aaf603ef04"
header=next(l for l in geo_raw.decode("utf-8").splitlines() if l.startswith("#ISO"))
assert header.lstrip("#").split("\t")[:6]==["ISO","ISO3","ISO-Numeric","fips","Country","Capital"],header
geo={}
for line in geo_raw.decode("utf-8").splitlines():
    if line.startswith("#") or not line:continue
    fields=line.split("\t");assert len(fields)>=6
    assert fields[0] not in geo;geo[fields[0]]=fields[5]
geo_sha=hashlib.sha256(geo_raw).hexdigest();print("LUNA_CAPITAL_GEONAMES_CC_BY_4 "+geo_sha+" "+str(len(geo_raw)),flush=True)
assert len(geo)>=240
base="https://www.wikidata.org/wiki/Special:EntityData/"
def get(qid,revision=None):
    assert re.fullmatch(r"Q[0-9]+",qid)
    if revision is not None:assert isinstance(revision,int) and revision>0
    url=base+qid+".json"+("?revision="+str(revision) if revision else "")
    raw=subprocess.check_output(["curl","-q","--proto","=https","--proto-redir","=https","-fLsS","--connect-timeout","10","--max-time","25","--max-filesize","2097152","-H","User-Agent: LunaOfflineCapitalAudit/1.0 (public data quality QA; bounded synthetic review)",url])
    assert len(raw)<=2097152
    body=json.loads(raw)
    item=body["entities"][qid]
    assert item["id"]==qid and item["type"]=="item"
    if revision is not None: assert item["lastrevid"]==revision,(qid,item.get("lastrevid"),revision)
    time.sleep(.15)
    return item,hashlib.sha256(raw).hexdigest()
def pinned(qid):
    pinned_record=next((x for x in prior if x["country"]==qid or x["capital"]==qid),None)
    if pinned_record:
        prefix="country" if pinned_record["country"]==qid else "capital"
        item,digest=get(qid,pinned_record[prefix+"_rev"])
        assert digest==pinned_record[prefix+"_sha"],(qid,digest)
        return item,digest
    fresh,_=get(qid)
    assert isinstance(fresh.get("lastrevid"),int)
    item,digest=get(qid,fresh["lastrevid"])
    return item,digest
def labels(item):
    result={lang:item["labels"][lang]["value"] for lang in ("es","it","sq")}
    assert all(1<=len(x)<=60 and re.fullmatch(r"[^\t\r\n\x00-\x1f]+",x) for x in result.values())
    return result
def capital(item):
    # Reject qualifiers that could identify a different administrative/temporal scope.
    candidates=[]; declined=[]
    for claim in item["claims"].get("P36",[]):
        q=claim.get("qualifiers",{})
        if claim["rank"]=="deprecated" or "P582" in q:continue
        if set(q)-{"P580"}:
            declined.append((claim["id"],sorted(q)));continue
        snak=claim["mainsnak"]
        if snak["snaktype"]!="value" or snak["datavalue"]["type"]!="wikibase-entityid":
            declined.append((claim["id"],"nonvalue"));continue
        if "P580" in q:
            for start in q["P580"]:
                assert start["snaktype"]=="value" and start["datavalue"]["type"]=="time"
                year=int(start["datavalue"]["value"]["time"].split("-")[0]); assert year<=2026,(item["id"],year)
        candidates.append(claim)
    assert not declined,(item["id"],declined)
    assert len(candidates)==1,(item["id"],[(c["id"],c["rank"]) for c in candidates])
    c=candidates[0]
    return c["mainsnak"]["datavalue"]["value"]["id"],c["id"],c["rank"],len(c.get("references",[]))
def iso(item):
    values={c["mainsnak"]["datavalue"]["value"] for c in item["claims"]["P297"] if c["rank"]!="deprecated" and c["mainsnak"]["snaktype"]=="value" and "P582" not in c.get("qualifiers",{})}
    assert len(values)==1,values
    return next(iter(values))
rows=[]
for qid in ids:
    try:
        country,cd=pinned(qid)
        cityid,claim,rank,refs=capital(country)
        city,sd=pinned(cityid)
        row={"country":qid,"country_rev":country["lastrevid"],"country_sha":cd,"country_labels":labels(country),"capital":cityid,"capital_rev":city["lastrevid"],"capital_sha":sd,"capital_labels":labels(city),"p36":claim,"rank":rank,"references":refs}
        code=iso(country);geoname=geo[code]
        en=city["labels"]["en"]["value"]
        names={en}|{a["value"] for a in city.get("aliases",{}).get("en",[])}
        assert geoname in names,(qid,geoname,names)
        row.update(iso=code,geonames_capital=geoname,geonames_sha=geo_sha)
        rows.append(row); print("LUNA_CAPITAL_RECORD "+json.dumps(row,ensure_ascii=False,sort_keys=True),flush=True)
    except Exception as e:
        print("LUNA_CAPITAL_EXCLUDED "+qid+" "+repr(e)[:600],flush=True)
assert len(rows)>=10, len(rows)
print("LUNA_CAPITAL_PINNED_SCOPE "+json.dumps(rows,ensure_ascii=False,sort_keys=True),flush=True)
print("LUNA_CAPITAL_DATA_CC0_READ_ONLY_PASS",len(rows),flush=True)
