"""Local deterministic answers before model or web routing."""
import re
import unicodedata
from datetime import datetime
from fractions import Fraction
from operator import add, mul, sub

EXPRESION = re.compile(
    r"\s*[¿?]?\s*(?:cu[aá]nto\s+es|calcula)\s+"
    r"([+-]?[0-9]{1,9})\s*([+\-*×/÷])\s*([+-]?[0-9]{1,9})\s*[?]?\s*",
    re.IGNORECASE,
)
OPERACIONES = {"+": add, "-": sub, "*": mul, "×": mul}


def calcular_local(texto):
    expresion = EXPRESION.fullmatch(texto)
    if expresion is None:
        return None
    izquierda, simbolo, derecha = expresion.groups()
    a, b = int(izquierda), int(derecha)
    if simbolo in OPERACIONES:
        return f"El resultado es {OPERACIONES[simbolo](a, b)}."
    if b == 0:
        return "La división por cero no está definida."
    return f"El resultado exacto es {Fraction(a, b)}."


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
