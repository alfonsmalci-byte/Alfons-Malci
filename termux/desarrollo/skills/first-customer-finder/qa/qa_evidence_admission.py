"""Offline contrast for dated public evidence, not an automated source verifier.
Run from the vendored renderer folder or pass a known exact renderer path.
A reviewed observation is required; URLs/booleans alone cannot verify themselves.
No network, no profile credentials, no outreach, no production integration.
"""
import datetime as dt
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.parse import urlsplit
UTC=dt.timezone.utc

def timestamp(value):
    if not isinstance(value,str):
        raise ValueError("timestamp required")
    t=dt.datetime.fromisoformat(value.replace("Z","+00:00"))
    if t.tzinfo is None:
        raise ValueError("timezone required")
    return t.astimezone(UTC)

def reject_reasons(row, now):
    """Gate for a confirmed, currently actionable paid assignment, not a generic lead.
    Fields are human-reviewed evidence observations, NOT source assertions verified here.
    """
    reasons=[]
    try:
        u=urlsplit(row["url"])
        if u.scheme!="https" or not u.hostname or u.username or u.password or u.port not in (None,443):
            reasons.append("invalid_source")
        verified=timestamp(row["reviewed_at"])
        if not (dt.timedelta(0)<=now-verified<=dt.timedelta(hours=24)):
            reasons.append("stale_or_future_review")
    except (ValueError,TypeError,KeyError):
        reasons.append("invalid_source_or_review")
    if row.get("source_reopened") is not True:
        reasons.append("source_not_reopened")
    if row.get("buyer_signal")!="specific_assignment":
        reasons.append("no_specific_assignment")
    expiry=row.get("deadline")
    try:
        if row.get("availability")!="open" or (expiry is not None and timestamp(expiry)<=now):
            reasons.append("closed_or_not_confirmed_open")
    except (ValueError,TypeError):
        reasons.append("invalid_deadline")
    if row.get("location_eligible") is not True:
        reasons.append("location_not_confirmed")
    if row.get("requirements_eligible") is not True:
        reasons.append("requirements_not_confirmed")
    if row.get("paid_onboarding_or_none") is not True:
        reasons.append("unpaid_or_unknown_onboarding")
    if row.get("pay_terms_known") is not True:
        reasons.append("payment_not_confirmed")
    if row.get("zero_upfront_verified") is not True:
        reasons.append("upfront_cost_not_confirmed")
    return reasons

def main():
    renderer=Path(sys.argv[1] if len(sys.argv)>1 else Path(__file__).with_name("generate_report.py")).resolve()
    now=timestamp("2026-12-29T06:59:30Z")
    rows=json.loads(Path(__file__).with_name("dated-controls.json").read_text())
    # Public evidence, manually observed; requirements assessed against a generic
    # synthetic applicant without confirmed location/skills, not a person's profile.
    results=[(r["id"],reject_reasons(r,now)) for r in rows]
    assert all(why for _,why in results)
    byid=dict(results)
    assert "closed_or_not_confirmed_open" in byid["proz-proofread"]
    assert {"closed_or_not_confirmed_open","unpaid_or_unknown_onboarding"}<=set(byid["proz-testing"])
    assert "location_not_confirmed" in byid["imerit"]
    assert "no_specific_assignment" in byid["proz-roster"]
    assert {"no_specific_assignment","requirements_not_confirmed","payment_not_confirmed"}<=set(byid["welo"])
    assert "source_not_reopened" in byid["lugotara"]
    positive={**rows[0],"url":"https://example.com/synthetic","source_reopened":True,"buyer_signal":"specific_assignment","availability":"open","deadline":"2027-01-02T00:00:00Z","location_eligible":True,"requirements_eligible":True,"paid_onboarding_or_none":True,"pay_terms_known":True,"zero_upfront_verified":True}
    assert reject_reasons(positive,now)==[]
    for key in ("source_reopened","location_eligible","requirements_eligible","paid_onboarding_or_none","pay_terms_known","zero_upfront_verified"):
        for bad in (False,None,1,"true"):
            assert reject_reasons({**positive,key:bad},now),(key,bad)
    assert reject_reasons({**positive,"deadline":"2026-12-29T06:59:30Z"},now)
    assert reject_reasons({**positive,"reviewed_at":"2026-12-30T00:00:00Z"},now)
    assert reject_reasons({**positive,"reviewed_at":"2026-12-27T00:00:00Z"},now)
    assert reject_reasons({**positive,"url":"https://user:pass@example.com/"},now)
    # The original renderer trusts prospect arrays. Deliberately adversarial fixture
    # marks every source high-intent. It is local synthetic input, never a report to send.
    all_prospects=[{"name":r["id"],"stage":"High intent","score":95,
                   "source":{"url":r["url"],"title":"Original public source"}} for r in rows]
    raw={"title":"QA only — adversarial false positive","prospects":all_prospects}
    admitted=[p for p in all_prospects if not byid[p["name"]]]
    assert admitted==[]
    filtered={"title":"QA only — dated evidence admission","prospects":admitted,
              "verdict":"No currently actionable paid assignment was verified.",
              "limits":["Reviewed sources only, no outreach or account activity."]}
    times={}
    with tempfile.TemporaryDirectory() as d:
        for name,obj in (("baseline",raw),("gated",filtered)):
            path=Path(d)/f"{name}.json";output=Path(d)/f"{name}.html"
            path.write_text(json.dumps(obj))
            start=time.perf_counter_ns()
            cp=subprocess.run([sys.executable,"-I","-S","-B",str(renderer),str(path),str(output)],capture_output=True,check=True)
            times[name]=(time.perf_counter_ns()-start)/1e6
            html=output.read_text()
            if name=="baseline":
                assert '<span class="sub">(6 high intent)</span>' in html and html.count('class="prospect"')==6
            else:
                assert 'No qualified prospects supplied.' in html and 'class="prospect"' not in html
                assert '<span class="sub">(0 high intent)</span>' in html
    print(json.dumps({"as_of_utc":now.isoformat(),"public_controls":results,"admitted":len(admitted),"synthetic_positive_control":"pass","negative_mutations":28,"baseline_renderer_high_intent":6,"gated_renderer_high_intent":0,"cli_render_wall_ms":times,"limits":"Review-time classifications are inputs; no automated live verification, no performance claim for discovery."},indent=2))
if __name__=="__main__":
    main()
