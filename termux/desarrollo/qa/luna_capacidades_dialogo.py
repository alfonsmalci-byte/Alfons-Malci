"""Small grounded local guide to OCR vs object detection; no tool/model action.
Only explicit explanation/choice or immediate unambiguous follow-up. Neither
tool availability nor any analysis of an image is inferred from this route.
"""
import re,unicodedata

def _key(text):
    if not isinstance(text,str) or not text.strip() or len(text)>260:return ""
    t="".join(c for c in unicodedata.normalize("NFKD",text.casefold()) if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^a-z0-9 ]"," ",t).split())

_IMAGE=re.compile(r"\b(?:foto|fotos|imagen|imagenes)\b")
_OCR=re.compile(r"\bocr\b|\b(?:leer|extraer|transcribir|reconocer)\s+(?:(?:el|la|los|las)\s+)?(?:texto|textos|letras|numeros|hora impresa)\b")
_OBJECT=re.compile(r"\bdetector de objetos\b|\b(?:reconocer|reconocimiento|identificar|detectar)\s+(?:(?:el|la|los|las|un|una|que)\s+)?(?:objeto|objetos|reloj|gato|perro|coche|caja)\b")
_COMPARE=re.compile(r"^(?:(?:me puedes )?(?:explica|explicame|dime)(?:\s|$)|(?:que|cual es la) diferencia\b)")
_PICK=re.compile(r"\b(?:cual|que)\s+(?:(?:herramienta|metodo)\s+)?(?:usarias|utilizarias|elegirias|usar|recomiendas|sirve)\b|\bque (?:herramienta|metodo) (?:usarias|utilizarias|sirve)\b")
_CLOCK=re.compile(r"\breloj\b")
_PRINTED=re.compile(r"\b(?:hora impresa|numeros impresos|texto visible|letras visibles)\b")
_NO_NUM=re.compile(r"\bsin (?:numeros|texto|letras)\b")
_HANDS=re.compile(r"\b(?:agujas|manecillas)\b|\bleer (?:la )?hora\b")
_ACTION=re.compile(r"\b(?:analiza|analizame|escanea|escaneame|ejecuta|descarga|instala|abre|activa|envia|compra|contrata)\b")
_FALLBACK=re.compile(r"^(?:y )?si (?:no (?:esta disponible|funciona|la tienes|lo tienes)|falta (?:esa|la) herramienta) (?:que me dirias|que harias|que hago|como me ayudas|que alternativa (?:hay|tengo))$")
_AMBIGUOUS=re.compile(r"\b(?:o|ambos|ambas)\b")

def _compare(t):
    return bool(_COMPARE.search(t) and ("diferencia" in t or "compar" in t) and _IMAGE.search(t) and _OCR.search(t) and _OBJECT.search(t) and not _ACTION.search(t))

def _choice(t):
    if not t or _ACTION.search(t) or _AMBIGUOUS.search(t):return None
    explicit=bool(_PICK.search(t))
    # A concise "and for reading..." is a continuation, not a command.
    continuation=t.startswith(("y para ","y si "))
    if not explicit and not continuation:return None
    if _CLOCK.search(t) and _HANDS.search(t) and not _PRINTED.search(t):return "analogo"
    text=bool(_OCR.search(t) or (_PRINTED.search(t) and re.search(r"\bleer\b",t)))
    obj=bool(_OBJECT.search(t) or _IMAGE.search(t) and re.search(r"\b(?:reloj|gato|perro|coche|caja)\b",t))
    if _NO_NUM.search(t) and obj and not text:return "objeto"
    if text and not obj:return "texto"
    if obj and not text:return "objeto"
    return None

def intent(text):
    t=_key(text)
    if _compare(t):return "comparacion"
    if _FALLBACK.fullmatch(t):return "alternativa"
    if _choice(t) is not None:return "seleccion"
    return None

def reply(text,previous=None):
    """Previous is only the immediately prior verified direct user text,
    not a quoted model answer or an authorization. None means normal router."""
    t,p=_key(text),_key(previous)
    i=intent(text)
    if i=="comparacion":
        return "OCR extrae el texto visible de una foto. El detector reconoce y etiqueta objetos de las clases que admite, no lee ese texto."
    if i=="seleccion":
        # Explicit vision context or immediately preceding comparison/choice.
        if not (_IMAGE.search(t) or _compare(p) or _choice(p) is not None):
            return None
        kind=_choice(t)
        if kind=="texto":
            return "Usaría OCR para leer el texto o los números impresos si el lector está disponible; el detector de objetos no lee esos números. No he analizado una foto."
        if kind=="objeto":
            if _CLOCK.search(t):
                return "Usaría el detector de objetos si está disponible y admite la clase reloj; no puede interpretar la hora de las agujas. No he analizado una foto."
            return "Usaría el detector de objetos si está disponible y admite esa clase; OCR sólo extrae texto visible. No he analizado una foto."
        if kind=="analogo":
            return "Ninguna de estas dos herramientas verifica con precisión la hora de un reloj de agujas sin texto visible. Puedes decirme dónde apuntan las agujas para ayudarte a interpretarlo."
    if i=="alternativa":
        # The previous prompt must itself select one tool; no stale memory,
        # guesses about the preceding assistant's voice or hidden attachment.
        kind=_choice(p)
        if kind=="texto":
            return "Si te refieres al OCR y no está disponible, no diré que leí los números de una foto. Puedes escribirlos aquí para que te ayude con ellos."
        if kind=="objeto":
            return "Si te refieres al detector y no está disponible, no puedo confirmar qué objeto aparece en la foto. Puedes describirme sus rasgos y te ayudaré a identificarlo, sin afirmar que lo vi."
        if kind=="analogo":
            return "Si no puedes indicar dónde apuntan las agujas, no podré comprobar la hora. Puedes escribir la hora que ves o aportar una lectura independiente."
    return None
