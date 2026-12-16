import ast, difflib, pathlib, re, sys, tempfile, types
from fractions import Fraction
from decimal import Decimal
root=pathlib.Path(__file__).resolve().parents[1]
payload=ast.parse((root/"LUNA-Actualizacion-8.0.22.txt").read_text(encoding="utf-8"))
d=ast.literal_eval(next(n.value for n in payload.body if isinstance(n,ast.Assign) and [t.id for t in n.targets if isinstance(t,ast.Name)]==["BASES"]))
baseline=next(iter(d.values()))["luna_resolver.py"]["nuevo"]
def change(a,b):
    global fixed
    if fixed.count(a)!=1:
        raise ValueError(f"Unexpected pinned source: {a}")
    fixed=fixed.replace(a,b)
fixed=baseline
change(r'MONEY=re.compile(rf"({N})(?:\s*{MON})?",re.I)', r'MONEY=re.compile(rf"(?:({N})\s*{MON}|{MON}\s*({N}))",re.I)')
change('def _decimal(q):','''def _euros(t):
    if not re.fullmatch(r"[0-9]{1,9}(?:[.,][0-9]{1,2})?",t):
        raise ValueError("Importe ambiguo. Escribe euros sin separador de miles, con hasta dos decimales (p. ej., 1200 EUR o 2,35 EUR).")
    return _num(t)

def _decimal(q):''')
# Capture grouped amounts in recognized money requests before the strict validator.
# Keep the grammar for nonmonetary expressions unchanged.
change('MON=r"(?:euros?|€|EUR)"','MON=r"(?:euros?|€|EUR)"\nIMPORTE=r"[0-9]{1,9}(?:[.,][0-9]{1,4}){0,3}"')
for prefix in ("PRESUPUESTO=", "COMPARAR=", "MEMORIA=", "MONEY="):
    line=next(l for l in fixed.splitlines() if l.startswith(prefix))
    change(line,line.replace("{N}","{IMPORTE}"))

change('p,n,c=_num(presupuesto),int(cantidad),_num(precio)','p,n,c=_euros(presupuesto),int(cantidad),_euros(precio)')
change('a,b=int(n1),int(n2);x,y=_num(p1),_num(p2)','a,b=int(n1),int(n2);x,y=_euros(p1),_euros(p2)')
change('_presupuesto(p,n,m[1])+','_presupuesto(p,n,m[1] or m[2])+')
def prohibited(*_a, **_kw):
    raise AssertionError("Unexpected call outside the price route")
class Recall:
    value=""
    def __init__(self,_path): pass
    def recuperar(self,tema,*,contar):
        assert tema=="Precio pan" and contar
        return ({"respuesta":self.value},"exacta")
class Experience:
    def __init__(self,_path): pass
    def registrar(self,route,state,_started): self.events.append((route,state))
    events=[]
def arith(expr):
    def val(n):
        if type(n) is ast.Constant and type(n.value) is int:return Fraction(n.value)
        if type(n) is ast.UnaryOp and type(n.op) is ast.USub:return -val(n.operand)
        if type(n) is ast.BinOp:
            a,b=val(n.left),val(n.right)
            if type(n.op) is ast.Div:return a/b
            if type(n.op) is ast.Mult:return a*b
            if type(n.op) is ast.Sub:return a-b
        raise AssertionError(ast.dump(n))
    return val(ast.parse(expr,mode="eval").body)
def calculate(expr):
    q=arith(expr)
    return format(Decimal(q.numerator)/Decimal(q.denominator),'f')
def verify(expr):
    a,b=expr.split("=")
    return "Correcto." if arith(a)==Fraction(b) else "Incorrecto."
def load(src):
    # Execute only the AST-extracted resolver; all subsystem imports below are synthetic.
    for module, data in {
        "luna_recursos":{"exigir_ram":lambda *_:None},
        "luna_verificador":{"verificar_calculo":verify},
        "luna_herramientas_v10":{"calcular":calculate,"proteger_secretos":lambda s:s},
        "luna_agente":{"razonar_local":prohibited},
        "luna_cognicion":{"calculo_natural":prohibited},
        "luna_experiencia":{"Experiencia":Experience},
        "luna_ciclos":{"Ciclos":prohibited},
        "memoria_avanzada_luna":{"Recuerdos":Recall},
        "luna_objetivos":{"Objetivos":prohibited},
    }.items():
        m=types.ModuleType(module)
        vars(m).update(data)
        sys.modules[module]=m
    ns={}
    exec(compile(src,"luna_resolver.py","exec"),ns)
    return ns["resolver_integrado"]
