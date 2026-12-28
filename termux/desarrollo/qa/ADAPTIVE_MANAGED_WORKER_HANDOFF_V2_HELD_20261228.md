# Managed worker v2 — narrow snapshot + maintenance-lock capability (HELD)

First candidate host proof documented separately at b41bfb15. Native first-candidate run 52204538724 / job 161433866341: FAIL. Actual SDK35 x86_64 Termux app UID10209 with signed Python 3.14.11 parent passed, exact stage was verified; first actual batch child returned exit 1 / empty stdout. Stderr was intentionally not exposed in prototype. No native route or lock success claimed. Separate bounded native diagnostic e0f788f4476ffcf5cb16083cef0c50d2f9df06b6 uses exact signed runtime only and compares sanitized environment to exact interpreter prefix lib path; no assumptions or arbitrary LD environment.

V2 source 091db3e3251b61f1a18001a5b500ca2b9a3257df SHA256 1b16a241964055affd30e022bbf3cc41afc12450a02adf081e24dd07eccb6e33; focused test ce5a4441ff889ace0b7d7883aed4354cf293cceb SHA256 f82a5a2eec4ec8b300c50032fec409366b22f6452abc233ac0a754ca59ab0394.

Change: trusted helper bytes are reread with no-follow, UID/nlink/mode/size/hash check on every launch and written to a private anonymous temp-file snapshot. Child begins fixed Python -I -B -c bootstrap, checks inherited snapshot size/hash against external expected pin **before compiling any helper bytes**. It then checks configured on-disk helper, policy receipt, exact source, seal and journals. No same-UID attacker sandbox claim. Actual host synthetic positive and 3 changed-helper negatives verified: after construction before spawn, after snapshot before Popen, corrupted inherited snapshot FD before child compile — all denied, sentinel untouched.

Explicit inherited lock capability API: worker.maintenance_handoff(stream) only while exact existing maintenance stream remains alive and owns flock. Parent verifies independently open descriptor must be blocked and supplied old open description must successfully reassert same lock. Parent acquires existing channel lock nonblocking; child receives exact FD list through private pipe and inherits both OFDs while parent retains them during wait. Child rechecks root/UID/PID/identity and both OFD lock ownership before managed imports; never LOCK_UN. A normal worker with no scoped token is HELD under pre-existing maintenance flock. Actual original Curiosidad.ciclo_servicio called with verified parent's policy.open_maintenance and original flock yielded synthetic no sources. Independent probe still found parent maintenance lock held after child return. Scoped unlocked/wrong lock, busy channel and pending journal failed closed. No process group, network or owner data. Host seccomp inherited denies all sockets. Test output:
```
verified snapshot positive
snapshot change negatives 3/3
actual parent under inherited flock Investigación #1: sin_fuentes. Fuentes leídas relevantes: 0; coincidencias literales: 0. No prueba verdad independiente.
actual inherited lock and negatives pass
VERIFIED_SNAPSHOT_AND_FLOCK_HANDOFF_QA_PASS
```
Host first-candidate updated test also observed actual timeout child reaped under reduced QA deadline; normal production timeouts remain unchanged.

Future exact adaptive cycle hook, not yet integrated: inside its existing verified maintenance lock scope and before original call, use with worker.maintenance_handoff(bloqueo): objetivo,investigacion=integracion.ciclo_autorizado(). Keeps objective→curiosity→knowledge order and original persisted cycle status. No broad flock exemption, no stale post-cycle status, no direct claim that current production automejora works. Native v2 and actual main combined lifecycle pending. JS/brain remain HELD, legacy CLI remains HELD, no product changes/release/real traffic/providers/spend.
