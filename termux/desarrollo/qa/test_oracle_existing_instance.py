"""Project 1 only: inert candidate for OCI duplicate-instance gate.

Run offline: python -m unittest -v test_oracle_existing_instance.py
To review the candidate against the pinned workflow text, call candidate(source).
This module never calls OCI, writes workflows, or starts resources.
"""
import textwrap
import unittest
from types import SimpleNamespace

OLD = '''              active=[x for x in allrows(compute.list_instances,t) if x.lifecycle_state not in ("TERMINATED","TERMINATING")]
              if active:
                  if len(active)==1 and active[0].display_name==NAME: print("YA EXISTE LUNA",active[0].lifecycle_state);return
                  raise RuntimeError("hay otras instancias: no duplicar")
'''
NEW = '''              active=[x for x in allrows(compute.list_instances,t) if x.lifecycle_state!="TERMINATED"]
              if active:
                  require(len(active)==1 and active[0].display_name==NAME,"hay otras instancias: no duplicar")
                  existing=active[0]
                  require(existing.lifecycle_state=="RUNNING","instancia Luna existente no RUNNING: no duplicar ni reiniciar")
                  cfg=getattr(existing,"shape_config",None)
                  require(getattr(existing,"shape",None)==SHAPE and getattr(cfg,"ocpus",None)==2 and getattr(cfg,"memory_in_gbs",None)==12,"instancia Luna existente con configuracion no verificada")
                  print("YA EXISTE LUNA RUNNING; REQUIERE VERIFICACION INDEPENDIENTE DE CUOTA, DISCO, SSH E INFERENCIA",flush=True)
                  raise SystemExit(5)
'''


def candidate(source):
    """Return text, never write it; reject a changed/ambiguous base."""
    if source.count(OLD) != 1:
        raise ValueError("unexpected workflow base; review before adapting")
    return source.replace(OLD, NEW, 1)


def execute_gate(fragment, instances):
    """Execute only the extracted gate with synthetic instance inventory."""
    def require(cond, msg):
        if not cond:
            raise RuntimeError(msg)
    env = dict(allrows=lambda *_: instances, compute=SimpleNamespace(list_instances=None),
               t=None, NAME="luna-termux-inferencia", SHAPE="VM.Standard.A1.Flex",
               require=require, print=lambda *a, **k: None)
    src = "def gate():\n" + textwrap.indent(textwrap.dedent(fragment), "    ") + "    return 'continue_preflight'\n"
    exec(compile(src, "<isolated-duplicate-gate>", "exec"), env)
    return env["gate"]()


def instance(state="RUNNING", name="luna-termux-inferencia", shape="VM.Standard.A1.Flex", cpus=2, ram=12):
    return SimpleNamespace(lifecycle_state=state, display_name=name, shape=shape,
                           shape_config=SimpleNamespace(ocpus=cpus, memory_in_gbs=ram))


class ExistingInstanceGateTests(unittest.TestCase):
    def test_old_defects_reproduced(self):
        self.assertIsNone(execute_gate(OLD, [instance("STOPPED")]))
        self.assertEqual(execute_gate(OLD, [instance("TERMINATING")]), "continue_preflight")
        self.assertIsNone(execute_gate(OLD, [instance(shape="VM.Standard.E2.1.Micro")]))

    def test_empty_or_terminated_can_continue_preflight(self):
        for rows in ([], [instance("TERMINATED")]):
            with self.subTest(rows=rows):
                self.assertEqual(execute_gate(NEW, rows), "continue_preflight")

    def test_pending_existing_never_reports_provision_success(self):
        with self.assertRaises(SystemExit) as exc:
            execute_gate(NEW, [instance()])
        self.assertEqual(exc.exception.code, 5)

    def test_nonrunning_and_terminating_fail_closed(self):
        for state in ("STOPPED", "STARTING", "PROVISIONING", "TERMINATING", None):
            with self.subTest(state=state), self.assertRaises(RuntimeError):
                execute_gate(NEW, [instance(state)])

    def test_wrong_shape_or_resources_fail_closed(self):
        rows = [instance(shape="VM.Standard.E2.1.Micro"), instance(cpus=4), instance(ram=24), instance(ram=6)]
        missing = instance(); missing.shape_config = None; rows.append(missing)
        for row in rows:
            with self.subTest(row=row), self.assertRaises(RuntimeError):
                execute_gate(NEW, [row])

    def test_other_or_multiple_instances_block(self):
        for rows in ([instance(name="other")], [instance(), instance("TERMINATING")], [instance(), instance()]):
            with self.subTest(rows=rows), self.assertRaises(RuntimeError):
                execute_gate(NEW, rows)

    def test_candidate_exact_anchor_and_no_ambiguous_patch(self):
        self.assertEqual(candidate("prefix\n" + OLD + "suffix\n"), "prefix\n" + NEW + "suffix\n")
        for src in ("missing", OLD + OLD, NEW):
            with self.subTest(src=src), self.assertRaises(ValueError):
                candidate(src)


if __name__ == "__main__":
    unittest.main()
