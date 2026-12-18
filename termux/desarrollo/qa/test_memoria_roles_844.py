"""QA inerte del validador de historial candidato .44, sin datos reales.
El original es el literal de LOCK_HELPER del commit fe2fbbd2.
No aplicar a producción: comprobar compatibilidad de historiales y suite íntegra.
"""
import ast
import hashlib
import json
import unittest

ORIGINAL = '''def validar_memoria_chat(raw):
    import json
    def pares(items):
        resultado={}
        for clave,valor in items:
            if clave in resultado:raise ValueError("clave duplicada en historial")
            resultado[clave]=valor
        return resultado
    datos=json.loads(raw,object_pairs_hook=pares)
    if not isinstance(datos,dict) or not all(isinstance(v,list) and all(isinstance(m,dict) for m in v) for v in datos.values()):
        raise ValueError("esquema de historial inválido")
    return datos
'''
ANCHOR = '    return datos\n'
CHECK = '''    for mensajes in datos.values():
        for mensaje in mensajes:
            if (mensaje.get("role") not in ("user", "assistant")
                    or not isinstance(mensaje.get("content"), str)):
                raise ValueError("turno de historial inválido")
    return datos
'''

def candidate(source):
    if source.count(ORIGINAL) != 1:
        raise ValueError("base de validador no coincide")
    return source.replace(ORIGINAL, ORIGINAL.replace(ANCHOR, CHECK), 1)

def load(source):
    ns = {}
    exec(compile(ast.parse(source), "<qa-validator>", "exec"), ns)
    return ns["validar_memoria_chat"]

def raw(message):
    return json.dumps({"1": [message]}, ensure_ascii=False).encode()

class QA(unittest.TestCase):
    def setUp(self):
        self.old = load(ORIGINAL)
        self.new = load(candidate(ORIGINAL))

    def test_baseline_accepts_invalid_turn(self):
        for message in ({}, {"role": "system", "content": "sintetico"},
                        {"role": "assistant", "content": ["sintetico"]}):
            self.assertEqual(self.old(raw(message)), {"1": [message]})

    def test_missing_fields(self):
        for message in ({}, {"role": "user"}, {"content": "hola"}):
            with self.assertRaises(ValueError):
                self.new(raw(message))

    def test_roles(self):
        for role in ("system", "tool", "developer", "", None, [], 1):
            with self.assertRaises(ValueError):
                self.new(raw({"role": role, "content": "sintetico"}))

    def test_content_types(self):
        for content in (None, {}, [], 1, True):
            with self.assertRaises(ValueError):
                self.new(raw({"role": "user", "content": content}))

    def test_valid_history_is_unchanged(self):
        for data in ({}, {"1": []}, {"1": [{"role": "user", "content": ""}]},
                     {"1": [{"role": "user", "content": "¿Qué tal?"},
                            {"role": "assistant", "content": "Mirë!"}]}):
            payload = json.dumps(data, ensure_ascii=False).encode()
            self.assertEqual(self.new(payload), self.old(payload))

    def test_duplicate_fields_and_wrong_root_still_rejected(self):
        for payload in (b'[]', b'{"1":42}', b'{"1":[],"1":[]}',
                        b'{"1":[{"role":"user","role":"assistant","content":"x"}]}'):
            with self.assertRaises(ValueError):
                self.new(payload)

    def test_anchor_rejects_mismatch(self):
        for source in ("", ORIGINAL + ORIGINAL):
            with self.assertRaises(ValueError):
                candidate(source)

if __name__ == "__main__":
    print("ORIGINAL_SHA256", hashlib.sha256(ORIGINAL.encode()).hexdigest())
    unittest.main(verbosity=2)
