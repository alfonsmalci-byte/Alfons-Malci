#!/usr/bin/env python3
"""Offline Cloudflare Workers AI policy fixture; no network, credentials or integration."""
import re
import unittest
from dataclasses import dataclass, replace

MODEL = "@cf/google/gemma-4-26b-a4b-it"
DAY = 86400
COOLDOWN = 1800
FRESH = 900
EXPECTED = "TOTAL 23 EUR"
DISABLED_MODEL = {5035, 3042, 5028, 5007}
DEMO_ACCOUNT = "0"*32

@dataclass(frozen=True)
class Evidence:
    # Produced only by a future independently authenticated account verifier.
    # This fixture has no verifier; test-only evidence never authorizes a real request.
    account: str
    plan: str
    model: str
    verified_at: int
    direct: bool

@dataclass(frozen=True)
class State:
    day: int = -1
    attempts: int = 0
    not_before: int = 0
    verdict: str = "disabled"

@dataclass(frozen=True)
class Reservation:
    state: State
    url: str
    body: dict

def reserve(state, now, account, evidence=None, *, enabled=False, local_mode=True):
    """Return no work unless explicit opt-in and fresh exact route evidence.
    An operational caller would have to persist the reservation before sending.
    """
    if state.verdict in {"disabled-model", "recheck-account"} or now < state.not_before:
        return None
    if not enabled or local_mode or evidence is None or not re.fullmatch(r"[a-f0-9]{32}", account):
        return None
    if (evidence.account != account or evidence.plan != "workers-free" or evidence.model != MODEL
        or evidence.direct is not True or not 0 <= now-evidence.verified_at <= FRESH):
        return None
    day = now // DAY
    if day < state.day:
        return None
    attempts = state.attempts if state.day == day else 0
    if attempts >= 2:
        return None
    reserved = State(day, attempts+1, (day+1)*DAY, "reserved")
    url=f"https://api.cloudflare.com/client/v4/accounts/{account}/ai/v1/chat/completions"
    return Reservation(reserved, url, {"model":MODEL,
        "messages":[{"role":"user","content":"Devuelve exactamente: TOTAL 23 EUR"}],
        "max_completion_tokens":32, "stream":False, "store":False,
        "options":{"rejectIfBusy":True}})

