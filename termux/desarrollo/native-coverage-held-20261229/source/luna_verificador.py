"""Verificación local acotada: coherencia numérica y procedencia, no verdad universal."""
import ast
import re
from fractions import Fraction
from decimal import Decimal, InvalidOperation, localcontext, ROUND_HALF_EVEN

_URL = re.compile(r'https?://[^\s<>\]\)]+', re.I)
_NUM = re.compile(r'(?<!\w)\d+(?:[.,]\d+)?(?!\w)')
_PRECIO = re.compile(r'(?<!\w)(?:(€|\$|EUR|USD)\s*(\d+(?:[.,]\d+)?)|(\d+(?:[.,]\d+)?)\s*(euros?|EUR|€|USD|d[oó]lares?|\$))(?!\w)', re.I)
_HORA = re.compile(r'(?<!\d)([01]?\d|2[0-3]):([0-5]\d)(?!\d)')
_ACCION = re.compile(r'\b(?:he|hemos|ya he|acabo de)\s+(?:instalad[oa]|publicad[oa]|enviad[oa]|reservad[oa]|comprad[oa]|pagad[oa]|eliminad[oa]|ejecutad[oa]|modificad[oa]|subid[oa]|descargad[oa]|verificad[oa]|comprobad[oa])\b', re.I)

def _sin_links(texto):
    return re.sub(r'\[\d+\]', '', _URL.sub('', texto))

def _numero(valor):
    return valor.replace(',', '.').lstrip('0') or '0'

def _precios(texto):
    valores=set()
    for pref, n1, n2, suf in _PRECIO.findall(texto):
        moneda=(pref or suf).lower()
        tipo='EUR' if moneda in ('€','eur','euro','euros') else 'USD'
        valores.add((_numero(n1 or n2),tipo))
    return valores

def _horas(texto):
    return {(int(h),int(m)) for h,m in _HORA.findall(texto)}

def revisar_evidencia(respuesta, resultados):
    """Solo comprueba datos literales; una coincidencia no demuestra una afirmación."""
    if not isinstance(respuesta,str) or not respuesta.strip():
        return ["Respuesta vacía"]
    urls={str(r.get('url','')).rstrip('.,;') for r in resultados}
    evidencia="\n".join(str(r.get('title',''))+' '+str(r.get('snippet',''))+' '+str((r.get('pagina') or {}).get('texto','')) for r in resultados)
    texto=_sin_links(respuesta)
    base=_sin_links(evidencia)
    hallazgos=[]
    if any(u.rstrip('.,;') not in urls for u in _URL.findall(respuesta)):
        hallazgos.append("Enlace no recuperado")
    if _precios(texto)-_precios(base):
        hallazgos.append("Precio o moneda sin respaldo literal")
    if _horas(texto)-_horas(base):
        hallazgos.append("Hora sin respaldo literal")
    if {_numero(n) for n in _NUM.findall(texto)}-{_numero(n) for n in _NUM.findall(base)}:
        hallazgos.append("Número no encontrado en la evidencia")
    return hallazgos

def accion_no_registrada(texto):
    if not isinstance(texto,str):
        return False
    return any(not re.search(r"\b(?:no|nunca|jamas|jamás)\s+$", texto[max(0,m.start()-20):m.start()],re.I)
               for m in _ACCION.finditer(texto))

def _valor_racional(expresion):
    expresion=expresion.strip().replace(",",".")
    if not re.fullmatch(r"[0-9.()+*/\s-]+",expresion):
        raise ValueError()
    arbol=ast.parse(expresion,mode="eval")
    if len(list(ast.walk(arbol)))>70:
        raise ValueError()
    def evaluar(n):
        if isinstance(n,ast.Constant) and type(n.value) in (int,float):
            literal=ast.get_source_segment(expresion,n)
            if len(literal)>24:
                raise ValueError()
            return Fraction(literal)
        if isinstance(n,ast.UnaryOp) and isinstance(n.op,(ast.UAdd,ast.USub)):
            v=evaluar(n.operand)
            return -v if isinstance(n.op,ast.USub) else v
        if isinstance(n,ast.BinOp) and isinstance(n.op,(ast.Add,ast.Sub,ast.Mult,ast.Div)):
            a,b=evaluar(n.left),evaluar(n.right)
            if isinstance(n.op,ast.Add):return a+b
            if isinstance(n.op,ast.Sub):return a-b
            if isinstance(n.op,ast.Mult):return a*b
            return a/b
        raise ValueError()
    return evaluar(arbol.body)

def verificar_calculo(entrada):
    """Igualdad racional exacta, sin eval ni acceso externo."""
    try:
        izq, sep, der=entrada.partition("=")
        if not sep or "=" in der or len(entrada)>160:
            raise ValueError()
        a,b=_valor_racional(izq),_valor_racional(der)
        if a==b:
            return f"Correcto. Comprobación exacta: {a} = {b}."
        return f"Incorrecto. Resultado real: {a}; valor propuesto: {b}."
    except (ValueError,SyntaxError,ZeroDivisionError,OverflowError,RecursionError):
        return "No pude verificar. Usa /verificar 25*18 = 450 (solo números y + - * /; sin potencias)."

def verificar_resultado_decimal(expresion, texto, permitir_aproximacion=False):
    """Validate the saved local calculator value, not arbitrary proposed equalities.
    
    Exact fractions use the existing bounded AST verifier. Only a terminal
    result may be accepted as an explicitly labelled approximation, when
    it agrees numerically with the independently rounded exact rational.
    Disagreement from intermediate rounding remains blocked; nothing
    downstream is executed relying on approximate equality.
    """
    try:
        if not isinstance(expresion,str) or not 1<=len(expresion)<=160:
            raise ValueError()
        if not isinstance(texto,str) or len(texto)>132 or not re.fullmatch(r"[+-]?[0-9]+(?:\.[0-9]+)?",texto):
            raise ValueError()
        valor_decimal=Decimal(texto)
        if not valor_decimal.is_finite() or abs(valor_decimal.adjusted())>100:
            raise ValueError()
        exacto=_valor_racional(expresion)
        guardado=Fraction(valor_decimal)
        if exacto==guardado:
            return f"Correcto. Comprobación exacta: {exacto} = {guardado}."
        with localcontext() as contexto:
            contexto.prec=28
            contexto.rounding=ROUND_HALF_EVEN
            redondeado=Decimal(exacto.numerator)/Decimal(exacto.denominator)
        if valor_decimal!=redondeado:
            return "Incorrecto. El valor guardado no coincide con el valor racional exacto ni con su redondeo decimal de 28 cifras significativas; no se verificó."
        if not permitir_aproximacion:
            return "No pude verificar una igualdad exacta: el resultado es una aproximación decimal. Corrige el objetivo antes de ejecutar otros pasos."
        return (f"Correcto. Aproximación decimal verificada a 28 cifras significativas: {texto}. "
                f"Valor racional exacto: {exacto}. No son una igualdad exacta.")
    except (ValueError,SyntaxError,ZeroDivisionError,OverflowError,RecursionError,InvalidOperation,ArithmeticError):
        return "No pude verificar el resultado decimal con los límites de cálculo racional."
