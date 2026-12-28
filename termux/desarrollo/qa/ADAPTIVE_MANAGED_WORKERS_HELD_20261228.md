# Managed worker boundaries — HELD QA, 2026-12-28

Target: exact adaptive 204-file managed source, map 1e7b0fbfda2469012fa51a4fc5e865c47b754e6bf9d82d67bbe0608265f54e06; descriptor 14edcb0dd18232a1bc26893b6cbf694f883b9553 (local SHA 91507f1ab8d1587dfc2501e08149778a5be99be857f41c4c23730acf773b19e0). Fixture comprises exact 204 target files + 11 preserved extras (including a side-effect sentinel), previous synthetic 196-file seal and active 204-file seal. No owner data.

Three direct Python-worker sites:
* luna_web_real.py:51, lectura_acotada, two URLs, 500-character theme, timeout 25 s.
* luna_web_avanzada.py:258, InvestigacionWeb.ejecutar, exact navegar/contrastar, timeout 50 s.
* luna_curiosidad.py:201, Curiosidad.ciclo_servicio, fixed root, timeout 60 s.

The QA helper rewrites only the exact function AST source segment at the subprocess call, preserving original route/guards; no change to product files. Parent requires installed verified finder and exact source pin; child invocation uses -I -B and fixed helper script, inherited FIFO containing config only, external expected helper and policy pins, exact root and parent PID/UID, bounded input and file output, narrowed env, independent nonblocking channel/maintenance locks, exact policy/seal/journal check, verified managed finder, direct exact function. The subprocess.run deadline and kill semantics are preserved; an actual timeout kill was not separately measured. Parent and child data contract is local; no credentials or private histories passed. This is not a security boundary against a hostile process running as the same UID and forging configuration; production integration must provide independently pinned trusted parent configuration and launcher before accepting any worker. No live root or descendant on sys.path.

Host synthetic test: inherited Linux seccomp deny socket/connect/sendto/sendmsg/sendmmsg throughout child exec.
Actual direct workers:
```
batch 0 {"http://127.0.0.1/":{"error":"Dirección privada, local o reservada; lectura bloqueada."}}
research 0 {"error":"Usa /navegar URL HTTPS | tema."}
curiosity 0 Investigación #1: sin_fuentes. Fuentes leídas relevantes: 0; coincidencias literales: 0. No prueba verdad independiente.
locked 72
parent batch same private URL refusal
parent research same original diagnostic
parent curiosity Investigación #1: sin_fuentes.
PASS
```
Original curiosity parent really dispatches; synthetic DB only, no evidence fabricated. Negative cases: four malformed/unknown inputs; changed bytes for all three worker files; foreign executable; package-shadow marker; separately direct child pending journal and changed target hash; direct child without inherited FIFO; lock busy; brain protected and JS preflight/render unavailable. Existing 11 extras unchanged by byte/mode, private synthetic files unchanged, previous seal unchanged, preserved side-effect sentinel not executed. No owner/user data, provider generation, external traffic, spend, production mutation or release.

Remaining HELD: curiosity from original automejora while maintenance lock already held cannot independently acquire it; return truthful held status, no deadlock and no bypass. Integrate post-unlock dispatch with revalidation, or an explicitly verified inherited lock capability. Brain luna_cerebro_local.responder_protegido line 258 and JS luna_navigator_js._preflight/renderizar_documento lines 81/105 explicitly held inside this adapter before subprocess or download. No production capability claim. Periodic audit and Telegram direct maintenance are handled by peer adapter. Legacy luna_control discovery, luna_actualizador_motor Python -c, luna_reparador_integral Python -c, shell master launch and update/delivery routes remain held pending independent proof; do not activate legacy CLI, do not claim all shell routes isolated. Native local audio/vision/OCR have their separate gates. Nothing here proves Android ARM64, physical Redmi, real internet, provider usability, or released .44.

Source SHA256 5359e93e4d7a5eaae4be3bfa7a489a8debaf44edd63ce04cca7197a56be5c55f; test SHA256 a467b200b5da8204111bdabf9c07b4bc750d504c31f520c49abca139d45373f6. Peer fixture test SHA256 6e605ed4e85f1c0d68ed8b3dccdc63d3303c741c0e3f654b485811e6d2bbe529; lifecycle helper 70c5ad9d14419017ecc1984ba0a396414ec070772565db26cf074dcd70b90eb2; policy helper d6709c49aff1420fb0b53ea5b9b5c0cef5f0a1e16634d2a83a47a7e43f95c129. Run test_workers.py with exact stage/old/descriptor/fixture test in the same private trusted helper directory. Linux host libseccomp must be available; no installs performed. Source and test read back byte-for-byte from GitHub commit b13ddf599d1e78382113954839dd218ab9984b01.
