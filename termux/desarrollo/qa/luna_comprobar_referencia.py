"""Local comparison of explicitly supplied, bounded Spanish records.
No model, web, action, persistence or claim about the truth of the source.
"""
import re
import unicodedata
from decimal import Decimal
from dataclasses import dataclass

START = re.compile(r"^texto de referencia\s*:", re.I)
DIVIDER = re.compile(r"(?:^|\s+)seg[uú]n (?:este|el) texto\s*,\s*", re.I)
HEADING = re.compile(r"^informe(?: de [a-záéíóúüñ ]{1,35})?\s*:\s*", re.I)
ENTITY = r"(?:el|la) ([a-záéíóúüñ][a-záéíóúüñ-]{1,24} [a-z][a-z0-9_-]{0,15})"
VERB = r"(contiene|pesa|cuesta|tarda)"
NUMBER = r"([0-9]{1,9}(?:[.,][0-9]{1,2})?)"
UNIT = r"(litros?|mililitros?|kilogramos?|gramos?|euros?|c[eé]ntimos?|minutos?|segundos?)"
FACT = ENTITY + r"\s+" + VERB + r"\s+" + NUMBER + r"\s+" + UNIT
ROW = re.compile(FACT + r"\.", re.I)
CLAIM = re.compile(r"¿?es cierto que " + FACT + r"\?(?: explica (?:tu respuesta|por qu[eé])\.)?", re.I)
ASK = re.compile(r"¿?cu[aá]nto " + VERB + r"\s+" + ENTITY + r"\?(?: si el dato no aparece, dilo\.)?", re.I)
MISSING = re.compile(r"no se registra (?:el |la )?(peso|volumen|coste|duraci[oó]n)\.", re.I)
LIMIT = "No puedo comprobar ese texto de forma fiable. Separa un fragmento breve y una pregunta explícita."
FIELDS = {"contiene":"volumen", "volumen":"volumen", "pesa":"peso", "peso":"peso",
          "cuesta":"coste", "coste":"coste", "tarda":"duración", "duracion":"duración", "duración":"duración"}
UNITS = {"volumen":{"litro","mililitro"}, "peso":{"gramo","kilogramo"},
         "coste":{"euro","céntimo"}, "duración":{"minuto","segundo"}}

@dataclass(frozen=True)
class Fact:
    entity: str
    field: str
    value: Decimal
    unit: str
    literal: str

def intent(text):
    return isinstance(text,str) and START.match(text.strip()) is not None

def key(value):
    return unicodedata.normalize("NFC",value).lower()

def entity_key(entity):
    noun,identifier=entity.rsplit(" ",1)
    return key(noun)+" "+identifier  # opaque identifiers are case-sensitive

def fact(entity,verb,value,unit,literal):
    field=FIELDS.get(key(verb),"")
    unit=key(unit).removesuffix("s")
    unit="céntimo" if unit=="centimo" else unit
    if unit not in UNITS.get(field,set()):
        return None
    return Fact(entity_key(entity),field,Decimal(value.replace(",",".")),unit,literal)

def display(source):
    return ("No puedo verificar esa afirmación de forma fiable con los datos que reconozco. Texto aportado: «"
            +source+"». No he comprobado su veracidad fuera del texto.")

def quote(source):
    return "«"+source+"». No he comprobado su veracidad fuera del texto."

def comprobar(text):
    if not intent(text):
        return None
    s=text.strip()
    if len(s)>1600:
        return LIMIT
    start=START.match(s)
    divider=DIVIDER.search(s,start.end())
    if not divider:
        return LIMIT
    source=s[start.end():divider.start()].strip()
    question=s[divider.end():].strip()
    if not source or len(source)>1200 or not question or DIVIDER.search(question):
        return LIMIT
    body=HEADING.sub("",source,count=1)
    parts=re.split(r"(?<=\.)\s+",body)
    if not 1<=len(parts)<=12:
        return display(source)
    rows=[];missing=[];entities=set()
    for row in parts:
        match=ROW.fullmatch(row)
        if match:
            f=fact(*match.groups(),row)
            if f is None:
                return display(source)
            rows.append(f);entities.add(f.entity);continue
        absent=MISSING.fullmatch(row)
        if not absent:
            return display(source)
        missing.append((FIELDS[key(absent[1])],row))
    if any(field==f.field for field,_ in missing for f in rows):
        return display(source)
    claim=CLAIM.fullmatch(question)
    ask=ASK.fullmatch(question)
    wanted=None
    if claim:
        wanted=fact(*claim.groups(),"")
        if wanted is None:
            return display(source)
        entity,field=wanted.entity,wanted.field
    elif ask:
        entity,field=entity_key(ask[2]),FIELDS[key(ask[1])]
    else:
        return display(source)
    if entity not in entities:
        return display(source)
    matches=[f for f in rows if f.entity==entity and f.field==field]
    if not matches:
        absent=next((literal for missing_field,literal in missing if missing_field==field),None)
        if absent:
            return "El texto no proporciona ese dato: "+quote(absent)
        return "No encontré ese dato en los registros reconocidos. "+display(source)
    known=matches[0]
    if any((f.unit,f.value)!=(known.unit,known.value) for f in matches):
        return display(source)
    if not claim:
        return "Según el texto: "+quote(known.literal)
    if known.unit!=wanted.unit:
        return display(source)
    return ("Sí, coincide con el texto: " if known.value==wanted.value else
            "No, el texto contradice esa afirmación: ")+quote(known.literal)
