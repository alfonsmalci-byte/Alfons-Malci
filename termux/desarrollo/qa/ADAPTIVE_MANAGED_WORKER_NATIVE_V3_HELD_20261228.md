# Managed worker v3 — actual native SDK35 gate PASS, release HELD

Previous exact v1 run 52204538724/job 161433866341 failed actual first batch child exit1. Parent signed runtime started but its sanitized child did not. Separate loader-only native run 52205071827/job 161435565613 (commit e0f788f4476ffcf5cb16083cef0c50d2f9df06b6) established the actual cause on official signed Termux Python3.14.11 app UID10209:
```
SANITIZED_ORIGINAL exit 1 category LINKER_LIBRARY_NOT_FOUND stdout_ok False
EXACT_PREFIX_LIB exit 0 category NO_STDERR stdout_ok True
NATIVE_LOADER_DIAGNOSTIC BASELINE_BLOCKED PREFIX_LIB_OK LINKER_LIBRARY_NOT_FOUND NO_STDERR
```

V3 source commit 30edbc50d721704d4bbac41704b9432a1c2439df SHA256 c4907d9117e0f4864ffa31d816adbbcbde8415964c38a4473fec817dc41fe3cc, focused test commit 73471474d816eb5a23ab533e1c3bdc32df80790c SHA256 9be69ecf6bb122d9d48f34fb7dcc246b26dfb8fd1122d108398918305575db0e. Workflow 363f6d910b95ffb07e4a40f4dfc3ce85c6b2c92a. Target exact 204-file map 1e7b0fbfda2469012fa51a4fc5e865c47b754e6bf9d82d67bbe0608265f54e06, 11 preserved extras including a side-effect sentinel, previous synthetic exact 196-file seal.

Actual native result: [run 52205537198](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/52205537198), job 161437057709 successful. Fresh Android15 SDK35 x86_64 emulator, real official signed Termux app UID10209, exact signed Python3.14.11 closure, host loopback-only netns with no IPv4/IPv6 route, guest airplane/wifi/data off. Only isolated loopback fixture delivery. No provider, real owner data, actual external network, expenditure, product mutation or release. No broad host test sweep repeated: exact previous public source transformations and targeted tests only.
```
TERMUX_LAB_SIGNED_PAYLOAD_PYTHON_PASS
LUNA_MANAGED_WORKERS_NATIVE_UID=10209 ANDROID=35 ABI=x86_64
TERMUX_NATIVE_MANAGED_WORKERS_TEST_EXIT=0
verified snapshot positive
actual direct research {"error": "Usa /navegar URL HTTPS | tema."}
runtime lib identity mismatch held
snapshot change negatives 3/3
actual timeout child reaped
actual parent batch {'http://127.0.0.1/': {'error': 'Dirección privada, local o reservada; lectura bloqueada.'}}
actual parent research Investigación no completada: Usa /navegar URL HTTPS | tema.
actual parent under inherited flock Investigación #1: sin_fuentes. Fuentes leídas relevantes: 0; coincidencias literales: 0. No prueba verdad independiente.
actual inherited lock and negatives pass
VERIFIED_SNAPSHOT_AND_FLOCK_HANDOFF_QA_PASS
NATIVE_MANAGED_WORKER_HANDOFF_V3_PASS_QA_ONLY_NO_RELEASE
```

Runtime lib path: optional cfg.runtime_lib exact {path,dev,ino,uid,mode}, canonical python.parent.parent/lib only on Android app UID, directory ownership and safe mode, no managed-root overlap. Parent must independently verify runtime provenance; directory identity is not library attestation. Validate at launch and child config. Set only exact selected path, never inherit arbitrary LD_LIBRARY_PATH. Preserve original narrower per-route environment allowlists. Host test uses inherited seccomp socket denial; native test uses actual isolated emulator, not claimed native seccomp.

V3 fixed loader -I -B -c validates inherited anonymous helper snapshot size+SHA before compile, rechecks on-disk helper and external policy/config, no root sys.path. Parent lock proof: actual original maintenance stream from policy.open_maintenance then real flock, explicit scoped maintenance_handoff, actual original curiosity parent call, child receives both authenticated OFDs while parent retains them, verifies independent probe cannot acquire, same OFD reasserts lock, never unlocks parent. Concurrent channel busy, pending journal, unlocked/wrong lock held. Parent independent check after child returned proved maintenance lock still held. Snapshot modified after Worker construction, after parent snapshot before spawn, corrupted snapshot FD before compile all denied, sentinel untouched; preserved extras and synthetic private bytes unchanged. Actual timeout reaped child under reduced test deadline; original 25/50/60 s route limits retained.

Integration contract: keep worker and peer helpers exact in one external trusted base; use worker.policy instance under one verified_imports() context; install worker adapter before service imports, then direct route/audit adapters. Existing Worker config external pinned root,policy,pin,package,base,helper,python,parent,uid, optional independently verified runtime_lib. At exact original adaptive cycle call while current verified maintenance flock stream bloqueo lives, `with worker.maintenance_handoff(bloqueo): objetivo,investigacion=integracion.ciclo_autorizado()`. Keeps original order and persisted result. This anchor is not yet a full combined automatic original-cycle integration test; no physical Redmi/ARM proof. JavaScript and protected local brain process boundaries HELD pending separate qualification. Legacy CLI, updater and shell workers remain HELD. No claim Luna on phone has been updated.
