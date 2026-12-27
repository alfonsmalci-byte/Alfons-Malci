import hashlib,json,subprocess,re,time,sys
# Explicit curated regional scope; all P36 and label values are fetched from Wikidata.
# Genitives in Albanian are separately reviewed by the app; they are not dataset claims.
ids="Q222 Q38 Q29 Q142 Q183 Q41 Q45 Q218 Q40 Q20 Q33 Q34 Q36 Q16".split()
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
rows=[]
for qid in ids:
    try:
        country,cd=pinned(qid)
        cityid,claim,rank,refs=capital(country)
        city,sd=pinned(cityid)
        row={"country":qid,"country_rev":country["lastrevid"],"country_sha":cd,"country_labels":labels(country),"capital":cityid,"capital_rev":city["lastrevid"],"capital_sha":sd,"capital_labels":labels(city),"p36":claim,"rank":rank,"references":refs}
        rows.append(row); print("LUNA_CAPITAL_RECORD "+json.dumps(row,ensure_ascii=False,sort_keys=True),flush=True)
    except Exception as e:
        print("LUNA_CAPITAL_EXCLUDED "+qid+" "+repr(e)[:600],flush=True)
assert len(rows)>=9, len(rows)
print("LUNA_CAPITAL_PINNED_SCOPE "+json.dumps(rows,ensure_ascii=False,sort_keys=True),flush=True)
print("LUNA_CAPITAL_DATA_CC0_READ_ONLY_PASS",len(rows),flush=True)