def classify(reservation, now, status, payload):
    """Retain only enumerated verdict and times, not error messages or text."""
    state=reservation.state
    if state.verdict != "reserved":
        raise ValueError("Invalid probe reservation")
    tomorrow=max(state.not_before,(now//DAY+1)*DAY)
    # A transport error/default outcome keeps the daily reservation (no retry).
    again=replace(state, not_before=tomorrow, verdict="unconfirmed")
    if type(status) is not int or not isinstance(payload,dict):
        return again
    codes=set()
    errors=payload.get("errors",[])
    if isinstance(errors,list):
        codes.update(item["code"] for item in errors if isinstance(item,dict) and type(item.get("code")) is int)
    error=payload.get("error")
    if isinstance(error,dict):
        c=error.get("code")
        if type(c) is int or (type(c) is str and re.fullmatch(r"[0-9]{4}",c)):
            codes.add(int(c))
    if codes & DISABLED_MODEL or status in {404,410}:
        return replace(again,verdict="disabled-model")
    if status in {401,403}:
        return replace(again,verdict="recheck-account")
    if status==429 and 3036 in codes:
        return replace(again,verdict="daily-limit")
    if status==429 and codes=={3040}:
        retry=now+COOLDOWN if state.attempts==1 and now//DAY==state.day else tomorrow
        return replace(again,not_before=retry,verdict="busy")
    if status!=200 or payload.get("success") is False or "error" in payload or errors:
        return again
    try:
        choice,=payload["choices"]
        if (payload["model"]==MODEL and choice["finish_reason"]=="stop"
            and choice["message"]["content"].strip()==EXPECTED):
            return replace(again,verdict="synthetic-ok")
    except (TypeError,KeyError,ValueError,AttributeError):
        pass
    return again

class ProbeQA(unittest.TestCase):
    now=20*DAY+60
    def ready(self,state=State(),now=None,evidence=None):
        now=self.now if now is None else now
        actual=evidence or Evidence(DEMO_ACCOUNT,"workers-free",MODEL,now,True)
        return reserve(state,now,DEMO_ACCOUNT,actual,enabled=True,local_mode=False)
    def test_denies_default_local_paid_unknown_stale_other_account_and_gateway(self):
        e=Evidence(DEMO_ACCOUNT,"workers-free",MODEL,self.now,True)
        assert reserve(State(),self.now,DEMO_ACCOUNT,e) is None
        assert reserve(State(),self.now,DEMO_ACCOUNT,e,enabled=True) is None
        assert reserve(State(),self.now,DEMO_ACCOUNT,enabled=True,local_mode=False) is None
        for bad in [replace(e,plan="workers-paid"),replace(e,plan="?"),replace(e,direct=False),
                    replace(e,account="a"*32),replace(e,model="other"),
                    replace(e,verified_at=self.now-FRESH-1),replace(e,verified_at=self.now+1)]:
            assert self.ready(evidence=bad) is None
        assert reserve(State(),self.now,DEMO_ACCOUNT+"/gateway",e,enabled=True,local_mode=False) is None
    def test_only_fixed_prompt_and_endpoint(self):
        req=self.ready()
        self.assertEqual(req.url,f"https://api.cloudflare.com/client/v4/accounts/{DEMO_ACCOUNT}/ai/v1/chat/completions")
        self.assertEqual(req.body["messages"],[{"role":"user","content":"Devuelve exactamente: TOTAL 23 EUR"}])
        self.assertEqual(set(req.body),{"model","messages","max_completion_tokens","stream","store","options"})
        self.assertEqual(req.body["max_completion_tokens"],32)
        self.assertIs(req.body["store"],False)
        self.assertIsNone(self.ready(req.state)) # interrupted after reservation
    def test_distinguishes_limit_until_midnight_utc(self):
        req=self.ready()
        state=classify(req,self.now,429,{"errors":[{"code":3036},{"code":3040}]})
        self.assertEqual((state.verdict,state.not_before),("daily-limit",21*DAY))
        self.assertIsNone(self.ready(state,21*DAY-1))
        self.assertIsNotNone(self.ready(state,21*DAY))
    def test_busy_retries_only_once_at_delayed_time(self):
        req=self.ready()
        error={"error":{"code":"3040","message":"not logged"}}
        busy=classify(req,self.now,429,error)
        self.assertEqual((busy.verdict,busy.not_before),("busy",self.now+COOLDOWN))
        self.assertIsNone(self.ready(busy,self.now+COOLDOWN-1))
        retry=self.ready(busy,self.now+COOLDOWN)
        self.assertEqual(retry.state.attempts,2)
        again=classify(retry,self.now+COOLDOWN,429,error)
        self.assertIsNone(self.ready(again,21*DAY-1))
    def test_paid_missing_and_deprecated_fail_closed(self):
        for status,code in [(403,5035),(404,3042),(410,5028),(400,5007)]:
            result=classify(self.ready(),self.now,status,{"errors":[{"code":code}]})
            self.assertEqual(result.verdict,"disabled-model")
            self.assertIsNone(self.ready(result,25*DAY))
    def test_redirect_timeout_unknown_and_auth_no_retry_loop(self):
        for status,payload in [(302,{}),(408,None),(429,{"error":{"code":"unknown"}}),(200,{"success":False})]:
            result=classify(self.ready(),self.now,status,payload)
            self.assertEqual(result.verdict,"unconfirmed")
            self.assertIsNone(self.ready(result,self.now+COOLDOWN))
        auth=classify(self.ready(),self.now,401,{})
        self.assertEqual(auth.verdict,"recheck-account")
        self.assertIsNone(self.ready(auth,25*DAY))
    def test_success_is_synthetic_only_no_response_retained(self):
        reply={"model":MODEL,"choices":[{"finish_reason":"stop","message":{"content":EXPECTED}}]}
        result=classify(self.ready(),self.now,200,reply)
        self.assertEqual(result.verdict,"synthetic-ok")
        self.assertNotIn(EXPECTED,repr(result))
        reply["model"]="unreviewed-model"
        self.assertEqual(classify(self.ready(),self.now,200,reply).verdict,"unconfirmed")

if __name__=="__main__":
    unittest.main()
