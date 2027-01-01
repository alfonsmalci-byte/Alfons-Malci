"""HELD source-only composition: add managed native voice route to exact inline 206.
Never install or run Luna. The launcher still has to authenticate and inject
Authority.synth, and native/Telegram/device gates must pass before distribution.
"""
import hashlib,json,re,stat,sys
from pathlib import Path

MAP_PIN = "43218dc6525d9dcab954c170bb54f19486f8f7335b677c899112171ea5790dc5"
TELEGRAM_PIN = "96a82761008c9eb533b7c642c9e3c0adc3aa38278bf1c6237b69885344bd959f"
TARGET = "telegram_luna.py"
REPLACEMENTS = (
    ("    def __init__(self, telegram: TelegramBot, motor: MotorIA, *, propietario=None, lector_directo=None, lector_pdf=None, runtime_ocr=None, lector_js_inline=None):", "    def __init__(self, telegram: TelegramBot, motor: MotorIA, *, propietario=None, lector_directo=None, lector_pdf=None, runtime_ocr=None, lector_js_inline=None, runtime_voz=None):"),
    ("        self.lector_js_inline = lector_js_inline", "        if runtime_voz is not None and not callable(runtime_voz):\n            raise TypeError(\"motor de voz no invocable\")\n        self.runtime_voz = runtime_voz\n        self.lector_js_inline = lector_js_inline"),
    ("        if comando in {\"/voz\",\"/voz_en\",\"/voz_it\",\"/voz_sq\",\"/voz_ro\"}:\n            from luna_voz_local import sintetizar\n            texto=texto_comando.partition(\" \")[2].strip()\n            idioma={\"/voz\":\"es\",\"/voz_en\":\"en\",\"/voz_it\":\"it\",\"/voz_sq\":\"sq\",\"/voz_ro\":\"ro\"}[comando]\n            try:\n                audio,_=sintetizar(texto,idioma)\n                self.telegram.enviar_voz(chat_id,audio)\n            except (ValueError,OSError,subprocess.SubprocessError,LunaError) as error:\n                self.telegram.enviar(chat_id,\"Voz no completada: \"+(str(error)[:160] if isinstance(error,ValueError) else type(error).__name__))\n            return\n", "        if comando in {\"/voz\",\"/voz_en\",\"/voz_it\",\"/voz_sq\",\"/voz_ro\"}:\n            # Only a managed, explicitly supplied native voice authority.\n            # No ambient eSpeak/ffmpeg, model, provider or hidden fallback.\n            try:\n                if (_derivado or nuevo or getattr(self.propietario,\"chat_id\",None)!=chat_id\n                        or not evidencia_chat.direct_owner_command(original_mensaje,chat_id,texto_comando,comando,proteger_secretos,getattr(self.telegram,\"verified_username\",None))):\n                    self.telegram.enviar(chat_id,\"Voz no completada: necesito una petición directa de tu cuenta.\")\n                    return\n                sintetizar=getattr(self,\"runtime_voz\",None)\n                if not callable(sintetizar):\n                    self.telegram.enviar(chat_id,\"Voz no disponible: falta el motor local autenticado. No usé otra voz.\")\n                    return\n                texto=texto_comando.partition(\" \")[2].strip()\n                idioma={\"/voz\":\"es\",\"/voz_en\":\"en\",\"/voz_it\":\"it\",\"/voz_sq\":\"sq\",\"/voz_ro\":\"ro\"}[comando]\n                audio,_=sintetizar(texto,idioma)\n                self.telegram.enviar_voz(chat_id,audio)\n            except (ValueError,OSError,RuntimeError,TypeError,subprocess.SubprocessError,LunaError):\n                self.telegram.enviar(chat_id,\"Voz no completada por el motor local autenticado o Telegram. No usé otra voz.\")\n            return\n"),
    ("def ejecutar(check_only: bool = False, check_real: bool = False, *, lector_directo=None, lector_pdf=None, runtime_ocr=None, lector_js_inline=None) -> int:", "def ejecutar(check_only: bool = False, check_real: bool = False, *, lector_directo=None, lector_pdf=None, runtime_ocr=None, lector_js_inline=None, runtime_voz=None) -> int:"),
    ("        aplicacion = Aplicacion(telegram, motor, propietario=propietario, lector_directo=lector_directo, lector_pdf=lector_pdf, runtime_ocr=runtime_ocr, lector_js_inline=lector_js_inline)", "        aplicacion = Aplicacion(telegram, motor, propietario=propietario, lector_directo=lector_directo, lector_pdf=lector_pdf, runtime_ocr=runtime_ocr, lector_js_inline=lector_js_inline, runtime_voz=runtime_voz)"),
)

