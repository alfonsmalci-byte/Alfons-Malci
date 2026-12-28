"""HELD QA only: inject explicit current-flock scope into exact derived cycle."""
import ast, textwrap, contextlib, sys, importlib
from pathlib import Path
MAINTENANCE_SHA="d6709c49aff1420fb0b53ea5b9b5c0cef5f0a1e16634d2a83a47a7e43f95c129"
WORKER_SHA="435c8a650072c93cec25ee21897ba31f92d452b735ec5e639f97d1b3261b34e7"
INTEGRATION_SHA="1d87113f3eb59edf40928262f116b9c1dede9926250553493f2a60c9a5245ab5"
def compose(worker,auto,worker_module):
    # Caller already verified external helpers/config, and installed worker
    # adapters in one exact managed finder. No arbitrary live source path.
    g,p,policy=worker.g,worker.p,worker.policy
    if not any(isinstance(x,p.VerifiedFinder) and x.policy is policy for x in sys.meta_path):raise g.Held("verified managed finder required")
    base=Path(worker.cfg["base"])
    worker_module.read_pinned(base/"adaptive_managed_workers_no_site_qa.py",WORKER_SHA)
    raw=worker_module.read_pinned(base/"adaptive_managed_maintenance_qa.py",MAINTENANCE_SHA)
    if worker.cfg["helper"]!=WORKER_SHA or Path(p.__file__)!=base/"adaptive_managed_maintenance_qa.py":raise g.Held("exact helper pin")
    integration=importlib.import_module("luna_integracion")
    iraw,_=policy.read_managed(policy.root,"luna_integracion.py")
    if g.sha(iraw)!=INTEGRATION_SHA or integration.__file__!=str(policy.root/"luna_integracion.py"):raise g.Held("exact integration source")
    tree=ast.parse(raw)
    node=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=="adapted_system")
    source=textwrap.dedent("".join(raw.decode().splitlines(keepends=True)[node.lineno-1:node.end_lineno]))
    # Only alter exact-derived replacement target (not original anchor).
    old=r"""política cambió antes de acción local"}\n        if verificado:\n            objetivo,investigacion=integracion.ciclo_autorizado()"""
    new=r"""política cambió antes de acción local"}\n        if verificado:\n            with self._verified_worker_scope(bloqueo):\n                objetivo,investigacion=integracion.ciclo_autorizado()"""
    if source.count(old)!=1:raise g.Held("exact derived cycle handoff anchor")
    changed=source.replace(old,new)
    namespace=dict(p.__dict__)
    exec(compile(changed,"<exact-derived-cycle-handoff-QA>","exec"),namespace)
    Base=namespace["adapted_system"](auto,policy)
    class Combined(Base):
        @contextlib.contextmanager
        def _verified_worker_scope(self,stream):
            # Original lock remains owned by current parent through child
            # completion. Pending or wrong scope fails before authorized trio.
            if self.root!=policy.root:raise g.Held("cycle root")
            policy.ready()
            with worker.maintenance_handoff(stream):
                yield
    return Combined
