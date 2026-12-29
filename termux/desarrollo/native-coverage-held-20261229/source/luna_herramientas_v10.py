"""Herramientas locales de Luna. No ejecuta código recibido ni llama a APIs."""
from __future__ import annotations
import ast
import hashlib
import importlib.util
import json
import os
import re
import shutil
import sqlite3
import unicodedata
from luna_evidencia_chat import memory_display,memory_safe
from contextlib import closing
from decimal import Decimal, InvalidOperation, localcontext, ROUND_HALF_EVEN
from pathlib import Path

VERSION = '10.0.0'

def normalizar(texto):
    return ''.join(c for c in unicodedata.normalize('NFKD', texto.casefold()) if not unicodedata.combining(c))

def proteger_secretos(texto):
    patrones = [r'\bsk-[A-Za-z0-9_-]{16,}', r'\bAIza[A-Za-z0-9_-]{25,}', r'\bgh[pousr]_[A-Za-z0-9_]{20,}', r'\b\d{6,12}:[A-Za-z0-9_-]{20,}']
    for patron in patrones:
        texto = re.sub(patron, '[secreto omitido]', texto)
    return re.sub(r'(?im)^\s*(\w*(?:API_KEY|TOKEN|PASSWORD|SECRET)\w*)\s*=\s*.+$', r'\1=[secreto omitido]', texto)

def recuerdos_relevantes(recuerdos, pregunta, limite=6000):
    palabras = set(re.findall(r'\w{3,}', normalizar(pregunta)))
    orden = sorted(enumerate(recuerdos), key=lambda item: (-len(palabras & set(re.findall(r'\w{3,}', normalizar(item[1])))), item[0]))
    salida=[]; usados=0
    for _, texto in orden:
        if not memory_safe(texto,proteger_secretos):continue
        texto=proteger_secretos(texto)
        if usados + len(texto) > limite: continue
        salida.append(texto); usados+=len(texto)
    return salida

def calcular(expresion):
    expresion=expresion.strip().replace(',', '.')
    if not expresion or len(expresion)>200: raise ValueError('Usa una expresión de hasta 200 caracteres.')
    raiz=ast.parse(expresion, mode='eval')
    if len(list(ast.walk(raiz)))>80: raise ValueError('La expresión es demasiado compleja.')
    def evaluar(nodo):
        if isinstance(nodo, ast.Constant) and type(nodo.value) in (int,float):
            return Decimal(ast.get_source_segment(expresion,nodo))
        if isinstance(nodo,ast.UnaryOp) and isinstance(nodo.op,(ast.UAdd,ast.USub)):
            valor=evaluar(nodo.operand); return -valor if isinstance(nodo.op,ast.USub) else valor
        if isinstance(nodo,ast.BinOp) and isinstance(nodo.op,(ast.Add,ast.Sub,ast.Mult,ast.Div,ast.Mod)):
            a,b=evaluar(nodo.left),evaluar(nodo.right)
            if isinstance(nodo.op,ast.Add): return a+b
            if isinstance(nodo.op,ast.Sub): return a-b
            if isinstance(nodo.op,ast.Mult): return a*b
            if isinstance(nodo.op,ast.Div): return a/b
            return a%b
        raise ValueError('Solo números, paréntesis y + - * / %. Sin ejecutar código.')
    with localcontext() as contexto:
        contexto.prec=28
        resultado=evaluar(raiz.body)
    if not resultado.is_finite() or abs(resultado.adjusted())>100: raise ValueError('Resultado fuera del límite permitido.')
    # For the already-bounded rational grammar, avoid rounding at each
    # intermediate operation. Keep the existing calculator and its display
    # for modulo, scientific notation, longer expressions and unchanged values.
    if len(expresion)<=160:
        from luna_verificador import _valor_racional
        try:
            exacto=_valor_racional(expresion)
        except (ValueError,SyntaxError,ZeroDivisionError,OverflowError,RecursionError):
            pass
        else:
            with localcontext() as contexto:
                contexto.prec=28
                contexto.rounding=ROUND_HALF_EVEN
                final=Decimal(exacto.numerator)/Decimal(exacto.denominator)
            if not final.is_finite() or abs(final.adjusted())>100:
                raise ValueError('Resultado fuera del límite permitido.')
            if final!=resultado:
                resultado=final
    return format(resultado,'f')

