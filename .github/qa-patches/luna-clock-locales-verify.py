import datetime as dt,hashlib,json,pathlib,sys
from zoneinfo import ZoneInfo
from core_rehearsal import read_history,offline
f=pathlib.Path(sys.argv[1]);phase=sys.argv[2];test=f/"device-test"
lines=(test/phase).read_text().splitlines()
got=json.loads(next(l.split("results=",1)[1] for l in lines if l.startswith("INSTRUMENTATION_RESULT: results=")))
zone=(test/(phase+".zone")).read_text().strip()
begin=int((test/(phase+".begin")).read_text().strip())
end=int((test/(phase+".end")).read_text().strip())
assert zone==("America/St_Johns" if phase=="restart" else "Europe/Tirane"),(phase,zone)
assert end>=begin
it_days=["lunedì","martedì","mercoledì","giovedì","venerdì","sabato","domenica"]
sq_days=["e hënë","e martë","e mërkurë","e enjte","e premte","e shtunë","e diel"]
def expected(kind,epoch,zone):
    d=dt.datetime.fromtimestamp(epoch,ZoneInfo(zone))
    time=f"{d.hour:02}:{d.minute:02}";date=f"{d.day:02}/{d.month:02}/{d.year:04}"
    n=int(d.utcoffset().total_seconds());sign="-" if n<0 else "+";n=abs(n)
    assert n%60==0
    offset=f"{sign}{n//3600:02}:{n%3600//60:02}"
    if kind=="es-time":return f"Son las {time} (hora del móvil)."
    if kind=="it-time":return f"Sono le {time} (ora del dispositivo, fuso impostato: {zone}, UTC{offset})."
    if kind=="it-date":return f"Oggi è {it_days[d.weekday()]} {date} (data del dispositivo, fuso impostato: {zone}, UTC{offset})."
    if kind=="sq-time":return f"Ora është {time} (ora e pajisjes, zona orare e caktuar: {zone}, UTC{offset})."
    if kind=="sq-date":return f"Sot është {sq_days[d.weekday()]}, {date} (data e pajisjes, zona orare e caktuar: {zone}, UTC{offset})."
    raise AssertionError(kind)
for r in got:
    assert r["zone"]==zone
    start=r["before_epoch_ms"];stop=r["after_epoch_ms"]
    assert begin*1000<=start<=stop<(end+1)*1000 and stop-start<=22000,(r["tag"],begin,start,stop,end)
    assert r["entries"]==r["file_calls"]==r["asset_calls"]==r["native_returns"]==0
    if r["saved"]:
        assert not r["draft_retained"] and r["kind"] is not None
        # Independently validate the exact string from the device-sampled UTC
        # interval and the actual isolated zone setting, allowing minute roll-over.
        assert r["reply"] in {expected(r["kind"],s,zone) for s in range(start//1000,stop//1000+1)},r
    else:assert r["draft_retained"] and r["kind"] is None
rows=json.loads(json.dumps(read_history(),ensure_ascii=False))
saved=[r for r in got if r["saved"]]
if phase=="baseline":
    assert len(got)==5 and len(saved)==1 and got[-1]["tag"]=="baseline_sq_date"
    assert len(rows)==1 and (rows[0][2],rows[0][3])==(saved[0]["prompt"],saved[0]["reply"])
    (f/"baseline-rows.json").write_text(json.dumps(rows,ensure_ascii=False))
    (f/"baseline-result.json").write_text(json.dumps(got,ensure_ascii=False))
    print("LUNA_CLOCK_LOCALES_BASELINE_SQLITE_OLD_ROWS",len(rows),flush=True)
elif phase=="candidate":
    old=json.loads((f/"baseline-rows.json").read_text())
    old_result=json.loads((f/"baseline-result.json").read_text())
    assert len(got)==16 and len(saved)==8 and got[0]["prompt"]==old_result[-1]["prompt"] and got[0]["tag"]=="recovered_sq_date"
    assert rows[:len(old)]==old and len(rows)==len(old)+len(saved)
    for row,r in zip(rows[len(old):],saved):assert (row[2],row[3])==(r["prompt"],r["reply"]),r["tag"]
    (f/"candidate-rows.json").write_text(json.dumps(rows,ensure_ascii=False))
    print("LUNA_CLOCK_LOCALES_ACTUAL_SQLITE_ROWS",len(old),len(saved),len(rows),flush=True)
elif phase=="restart":
    old=json.loads((f/"candidate-rows.json").read_text())
    assert len(got)==2 and len(saved)==2 and rows[:len(old)]==old and len(rows)==len(old)+2
    for row,r in zip(rows[len(old):],saved):assert (row[2],row[3])==(r["prompt"],r["reply"]),r["tag"]
    m=json.load(open(f/"clock-map.json"))["after"]
    assert len(m["product_tree"])==62 and len(m["qa_tree"])==118
    for tree in m.values():
        for path,digest in tree.items():assert hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()==digest,path
    print("LUNA_CLOCK_LOCALES_RESTART_SQLITE_EXACT_AND_MAP_180_PASS",len(rows),flush=True)
else:raise AssertionError(phase)
offline()
print("LUNA_CLOCK_LOCALES_INDEPENDENT_DEVICE_TIME_INTERVAL_PASS",phase,zone,begin,end,flush=True)
