"""Shadow-only sq↔es invariant checker. Not a translator or an FX calculator."""
from decimal import Decimal
import re
import unicodedata

UNITS = (
    (r"lekë?\s+të\s+vjet(?:ra|ër)|lek(?:es)?\s+antigu(?:o|os)", "LEK_OLD"),
    (r"lekë?\s+të\s+rinj|lek(?:es)?\s+nuev(?:o|os)", "LEK_NEW"),
    (r"dollarë?\s+amerikanë?|dólar(?:es)?\s+estadounidenses?|usd", "USD"),
    (r"eur|euro(?:s)?|€", "EUR"),
    (r"all", "ALL"),
    (r"lekë?|lekes|\$|dólar(?:es)?|dollarë?", None),
    (r"kg|kilogram(?:ë|os?)|kilos?", "KG"),
    (r"lit(?:ër|ra|ros?)|l", "L"),
)
UNIT = "(?:" + "|".join(f"(?:{r})" for r, _ in UNITS) + ")"
UNITS_ONLY = re.compile(r"(?<!\w)" + UNIT + r"(?!\w)")
WORD_NUMBERS = {
    "një":1, "dy":2, "tre":3, "tri":3, "katër":4, "pesë":5,
    "un":1, "una":1, "uno":1, "dos":2, "tres":3, "cuatro":4, "cinco":5,
}
NUM = r"(?:[+\-]?(?:[0-9]{1,3}(?: [0-9]{3})+|[0-9]+)(?:[.,][0-9]+)?|" + "|".join(WORD_NUMBERS) + ")"
SUFFIX = re.compile(r"(?<![\w.,+\-])(?P<number>"+NUM+r") *(?P<unit>"+UNIT+r")(?!\w)")
PREFIX = re.compile(r"(?<!\w)(?P<unit>€|\$) *(?P<number>"+NUM+r")(?![\w,]|\.[0-9])")
NEGATION = re.compile(r"\b(?:mos|nuk|s'|no|nunca|ni)\b")
ACTIONS = (
    (r"dërgo(?:ni)?|envía|envíe(?:s|n)?|enviar", "SEND"),
    (r"merr(?:ni)?|toma|tome(?:s|n)?", "TAKE"),
    (r"kam|(?:solo |solamente )?tengo", "HAVE"),
)
PAIRED_COUNT_WORD = re.compile(r"\b(?:" + "|".join(WORD_NUMBERS) + r")\b")

def normalize(text):
    if not isinstance(text, str) or not text.strip() or len(text) > 1024:
        raise ValueError("unparsed text")
    if any(unicodedata.category(c) in {"Cf","Cs"} for c in text):
        raise ValueError("unsupported control")
    return re.sub(r"[^\S\n]+", " ", unicodedata.normalize("NFC", text)
                  .casefold().replace("’", "'").replace("−", "-")).strip()

def amount(raw):
    if raw in WORD_NUMBERS:
        return Decimal(WORD_NUMBERS[raw])
    plain = raw.replace(" ", "")
    if re.search(r"[.,][0-9]{3}$", plain):
        raise ValueError("ambiguous separator")
    if len(plain) > 24:
        raise ValueError("number exceeds bound")
    return Decimal(plain.replace(",", "."))

def unit(raw):
    for form, kind in UNITS:
        if re.fullmatch(form, raw):
            if kind is None:
                raise ValueError("ambiguous unit")
            return kind
    raise ValueError("unknown unit")

def clauses(text):
    return [s.strip(" ,") for s in re.split(r"[;\n!?]+|\.(?=\s|$)", text) if s.strip(" ,")]

def parse_clause(text):
    anchored = re.match(r"^(?:(mos|nuk|no)\s+)?", text)
    negative = bool(anchored.group(1))
    body = text[anchored.end():]
    action = next((name for expr, name in ACTIONS if re.match(r"^(?:"+expr+r")\b", body)), None)
    if NEGATION.search(body) or (negative and not action):
        raise ValueError("unresolved polarity")
    found = sorted([*SUFFIX.finditer(body), *PREFIX.finditer(body)], key=lambda m: m.start())
    prior = 0
    rest = []
    facts = []
    for m in found:
        if m.start() < prior:
            raise ValueError("overlapping facts")
        rest.append(body[prior:m.start()])
        prior = m.end()
        if m.start() and body[m.start()-1] in "+-−":
            raise ValueError("unsupported sign")
        facts.append((amount(m["number"]), unit(m["unit"])))
    rest.append(body[prior:])
    remainder = " ".join(rest)
    if any(c.isdecimal() for c in remainder) or UNITS_ONLY.search(remainder) or PAIRED_COUNT_WORD.search(remainder):
        raise ValueError("unparsed quantity or anchor")
    return (action, negative, tuple(facts))

def check(source, target):
    """Report retained scoped invariants, not a judgment of meaning or instructions."""
    try:
        src = normalize(source)
        dst = normalize(target)
        if not any(c.isdecimal() for c in src+dst) and not UNITS_ONLY.search(src+" "+dst):
            return "NOT_APPLICABLE"
        lhs = [parse_clause(part) for part in clauses(src)]
        rhs = [parse_clause(part) for part in clauses(dst)]
        if len(lhs) != len(rhs) or not any(c[2] for c in lhs):
            return "REVIEW"
        if len(lhs) > 1 and any(c[2] and not c[0] for c in [*lhs, *rhs]):
            return "REVIEW"
        if lhs != rhs:
            return "MISMATCH"
        return "DETECTED_VALUES_PRESERVED"
    except (ValueError, ArithmeticError):
        return "REVIEW"
