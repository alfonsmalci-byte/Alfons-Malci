"""Cotizaciones de referencia públicas, sin clave ni modelo generativo."""
import json
import re
import time
import threading
import urllib.error
import unicodedata
import urllib.request
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

URL = "https://open.er-api.com/v6/latest/EUR"
ALIAS = {"ALL": r"lek(?:e|es|s)?|all", "EUR": r"euros?|eur|€",
         "USD": r"dolares?|dolar|usd", "GBP": r"libras? esterlinas?|gbp",
         "CHF": r"francos? suizos?|chf"}
MONEDA = re.compile(r"(?<!\w)(?:" + "|".join(f"(?P<{k}>{v})" for k,v in ALIAS.items()) + r")(?!\w)")
INTENCION = re.compile(r"\b(?:cambio|cambiar|conversion|convertir|convierte|cotizacion|equivale[n]?|cuantos?|cuanto|valuta|divisa[s]?)\b")
_CACHE = None
_PROXIMO_INTENTO = None
_CANDADO = threading.Lock()
_INTERVALO = 3600  # El servicio gratuito actualiza una vez al día; máximo un intento por hora.

def interpretar(texto):
    t = "".join(c for c in unicodedata.normalize("NFKD", texto.casefold()) if not unicodedata.combining(c))
    if re.search(r"\b(?:cu[aá]nto cuesta|precio de|presupuesto)\b",t) and not re.search(r"\b(?:cambio|conversion|convertir|equivale)\b",t):
        return None
    monedas = list(MONEDA.finditer(t))
    if len({m.lastgroup for m in monedas}) < 2:
        return None
    # Explicit colloquial denominations are not official current ALL.
    # Handle only a conversion intent or the exact Albanian "sa euro/lek" shape.
    all_alias = r"(?:lek(?:e|es|s)?|all)"
    qualifier = r"(?:viej[oa]s?|nuev[oa]s?|antigu[oa]s?|te\s+(?:vjetr[ae]|vjeter|rinj|reja|re))"
    lek_ambiguo = any(m.lastgroup=="ALL" for m in monedas) and re.search(
        r"(?<!\w)(?:"+all_alias+r"\s+"+qualifier+r"|"+qualifier+r"\s+"+all_alias+r")(?!\w)", t)
    if not INTENCION.search(t) and not (lek_ambiguo and re.search(r"\bsa\s+(?:euro|leke?)\b",t)):
        return None
    if lek_ambiguo:
        return ("denominacion_lek",)
    if re.search(r"\b(?:histori[ac]\w*|ayer|manana|pronostico|prediccion|202[0-9]|201[0-9])\b", t):
        return ("historica",)
    origen = monedas[0].lastgroup
    destino = next(m.lastgroup for m in monedas if m.lastgroup != origen)
    if len({m.lastgroup for m in monedas}) != 2:
        return ("ambigua",)
    # "cuántos euros son 1000 lek" invierte el orden textual.
    cantidades = list(re.finditer(r"(?<![\w.,-])(\d{1,12}(?:[.,]\d{1,2})?)\s*(?=" + MONEDA.pattern + r")", t))
    monto = Decimal(1)
    if len(cantidades) > 1:
        return ("ambigua",)
    if cantidades:
        m = cantidades[0]
        # Never treat a suffix of a grouped number or a detached sign as the amount.
        # NFKD already converts no-break spaces into ordinary spaces.
        if re.search(r"\d(?:\s+|\s*['’]\s*)$|[-−]\s*$", t[:m.start()]):
            return ("ambigua",)
        moneda = MONEDA.match(t, m.end())
        origen = moneda.lastgroup
        destino = next(x.lastgroup for x in monedas if x.lastgroup != origen)
        monto = Decimal(m.group(1).replace(",", "."))
    elif re.search(r"\d", t):
        return ("ambigua",)
    return origen, destino, monto

class _SinRedireccion(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None  # HTTPError de urllib, sin solicitar otro destino.

def descargar():
    req=urllib.request.Request(URL, headers={"User-Agent":"Luna/8.0.35","Accept":"application/json"})
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({}), _SinRedireccion()).open(req, timeout=10) as r:
            raw=r.read(65537)
            if len(raw)>65536: raise ValueError("respuesta extensa")
    except urllib.error.HTTPError as exc:
        exc.close()
        raise
    return json.loads(raw,parse_float=Decimal)

def validar(data, ahora):
    if not isinstance(data,dict) or data.get("result")!="success" or data.get("base_code")!="EUR":
        raise ValueError("respuesta inválida")
    fecha=data.get("time_last_update_unix")
    if type(fecha) is not int or fecha>ahora+300 or ahora-fecha>48*3600:
        raise ValueError("fecha no vigente")
    rates=data.get("rates")
    if not isinstance(rates,dict): raise ValueError("faltan tasas")
    valores={}
    for k in ALIAS:
        valor=rates.get(k)
        if type(valor) not in (int,float,Decimal): continue
        d=Decimal(str(valor))
        if d.is_finite() and d>0: valores[k]=d
    if valores.get("EUR")!=1: raise ValueError("base inválida")
    return fecha,valores

def _obtener_cotizacion(ahora):
    """Un intento por hora por proceso, incluso tras error/429; no amplía vigencia."""
    global _CACHE, _PROXIMO_INTENTO
    with _CANDADO:
        reloj = time.monotonic()
        if _PROXIMO_INTENTO is not None and reloj < _PROXIMO_INTENTO:
            if _CACHE is None:
                raise ValueError("consulta en pausa")
            return validar(_CACHE, ahora)
        # Reservar antes de iniciar la consulta, también si falla o se limita.
        _PROXIMO_INTENTO = reloj + _INTERVALO
        _CACHE = None
        data = descargar()
        resultado = validar(data, ahora)
        _CACHE = data
        return resultado

def responder(texto, *, obtener=None, ahora=None):
    consulta=interpretar(texto)
    if consulta is None: return None
    if consulta == ("denominacion_lek",):
        return "¿Te refieres a lek albaneses actuales (ALL)? Indica la cantidad en ALL de hoy, sin «viejos» ni «nuevos». No asumiré una conversión entre denominaciones."
    if len(consulta)==1:
        return "Solo puedo consultar una cotización de referencia reciente. Indica dos monedas y, opcionalmente, una cantidad sin separador de miles."
    origen,destino,monto=consulta
    ahora=time.time() if ahora is None else ahora
    try:
        fecha, rates = (validar(obtener(), ahora) if obtener is not None
                        else _obtener_cotizacion(ahora))
        tasa=rates[destino]/rates[origen]
        def fmt(x):return format(x,".8f").rstrip("0").rstrip(".").replace(".",",") or "0"
        utc=datetime.fromtimestamp(fecha,timezone.utc).strftime("%d/%m/%Y %H:%M UTC")
        return (f"{fmt(monto)} {origen} ≈ {fmt(monto*tasa)} {destino}\n"
                f"1 {origen} ≈ {fmt(tasa)} {destino}\n"
                f"1 {destino} ≈ {fmt(1/tasa)} {origen}\n"
                f"Datos de referencia actualizados: {utc}.\n"
                "Fuente: ExchangeRate-API — https://www.exchangerate-api.com\n"
                "Actualización diaria, no cotización instantánea; el banco o la casa de cambio puede aplicar comisiones.")
    except (OSError,ValueError,TypeError,KeyError,ArithmeticError,InvalidOperation):
        return "No pude obtener una cotización reciente válida. No voy a inventar una cifra ni consultar un modelo para estimarla."
