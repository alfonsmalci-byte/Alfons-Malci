"""QA-only wiring of the verified read-only gate and original lifecycle.
No executable main, no automatic channel, optional vision only by explicit
verified selection plus original interactive confirmation. No provider or phone action.
"""
from pathlib import Path
import os
from manual_entry_preflight_qa import (
    existing_lock, inspect_locked, maps_from_bytes, verified_module,
    adapter_for, MOTOR_SHA, RESOURCE_SHA, termux_layout,
)
from manual_integrated_941_qa import integrated

def run_checked(l,package,map_bytes,boot_original,*,ask=input,screen=None,
                adapter_factory=adapter_for,resources_factory=None,vision_selected=False,worker=None,fetch=None):
    if type(vision_selected) is not bool:raise RuntimeError("selección de visión no comprobable")
    if vision_selected:
        import hashlib
        from provision_parent_guard_qa import WORKER
        if type(worker) is not bytes or len(worker)!=WORKER.size or hashlib.sha256(worker).hexdigest()!=WORKER.sha or not callable(fetch):
            raise RuntimeError("activos de visión no comprobables")
    elif worker is not None or fetch is not None:
        raise RuntimeError("activos no solicitados")
    if Path.home().resolve(strict=True)!=l.home or Path(os.environ["PREFIX"]).resolve(strict=True)!=l.prefix:
        raise RuntimeError("entorno actual no coincide con rutas verificadas")
    maps=maps_from_bytes(map_bytes)
    supervisor=adapter_factory(l)
    def guard(stage):
        result=inspect_locked(l,package,maps,boot_original,
                              adapter_factory=lambda _:supervisor,
                              resources_factory=resources_factory)
        if stage=="install" and result!="BASE_43_COMPROBADA":
            raise RuntimeError("base no comprobada")
        if stage=="recover" and result!="RECUPERACION_COMPROBABLE":
            raise RuntimeError("recuperación no comprobada")
        return result
    # Fail before any UI log/lock creation if existing installation unknown.
    with existing_lock(l.root):
        guard("entry")
    # Repeat under the actual channel lock, before any mutation. The old
    # pinned motor is loaded directly from verified bytes, not root imports.
    motor=verified_module(l.root,"luna_actualizador_motor",MOTOR_SHA)
    resources=(verified_module(l.root,"luna_recursos",RESOURCE_SHA)
               if resources_factory is None else resources_factory())
    return integrated(l.root,l.home,motor,resources,package,maps["old"],maps["new"],
                      supervisor,boot_original=boot_original,vision_selected=vision_selected,
                      worker=worker,fetch=fetch,ask=ask,screen=screen,entry_guard=guard)