query="Tengo 50 euros y compro 7 unidades al precio de mi memoria: Precio pan"
cases=[
    ("memoria_sin_moneda", "8", query, ("no contiene un precio inequívoco en euros",)),
    ("memoria_agrupacion_ambigua", "1.200 euros", query, ("Importe ambiguo",)),
    ("memoria_eur_explicito", "8 EUR", query, ("Faltan 6 €","= 56 €")),
    ("memoria_prefijo_eur", "€2,35", query, ("= 16.45 €",)),
    ("presupuesto_decimal", "", "Tengo 10 euros y compro 3 unidades a 2,35 euros cada una", ("= 7.05 €",)),
    ("presupuesto_agrupacion_ambigua", "", "Tengo 1.200 euros y compro 3 unidades a 8 euros", ("Importe ambiguo",)),
    ("comparacion_agrupacion_ambigua", "", "compara 6 unidades por 1.200 euros con 10 unidades por 14 euros", ("Importe ambiguo",)),
    ("presupuesto_agrupacion_mixta", "", "Tengo 1.200,50 euros y compro 3 unidades a 8 euros", ("Importe ambiguo",)),
]
with tempfile.TemporaryDirectory() as d:
    before,after=load(baseline),load(fixed)
    old_failed=[]
    for name,value,request,wants in cases:
        Recall.value=value
        old,new=before(d,request),after(d,request)
        if not all(w in (old or "") for w in wants):old_failed.append(name)
        assert all(w in (new or "") for w in wants),(name,new)
    print("baseline_mismatches",old_failed)
    assert set(old_failed)=={"memoria_sin_moneda","memoria_agrupacion_ambigua","memoria_prefijo_eur","presupuesto_agrupacion_ambigua","comparacion_agrupacion_ambigua","presupuesto_agrupacion_mixta"}
    print("fixed_cases",len(cases),"PASS")
# Use the actual 8.0.25 integration router, with no model, Telegram or network.
integrated=ast.parse((root/"LUNA-Actualizacion-8.0.25.txt").read_text(encoding="utf-8"))
integrated_bases=ast.literal_eval(next(n.value for n in integrated.body if isinstance(n,ast.Assign)
                                     and [t.id for t in n.targets if isinstance(t,ast.Name)]==["BASES"]))
integration_source=next(iter(integrated_bases.values()))["luna_integracion.py"]["nuevo"]
def module(name,attrs):
    m=types.ModuleType(name)
    vars(m).update(attrs)
    sys.modules[name]=m
resolver=load(fixed)
module("luna_resolver",{"resolver_integrado":resolver})
sys.modules["memoria_avanzada_luna"].MemoriaError=ValueError
sys.modules["luna_cognicion"].memoria_natural=prohibited
sys.modules["luna_experiencia"].clasificar=lambda t:"error" if t.startswith(("No pude","El recuerdo")) else "ok"
for module_name,attrs in {
    "luna_aprendizaje":{"ensenar_natural":lambda *_:None,"presentar":prohibited},
    "luna_curiosidad":{"Curiosidad":prohibited},
    "luna_semantica":{"buscar_semantica":prohibited},
    "luna_ideas":{"ideas":prohibited},
}.items():
    module(module_name,attrs)
scope={}
exec(compile(integration_source,"luna_integracion.py","exec"),scope)
with tempfile.TemporaryDirectory() as d:
    i=scope["Integracion"](d)
    for name,value,request,wants in cases:
        Recall.value=value
        Experience.events.clear()
        actual=i.natural(request)
        assert all(w in (actual or "") for w in wants),(name,actual)
        assert [route for route,_ in Experience.events]==["resolver","ruta_resolver"],Experience.events
    print("integration_825_routed_cases",len(cases),"PASS")
patch = "".join(difflib.unified_diff(baseline.splitlines(True),fixed.splitlines(True),fromfile="a/luna_resolver.py",tofile="b/luna_resolver.py"))
assert (root/"qa"/"resolver-precios-822.patch").read_text(encoding="utf-8") == patch
