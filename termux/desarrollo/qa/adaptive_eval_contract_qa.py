#!/usr/bin/env python3
"""Synthetic-host EVAL integration contract. NO production installer or CLI.
Actual idle launcher and route modules remain independently QA-pinned.
No mocked readiness accepted, no old-phase runit trust, no automatic release.
"""
from pathlib import Path
import hashlib,os
import adaptive_actual_descriptor_qa as d
import adaptive_managed_stage_qa as stage
import adaptive_lifecycle_seal_qa as g
import adaptive_code_transaction_qa as tx
import adaptive_idle_boundary_qa as idle
import adaptive_managed_maintenance_qa as policy
import adaptive_direct_routes_qa as routes

class EvalHeld(RuntimeError):pass

def contract(receipt):
    """Check exact cross-component schema/pin compatibility, no managed import."""
    if type(receipt) is not d.Descriptor or receipt.pin!=d.descriptor_pin(receipt) or receipt.package!=stage.DELTA_PIN:
        raise EvalHeld("HELD_DESCRIPTOR")
    if tx.TXN!=idle.TXN or tx.PLAN!=idle.PLAN or tx.POLICY!=idle.POLICY or tx.PACKAGE_PIN!=idle.PACKAGE or tx.PACKAGE_PIN!=receipt.package:
        raise EvalHeld("HELD_TRANSACTION_CONTRACT")
    if g.JOURNAL not in policy.JOURNALS or set(idle.OTHER_JOURNALS)!=set(policy.JOURNALS)-{g.JOURNAL}:
        raise EvalHeld("HELD_JOURNAL_CONTRACT")
    expected=receipt.transaction_input["managed_new"]
    if any(expected.get(n+".py")!=h for n,h in routes.PINS.items()):
        raise EvalHeld("HELD_ROUTE_SOURCE")
    if not callable(routes.install_telegram_routes) or not callable(routes.install_audit_hold) or not callable(idle.IdleRunitAdapter.authorize_intent):
        raise EvalHeld("HELD_ROUTE_LAUNCHER_CONTRACT")
    return True

def fixture_guard(root,receipt,token):
    # This envelope deliberately cannot perform actual phone mutations.
    if receipt.runtime.get("mode")!="HOST_QA" or Path(root).resolve(strict=True).is_relative_to(d.PREFIX.parent):
        raise EvalHeld("HELD_EVAL_FIXTURE_ONLY")
    tx.gate(Path(root),token);return contract(receipt)

def prepare_fixture(root,output_stage,maps,delta,model,binary,receipt,token,confirmation):
    """Only explicit synthetic local confirmation; revalidate before first
    transaction preparation. No service stop, code update or release.
    This is not the eventual user's authorization path.
    """
    fixture_guard(root,receipt,token)
    if confirmation!="SYNTHETIC:"+receipt.pin:raise EvalHeld("HELD_FIXTURE_CONFIRMATION")
    if d.revalidate(root,output_stage,maps,delta,model,binary,"HOST_QA",token,receipt) is not True:
        raise EvalHeld("HELD_REVALIDATION")
    out=tx.prepare(root,output_stage,receipt.transaction_input,token)
    _,rec,ns,_,_=out
    if rec["old_seals"]!=receipt.old_seals or (rec["managed_old"],rec["managed_new"],rec["preserved_top"])!=(receipt.transaction_input["managed_actual_old"],receipt.transaction_input["managed_new"],receipt.transaction_input["preserved_top"]):
        raise EvalHeld("HELD_DESCRIPTOR_TRANSACTION_MISMATCH")
    return out

def release_new_fixture(root,receipt,token,adapter,old_pid):
    """Native glue interface, not run by default or on an owner phone.
    Requires exact *actual* runsv adapter/identity, never boolean stand-in.
    Current pinned launcher only synthetic managed_action, so canonical
    managed204 actual worker launch is still HELD pending focused integration.
    """
    fixture_guard(root,receipt,token)
    # Existing idle launcher is deliberately a different synthetic fixture;
    # never write intent or release on this canonical map until glue exists.
    if "managed_action.py" not in receipt.transaction_input["managed_new"]:
        raise EvalHeld("HELD_ACTUAL_WORKER_LAUNCHER_MISSING")
    if type(adapter) is not idle.IdleRunitAdapter:raise EvalHeld("HELD_RUNSV_ADAPTER")
    if adapter.config["root"]!=str(Path(root)) or adapter.config["package"]!=receipt.package:
        raise EvalHeld("HELD_RUNSV_CONFIG")
    if not adapter.ready(idle.NAME,old_pid,"new"):raise EvalHeld("HELD_RUNSV_IDLE")
    # Existing exact intent binds current idle PID/start identity while all
    # adaptive locks and journal are still present. No separate release flag.
    intent=adapter.authorize_intent(token)
    def ready(phase):
        if phase!="new" or not adapter.ready(idle.NAME,old_pid,"new"):return False
        now=adapter.observe(idle.NAME)
        record,pin=idle.verified_idle(adapter.config,adapter.config_path,adapter.config_pin,now["pid"])
        return idle.intent_value(adapter.config,adapter.config_pin,record,pin)==intent and idle.validate_intent(adapter.config,adapter.config_path,adapter.config_pin)==intent
    def check_policy(phase,folder,rec,ns):
        return phase=="new" and contract(receipt) and rec["managed_new"]==receipt.transaction_input["managed_new"] and rec["preserved_top"]==receipt.transaction_input["preserved_top"]
    # All actual policy/phase checks repeated inside tx.release. Current
    # synthetic launcher remains HELD for canonical managed204, because
    # its hardcoded managed_action.py is not in this candidate map.
    return tx.release(root,receipt.transaction_input,token,"new",check_policy,ready)

if __name__=="__main__":
    print("HELD_EVAL_ONLY_NO_INSTALLER");raise SystemExit(2)