def require(ok, message):
    if not ok:
        raise ValueError(message)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def unique_pairs(items):
    result = dict(items)
    require(len(result) == len(items), "duplicate source map entry")
    return result

def rewrite(source):
    require(sha(source) == TELEGRAM_PIN, "exact inline Telegram source required")
    text = source.decode("utf-8")
    for before, after in REPLACEMENTS:
        require(text.count(before) == 1, "voice composition anchor changed")
        text = text.replace(before, after, 1)
    output = text.encode("utf-8")
    compile(output, TARGET, "exec", dont_inherit=True)
    require(output != source, "empty voice composition")
    return output

def run(stage, map_path, dest):
    require(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode, "isolated composer")
    stage, map_path, dest = map(Path, (stage, map_path, dest))
    require(stage.is_absolute() and stage.resolve(strict=True) == stage and stage.name == "inline-stage", "disposable exact stage only")
    require(map_path.is_absolute() and map_path.resolve(strict=True) == map_path and map_path.name == "source-map.json", "exact map path")
    require(dest.is_absolute() and dest.parent == stage.parent and dest.name == "voice-inline-stage" and not dest.exists() and not dest.is_symlink(), "new sibling stage only")
    raw = map_path.read_bytes()
    require(len(raw) <= 65536 and sha(raw) == MAP_PIN, "exact inline map")
    expected = json.loads(raw, object_pairs_hook=unique_pairs)
    require(type(expected) is dict and len(expected) == 206 and expected.get(TARGET) == TELEGRAM_PIN, "map scope")
    require(all(re.fullmatch(r"[A-Za-z0-9_]+[.]py", n) and type(h) is str and re.fullmatch(r"[0-9a-f]{64}", h) for n,h in expected.items()), "map entries")
    require({p.name for p in stage.iterdir()} == set(expected), "unknown or missing stage entry")
    data = {}
    for n,h in expected.items():
        p = stage / n
        info = p.lstat()
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and 0 < info.st_size <= 2*1024*1024, "stage file scope")
        b = p.read_bytes()
        require(sha(b) == h, "source pin mismatch")
        data[n] = b
    data[TARGET] = rewrite(data[TARGET])
    actual = {n:sha(b) for n,b in data.items()}
    require({n for n in actual if actual[n] != expected[n]} == {TARGET}, "unexpected source change")
    dest.mkdir(mode=0o700)
    for n,b in data.items():
        with (dest/n).open("xb") as f:
            f.write(b)
        (dest/n).chmod(0o600)
    result = json.dumps(actual,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode("ascii")
    with (dest/"source-map.json").open("xb") as f:
        f.write(result)
    (dest/"source-map.json").chmod(0o600)
    require({p.name:sha(p.read_bytes()) for p in dest.glob("*.py")} == actual, "derived map mismatch")
    print("LUNA_VOICE_ROUTE_HELD_SOURCE_ONLY", "files=206", "changed=1", "map_sha256="+sha(result), "telegram_sha256="+actual[TARGET])

if __name__ == "__main__":
    require(len(sys.argv) == 4, "usage: compose_voice_route.py ABS_INLINE_STAGE ABS_SOURCE_MAP ABS_NEW_SIBLING_STAGE")
    run(*sys.argv[1:])