def revisar_codigo(nombre,texto):
    if not nombre.lower().endswith('.py'): return 'La revisión local de sintaxis admite Python (.py). Para otros lenguajes Luna puede revisar el texto, sin afirmar que lo ejecutó.'
    try: arbol=ast.parse(texto,filename=nombre)
    except SyntaxError as error: return f'Error de sintaxis: línea {error.lineno}, columna {error.offset}: {error.msg}'
    except (ValueError,RecursionError): return 'No pude analizar el código: formato o complejidad fuera del límite.'
    hallazgos=[]
    for nodo in ast.walk(arbol):
        if isinstance(nodo,ast.ExceptHandler) and nodo.type is None:
            hallazgos.append(f'Línea {nodo.lineno}: except sin tipo; puede esconder errores e interrupciones.')
        if isinstance(nodo,ast.Call) and isinstance(nodo.func,ast.Name) and nodo.func.id in ('eval','exec'):
            hallazgos.append(f'Línea {nodo.lineno}: uso de {nodo.func.id}; revisa el origen de los datos.')
    return 'Sintaxis Python válida; no se ejecutó y no prueba su funcionamiento.\n' + ('\n'.join(hallazgos[:12]) or 'No encontré los patrones revisados (except vacío, eval, exec).')

class Herramientas:
    def __init__(self,root): self.root=Path(root); self.ruta=self.root/'herramientas_luna.sqlite3'
    def _db(self):
        self.root.mkdir(parents=True,exist_ok=True)
        if self.ruta.is_symlink(): raise ValueError('La base local no puede ser un enlace.')
        fd=os.open(self.ruta,os.O_CREAT|os.O_WRONLY,0o600);os.close(fd);os.chmod(self.ruta,0o600)
        db=sqlite3.connect(self.ruta,timeout=5)
        db.execute('CREATE TABLE IF NOT EXISTS documentos (id INTEGER PRIMARY KEY, nombre TEXT NOT NULL, texto TEXT NOT NULL, huella TEXT UNIQUE NOT NULL, fecha TEXT DEFAULT CURRENT_TIMESTAMP)')
        db.execute('CREATE TABLE IF NOT EXISTS tareas (id INTEGER PRIMARY KEY, texto TEXT NOT NULL, hecha INTEGER DEFAULT 0, fecha TEXT DEFAULT CURRENT_TIMESTAMP)')
        db.commit();return db
    def guardar_documento(self,nombre,texto):
        if not texto.strip() or len(texto)>45100: raise ValueError('Documento vacío o demasiado largo.')
        nombre=Path(nombre).name[:120];texto=proteger_secretos(texto)
        huella=hashlib.sha256((nombre+'\0'+texto).encode()).hexdigest()
        with closing(self._db()) as db, db:
            previo=db.execute('SELECT id FROM documentos WHERE huella=?',(huella,)).fetchone()
            if previo:return previo[0]
            count=db.execute('SELECT COUNT(*),COALESCE(SUM(length(texto)),0) FROM documentos').fetchone()
            if count[0]>=100 or count[1]+len(texto)>2000000:raise ValueError('Archivo local lleno (100 documentos / 2 millones de caracteres). No borré documentos anteriores.')
            return db.execute('INSERT INTO documentos(nombre,texto,huella) VALUES(?,?,?)',(nombre,texto,huella)).lastrowid
    def documento(self,numero):
        with closing(self._db()) as db, db: fila=db.execute('SELECT nombre,texto FROM documentos WHERE id=?',(numero,)).fetchone()
        if fila is None:raise ValueError('No existe ese documento; consulta /archivos.')
        return {'nombre':fila[0],'texto':fila[1]}
    def comando(self,comando,argumento,recuerdos=None,documento=None):
        try:return self._comando(comando,argumento,recuerdos,documento)
        except (ValueError,SyntaxError,InvalidOperation,ArithmeticError,sqlite3.Error,OSError) as error:
            return 'No pude completar la herramienta: ' + (str(error)[:180] if isinstance(error,(ValueError,SyntaxError)) else type(error).__name__)
    def _comando(self,comando,argumento,recuerdos,documento):
        if comando=='/capacidades':
            return ("Herramientas locales de cálculo, tareas y archivo. Su integración depende de la aplicación que las llama. Vídeo completo y acciones autónomas externas no están integrados. Las tareas son una lista, sin recordatorios automáticos.")
        if comando=='/calcular':return 'Resultado local: '+calcular(argumento)
        if comando=='/salud_local':
            modulos=['pypdf','sqlite3'];binarios=['ffmpeg','tesseract','pdftotext','sv']
            lineas=['Diagnóstico local; no comprueba APIs ni conexión:']
            lineas += [f'{m}: '+('instalado' if importlib.util.find_spec(m) else 'falta') for m in modulos]
            lineas += [f'{m}: '+('disponible' if shutil.which(m) else 'falta') for m in binarios]
            lineas += [f'{p}: '+('presente' if (self.root/p).is_file() else 'falta') for p in ['telegram_luna.py','memoria_privada.json','recuerdos_luna.json']]
            lineas.append('Tesseract presente no significa que Luna tenga OCR integrado.')
            return '\n'.join(lineas)
        if comando=='/buscar_recuerdo':
            palabras=normalizar(argumento).split()
            if not palabras:raise ValueError('Usa /buscar_recuerdo palabras.')
            lista=recuerdos.listar() if recuerdos else []
            filas=[f'{i}. {memory_display(t,proteger_secretos)}' for i,t in enumerate(lista,1) if all(p in normalizar(t) for p in palabras)]
            return '\n'.join(filas)[:3500] or 'No encontré ese recuerdo.'
        if comando=='/revisar_codigo':
            datos=documento.cargar() if documento else None
            return revisar_codigo(datos['nombre'],datos['texto']) if datos else 'Envía primero un archivo .py.'
        if comando in ('/archivos','/buscar_archivo'):
            with closing(self._db()) as db, db:filas=db.execute('SELECT id,nombre,texto FROM documentos ORDER BY id DESC').fetchall()
            palabras=normalizar(argumento).split() if comando=='/buscar_archivo' else []
            if comando=='/buscar_archivo' and not palabras:raise ValueError('Usa /buscar_archivo palabras.')
            filas=[f'{i}. {nombre} ({len(t)} caracteres)' for i,nombre,t in filas if all(p in normalizar(nombre+' '+t) for p in palabras)]
            return ('Documentos guardados:\n'+'\n'.join(filas[:40])+'\nUsa /archivo número pregunta.')[:3800] if filas else 'No hay documentos coincidentes.'
        if comando=='/olvidar_archivo':
            if not argumento.isdigit():raise ValueError('Usa /olvidar_archivo número.')
            with closing(self._db()) as db, db:cursor=db.execute('DELETE FROM documentos WHERE id=?',(int(argumento),))
            return 'Documento eliminado del archivo local; /olvidar_documento borra también la copia del último documento.' if cursor.rowcount else 'No existe ese documento.'
        if comando=='/tarea':
            if not argumento or len(argumento)>500:raise ValueError('Usa /tarea texto, hasta 500 caracteres.')
            with closing(self._db()) as db, db:
                if db.execute('SELECT COUNT(*) FROM tareas').fetchone()[0]>=1000:raise ValueError('Límite local de 1000 tareas.')
                numero=db.execute('INSERT INTO tareas(texto) VALUES(?)',(proteger_secretos(argumento),)).lastrowid
            return f'Tarea {numero} guardada; consulta /tareas. No programa avisos.'
        if comando=='/tareas':
            from luna_estado_local import reply
            return reply(self.root,"tarea")
        if comando=='/hecho':
            if not argumento.isdigit():raise ValueError('Usa /hecho número.')
            with closing(self._db()) as db, db:cursor=db.execute('UPDATE tareas SET hecha=1 WHERE id=?',(int(argumento),))
            return 'Tarea marcada como hecha.' if cursor.rowcount else 'No existe esa tarea.'
        return None
