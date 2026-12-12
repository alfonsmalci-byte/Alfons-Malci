"""Local deterministic answers before model or web routing."""
import re
import unicodedata
from datetime import datetime
from fractions import Fraction
from operator import add, mul, sub

NUMERO = r"[+-]?[0-9]{1,9}(?:[.,][0-9]{1,6})?"
EXPRESION = re.compile(
    r"\s*[¿?]?\s*(?:cu[aá]nto\s+es|calcula)\s+"
    rf"({NUMERO})\s*([+\-*×/÷]|%\s+de\s+)\s*({NUMERO})\s*[?]?\s*",
    re.IGNORECASE,
)
SEGUIMIENTO = re.compile(
    rf"\s*[¿?]?\s*al\s+resultado\s+(s[uú]male|r[eé]stale)\s+({NUMERO})\s*[?.]?\s*",
    re.IGNORECASE,
)
OPERACIONES = {"+": add, "-": sub, "*": mul, "×": mul}


def _numero_exacto(texto):
    normalizado = texto.replace(",", ".")
    return Fraction(normalizado) if "." in normalizado else int(normalizado)


def _resultado(expresion):
    izquierda, simbolo, derecha = expresion.groups()
    a, b = _numero_exacto(izquierda), _numero_exacto(derecha)
    if simbolo.startswith("%"):
        return Fraction(a * b, 100)
    if simbolo in OPERACIONES:
        return OPERACIONES[simbolo](a, b)
    return Fraction(a, b) if b else None


def calcular_local(texto):
    expresion = EXPRESION.fullmatch(texto)
    if expresion is None:
        return None
    resultado = _resultado(expresion)
    if resultado is None:
        return "La división por cero no está definida."
    if isinstance(resultado, Fraction):
        return f"El resultado exacto es {resultado}."
    return f"El resultado es {resultado}."


def calcular_seguimiento(texto, obtener_historial):
    seguimiento = SEGUIMIENTO.fullmatch(texto)
    if seguimiento is None:
        return None
    historial = obtener_historial()
    if len(historial) >= 2:
        usuario, asistente = historial[-2:]
        if usuario["role"] == "user" and asistente["role"] == "assistant":
            pregunta = usuario["content"]
            expresion = EXPRESION.fullmatch(pregunta)
            if expresion is not None and calcular_local(pregunta) == asistente["content"]:
                anterior = _resultado(expresion)
                if anterior is not None:
                    verbo, numero = seguimiento.groups()
                    operacion = add if verbo.lower().startswith("s") else sub
                    return f"El resultado exacto es {operacion(anterior, _numero_exacto(numero))}."
    return "Indícame el cálculo original. No encuentro un resultado local inmediatamente anterior."


def normalizar(texto):
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", "".join(c for c in unicodedata.normalize("NFD", texto.lower()) if not unicodedata.combining(c))).split())

def responder_local(texto, ahora=None):
    calculo = calcular_local(texto)
    if calculo is not None:
        return calculo
    t=normalizar(texto)
    t=re.sub(r"^(hola |por favor |me puedes decir |puedes decirme |dime |me dices )+", "", t)
    t=re.sub(r" por favor$", "", t)
    fecha={"que dia es hoy","que fecha es hoy","cual es la fecha de hoy","que dia estamos","fecha de hoy","que dia es","a que dia estamos"}
    hora={"que hora es","que hora es ahora","hora actual","que hora tenemos"}
    if t not in fecha|hora:
        return None
    ahora=ahora if ahora is not None else datetime.now().astimezone()
    if t in hora:
        return f"Son las {ahora:%H:%M} (hora local del dispositivo)."
    dias=("lunes","martes","miércoles","jueves","viernes","sábado","domingo")
    meses=("enero","febrero","marzo","abril","mayo","junio","julio","agosto","septiembre","octubre","noviembre","diciembre")
    return f"Hoy es {dias[ahora.weekday()]} {ahora.day} de {meses[ahora.month-1]} de {ahora.year}."
