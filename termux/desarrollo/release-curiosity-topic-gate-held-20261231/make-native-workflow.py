from pathlib import Path
import hashlib
here=Path(__file__).parent
p=here.parent/'p1-old-full-cycle-held/workflow.yml';raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()=='cf361c447da69cd4b5f0f51a8b6822b6308deffcf9698c0cd83d3d52280e17d2'
s=raw.decode()
def change(a,b):
 global s
 assert s.count(a)==1,(a[:120],s.count(a));s=s.replace(a,b)
change('name: Luna Termux native exact rollback old maintenance HELD QA','name: Luna Termux native active curiosity topic gate HELD QA')
a='          (cd "$lab" && { find runtime qa-src exact43 composed web-qa pdf-parser pdf-qa ocr-qa ocr-models ocr-fixtures p1-voice-composition-held normal-composed identity-qa -type f -print0 | sort -z | xargs -0 sha256sum; sha256sum old42.tgz source-map.json; } > native-map.sha256)'
block='''          # Only the new topic delta and exact pin-only closure. Keep prior maps and historical descriptor intact.
          cur="$lab/p1-curiosity-private-gate-held"
          mkdir -m 700 "$cur" "$lab/p1-normal-topology-held" "$lab/p1-old-full-cycle-held"
          cp -a "$voice/stage" "$cur/fixture-stage"
          cp -a "$normal" "$lab/p1-normal-topology-held/verify"
          for name in old_normal_cycle_qa.py normal_old_maintenance_entry_qa.py normal_old_maintenance_worker_qa.py normal_old_maintenance_supervisor_qa.py recovery_scope_qa.py; do
            mv "$lab/p1-normal-topology-held/verify/$name" "$lab/p1-old-full-cycle-held/$name"
          done
          cr=termux/desarrollo/release-curiosity-topic-gate-held-20261231
          cc=397b8e8c0ddcf5f8df4d893eaa1a0f1fd1c065a7
          fetch_pinned "$cc" "$cr/curiosity-public-topic.patch" "$cur/curiosity-public-topic.patch" 512cdd23482abac0deefc094d3984a676818eee146ea3fc6ddda825e84993925
          fetch_pinned "$cc" "$cr/compose_topics.py" "$cur/compose_topics.py" 3bbd246f301f78158f174261bf398f5f5da0aae46b3cd41d914fa1a69f330fb3
          fetch_pinned "$cc" "$cr/composition-receipt.json" "$cur/expected-composition.json" 61a9ea1b17188e1d60431e38248a7951ab27cac73182911b46980ee4fa25716c
          fetch_pinned "$cc" "$cr/retarget_closure.py" "$cur/retarget_closure.py" 7e7a59356857c119b4e1112f41a8bdbdede202a1614d65e9e05e894962eb87bc
          fetch_pinned "$cc" "$cr/retarget-receipt.json" "$cur/expected-retarget.json" a90d1315edc3fac69c62616c2b6e7deef1adb0a93bf404f95e5e66de2a533c70
          printf '%s  %s\\n' 16e5f2e8d48a12bd76448be577386ddb0ce3ba0301e569c542356532e3348fc5 "$cr/worker-topic-native-check.py" | sha256sum --strict -c -
          cp "$cr/worker-topic-native-check.py" "$cur/worker-topic-native-check.py"
          patch --batch --fuzz=0 --no-backup-if-mismatch -p1 -d "$cur/fixture-stage" < "$cur/curiosity-public-topic.patch"
          cp "$cur/fixture-stage/luna_curiosidad.py" "$cur/candidate.py"
          sudo unshare --net -- /bin/bash -c '
            set -eu
            test "$(ip -o link show | wc -l)" -eq 1
            if ip route get 192.0.2.1; then exit 1; fi
            /usr/sbin/runuser -u "$1" -- /usr/bin/env -i HOME="$2" TMPDIR="$2" PATH=/usr/bin:/bin LANG=C.UTF-8 /usr/bin/python3 -I -S -B "$2/compose_topics.py"
            /usr/sbin/runuser -u "$1" -- /usr/bin/env -i HOME="$2" TMPDIR="$2" PATH=/usr/bin:/bin LANG=C.UTF-8 /usr/bin/python3 -I -S -B "$2/retarget_closure.py"
          ' _ "$(id -un)" "$cur"
          cmp "$cur/expected-composition.json" "$cur/composition-receipt.json"
          cmp "$cur/expected-retarget.json" "$cur/retarget-receipt.json"
          echo NATIVE_CURIOSITY_TOPIC_AND_15_PIN_RETARGET_STAGE_READY
'''
change(a,block+a.replace('normal-composed identity-qa','normal-composed identity-qa p1-curiosity-private-gate-held'))
change('tar -czf "$lab/serve/luna-qa.tar.gz" -C "$lab" runtime qa-src exact43 composed web-qa pdf-parser pdf-qa ocr-qa ocr-models ocr-fixtures p1-voice-composition-held normal-composed identity-qa native-map.sha256','tar -czf "$lab/serve/luna-qa.tar.gz" -C "$lab" runtime qa-src exact43 composed web-qa pdf-parser pdf-qa ocr-qa ocr-models ocr-fixtures p1-voice-composition-held normal-composed identity-qa p1-curiosity-private-gate-held native-map.sha256')
change('          # Exact rollback recovery, old normal Telegram/keys and curated old maintenance only; no commit rerun.\n          "$PREFIX/bin/python" -I -S -B "$PWD/normal-composed/recovery_scope_qa.py" "$PWD/exact43" "$PWD/p1-voice-composition-held/stage" "$PWD/old42.tgz" > joint.log 2>&1 || rc=$?', '''          # Directed active curiosity only; no previous normal/rollback suite rerun.
          mkdir -m 700 "$PWD/topic-probe-tmp"
          env -i HOME="$PWD/topic-probe-tmp" TMPDIR="$PWD/topic-probe-tmp" PATH="$PATH" LANG=C.UTF-8 "$PREFIX/bin/python" -I -S -B "$PWD/p1-curiosity-private-gate-held/worker-topic-native-check.py" > joint.log 2>&1 || rc=$?''')
s=s.replace('TERMUX_ROLLBACK_OLD_MAINTENANCE_NATIVE','TERMUX_ACTIVE_CURIOSITY_NATIVE')
a=s.index('              grep -Fq \'ACTUAL_ADAPTED_CONTROLLER_SIGKILL_REAP rollback\'');b=s.index('              sudo iptables -nvx -L LUNA_WEB_OUT',a);s=s[:a]+'''              grep -Eq 'NATIVE_TOPIC_EXACT_206_REAL_UID [1-9][0-9]{4,}' <<<"$log"
              grep -Fq FULL_ELEVEN_HELPER_REGISTRY_REBOUND_EXACT <<<"$log"
              grep -Fq ACTUAL_ACTIVE_CURIO_FULL_REGISTRY_TWO_CHILDREN_HISTORIC_RETAINED_PUBLIC_NO_SOURCE_DAILY_LIMIT_LOCK_REAP_MAP_PASS <<<"$log"
'''+s[b:];change('TERMUX_HOST_ROLLBACK_OLD_MAINTENANCE_NATIVE_PASS','TERMUX_HOST_ACTIVE_CURIOSITY_NATIVE_PASS')
(here/'workflow.yml').write_text(s);print(hashlib.sha256(s.encode()).hexdigest(),len(s))
