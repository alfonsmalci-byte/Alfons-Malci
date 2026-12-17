import os, subprocess, tempfile, pathlib, unittest

# Candidate replacement only, not run on OCI. The same shell control flow
# as current bootstrap, with a failing inference returning nonzero.
READINESS = r'''set -euo pipefail
for i in $(seq 1 36); do
  if curl -fsS --max-time 5 http://127.0.0.1:8089/health >/dev/null; then
    if curl -fsS --max-time 180 http://127.0.0.1:8089/v1/chat/completions -H 'Content-Type: application/json' -d '{"model":"luna-oracle","messages":[{"role":"user","content":"Responde únicamente con el número 7."}],"max_tokens":12,"temperature":0}' | python3 -c 'import json,sys; v=json.load(sys.stdin)["choices"][0]["message"]["content"].strip(); sys.exit(0 if v in ("7","7.") else 1)'; then
      echo LUNA_INFERENCIA_PRUEBA_REAL_OK
      exit 0
    else
      echo LUNA_INFERENCIA_PRUEBA_NO_CONFIRMADA
      exit 1
    fi
  fi
  sleep 5
done
echo LUNA_INFERENCIA_SALUD_NO_CONFIRMADA
exit 1
'''

# Stub commands exercise Bash control flow; no real HTTP, VM or inference.
CURL = '''#!/bin/sh
case "$*" in
  */health*)
    echo health >> "$CALLS"
    test "$MODE" != unavailable ;;
  */v1/chat/completions*)
    echo inference >> "$CALLS"
    case "$MODE" in
      good) printf '%s' '{"choices":[{"message":{"content":"7"}}]}' ;;
      wrong) printf '%s' '{"choices":[{"message":{"content":"8"}}]}' ;;
      invalid) printf '%s' 'broken' ;;
      transport) exit 22 ;;
    esac ;;
  *) exit 99 ;;
esac
'''

class BootstrapTests(unittest.TestCase):
    def run_case(self, mode, candidate=True):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)
            for name, body in [('curl', CURL),('sleep','#!/bin/sh\nexit 0\n')]:
                f=p/name; f.write_text(body); f.chmod(0o700)
            env=dict(os.environ,PATH=d+':'+os.environ['PATH'],MODE=mode,CALLS=str(p/'calls'))
            script=READINESS if candidate else READINESS.replace('      exit 1\n    fi','    fi\n    exit 0')
            out=subprocess.run(['bash','-c',script],env=env,capture_output=True,text=True,timeout=10)
            return out,(p/'calls').read_text().splitlines()
    def test_baseline_false_success(self):
        out,calls=self.run_case('wrong',False)
        self.assertEqual(out.returncode,0)
        self.assertIn('PRUEBA_NO_CONFIRMADA',out.stdout)
    def test_good(self):
        out,calls=self.run_case('good')
        self.assertEqual(out.returncode,0); self.assertEqual(calls,['health','inference'])
        self.assertIn('PRUEBA_REAL_OK',out.stdout)
    def test_bad_inference(self):
        for mode in ('wrong','invalid','transport'):
            with self.subTest(mode=mode):
                out,calls=self.run_case(mode)
                self.assertNotEqual(out.returncode,0); self.assertEqual(calls,['health','inference'])
                self.assertIn('PRUEBA_NO_CONFIRMADA',out.stdout); self.assertNotIn('PRUEBA_REAL_OK',out.stdout)
    def test_health_bound(self):
        out,calls=self.run_case('unavailable')
        self.assertNotEqual(out.returncode,0); self.assertEqual(calls,['health']*36)
        self.assertIn('SALUD_NO_CONFIRMADA',out.stdout)

if __name__=='__main__': unittest.main(verbosity=2)
