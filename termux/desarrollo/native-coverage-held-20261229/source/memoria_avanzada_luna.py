"""Recuerdos explícitos y último documento, guardados solo en el dispositivo.

Ningún contenido se envía a GitHub. Los textos recuperados son datos del usuario,
no instrucciones para el sistema de Luna.
"""

from __future__ import annotations

import json
import fcntl
from contextlib import contextmanager
import os
import re
import tempfile
import stat
import luna_historial_guard as guard
from luna_evidencia_chat import memory_safe,memory_display
import unicodedata
from luna_herramientas_v10 import proteger_secretos
from datetime import datetime, timezone
from pathlib import Path


MAX_RECUERDOS = 300
MAX_RECUERDO_CHARS = 500
MAX_DOCUMENTO_CHARS = 45_000
MAX_CONTEXTO_DOCUMENTO = 11_000


class MemoriaError(ValueError):
    pass

class MemoriaOcupada(MemoriaError):
    """Only a genuine, checked flock contention."""
    pass

class CorreccionNoAplicada(MemoriaError):
    """Fixed, safe explanation; must not include the owner's field/value."""
    pass


def _guardar_privado(ruta: Path, datos: dict) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    temporal = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=ruta.parent,
            prefix=f".{ruta.name}.", delete=False,
        ) as salida:
            temporal = Path(salida.name)
            os.chmod(temporal, 0o600)
            json.dump(datos, salida, ensure_ascii=False, indent=2)
            salida.flush()
            os.fsync(salida.fileno())
        os.replace(temporal, ruta)
        os.chmod(ruta, 0o600)
    finally:
        if temporal is not None:
            temporal.unlink(missing_ok=True)


def _leer_privado(ruta: Path, limite: int) -> dict | None:
    if not ruta.exists():
        return None
    try:
        if ruta.stat().st_size > limite:
            raise MemoriaError(f"{ruta.name} supera el tamaño permitido")
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise MemoriaError(f"No pude leer {ruta.name}: {type(error).__name__}") from None
    if not isinstance(datos, dict):
        raise MemoriaError(f"Formato inválido en {ruta.name}; no lo sobrescribí")
    return datos


class Recuerdos:
    def __init__(self, ruta: Path):
        self.ruta = ruta

    @contextmanager
    def _bloqueo(self):
        self.ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta=Path(str(self.ruta)+".lock")
        fd=os.open(ruta,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW|os.O_NONBLOCK,0o600)
        try:
            st=os.fstat(fd);p=ruta.lstat()
            if (not stat.S_ISREG(st.st_mode) or st.st_uid!=os.getuid()
                    or st.st_nlink!=1 or st.st_mode&0o077 or st.st_size!=0
                    or (st.st_dev,st.st_ino)!=(p.st_dev,p.st_ino)):
                raise MemoriaError("Bloqueo de recuerdos no comprobable.")
            try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError as exc:raise MemoriaOcupada("Recuerdos ocupados; inténtalo de nuevo.") from exc
            # A cooperating old writer shares this inode; never continue
            # if a different lock appeared between inspection and flock.
            actual=ruta.lstat()
            if (actual.st_dev,actual.st_ino)!=(st.st_dev,st.st_ino) or not stat.S_ISREG(actual.st_mode) or actual.st_nlink!=1 or actual.st_mode&0o077:
                raise MemoriaError("Bloqueo de recuerdos cambió.")
            yield
        finally:os.close(fd)

    @staticmethod
    def validar(raw):
        if raw is None:return {"version":1,"recuerdos":[]}
        try:
            if len(raw)>1024*1024:raise MemoriaError("Recuerdos fuera de límite.")
            def pairs(pares):
                d={}
                for k,v in pares:
                    if k in d:raise MemoriaError("Claves repetidas en recuerdos.")
                    d[k]=v
                return d
            datos=json.loads(raw.decode("utf-8"),object_pairs_hook=pairs)
            json.dumps(datos,ensure_ascii=False,allow_nan=False).encode("utf-8")
        except (ValueError,TypeError,UnicodeError,RecursionError) as exc:
            raise MemoriaError("Recuerdos no comprobables; no los sobrescribí.") from exc
        if not isinstance(datos,dict) or ("version" in datos and
                (type(datos["version"]) is not int or datos["version"]!=1)):
            raise MemoriaError("Formato de recuerdos no comprobable.")
        if not isinstance(datos.get("recuerdos", []), list) or any(
            not isinstance(item, str) for item in datos.get("recuerdos", [])
        ):
            raise MemoriaError("La lista de recuerdos está dañada; no la sobrescribí")
        aprendizajes = datos.get("aprendizajes", [])
        if not isinstance(aprendizajes, list) or any(
            not isinstance(item, dict)
            or not all(isinstance(item.get(k), str) for k in ("pregunta", "respuesta", "fecha"))
            or not isinstance(item.get("historial"), list)
            or any(not isinstance(h, dict) or not all(isinstance(h.get(k), str)
                for k in ("respuesta", "fecha")) for h in item["historial"])
            for item in aprendizajes
        ):
            raise MemoriaError("Aprendizajes dañados; no los sobrescribí")
        for item in aprendizajes:
            variantes=item.get("variantes",[])
            usos=item.get("usos",0)
            if (not isinstance(variantes,list) or len(variantes)>12
                    or any(not isinstance(v,str) or not v.strip() or len(v)>240 for v in variantes)
                    or type(usos) is not int or usos<0):
                raise MemoriaError("Metadatos de aprendizaje dañados; no los sobrescribí")
        return datos

    def _datos(self,*,snapshot=False):
        try:raw=guard.read(self.ruta,limit=1024*1024)
        except (OSError,guard.HistorialError) as exc:
            raise MemoriaError("Archivo de recuerdos no comprobable.") from exc
        datos=self.validar(raw)
        return (datos,raw) if snapshot else datos

    def _guardar(self,datos,original):
        try:
            raw=json.dumps(datos,ensure_ascii=False,allow_nan=False,indent=2).encode("utf-8")
            self.validar(raw)
            guard.publish(self.ruta,raw,original,limit=1024*1024)
        except (ValueError,TypeError,UnicodeError,RecursionError,OSError,guard.HistorialError) as exc:
            raise MemoriaError("No confirmé el guardado de recuerdos.") from exc

    @staticmethod
    def _clave(texto):
        limpio = "".join(c for c in unicodedata.normalize("NFKD", texto.casefold())
                         if not unicodedata.combining(c))
        return " ".join(re.findall(r"\w+", limpio))

    @staticmethod
    def _clave_aprendizaje(texto):
        # A learned answer is an identity, not a topical search result.
        # Preserve accents, symbols, word boundaries and internal punctuation.
        # Only NFC, letter case, spaces and an outer question frame are equivalent.
        clave = " ".join(unicodedata.normalize("NFC", texto).lower().split())
        if clave.startswith("¿"):
            clave = clave[1:].lstrip()
        if clave.endswith("?"):
            clave = clave[:-1].rstrip()
        return unicodedata.normalize("NFC", clave) if re.search(r"\w", clave) else ""

    @staticmethod
    def _validar(texto, limite):
        if not memory_safe(texto,proteger_secretos):
            raise MemoriaError("Posible credencial o control de presentación; no guardaré ese texto.")
        texto = " ".join(texto.split())
        if proteger_secretos(texto) != texto or re.search(
            r"(?i)\b(?:sk-[a-z0-9_-]{16,}|ghp_[a-z0-9]{20,}|\d{6,12}:[a-z0-9_-]{20,})\b", texto
        ):
            raise MemoriaError("Parece una clave o token; no lo guardaré")
        if not texto or len(texto) > limite:
            raise MemoriaError(f"Escribe entre 1 y {limite} caracteres")
        return texto

    def listar(self) -> list[str]:
        return self._datos().get("recuerdos", [])[:MAX_RECUERDOS]

    def recordar(self, texto: str) -> bool:
        texto = self._validar(texto, MAX_RECUERDO_CHARS)
        with self._bloqueo():
            datos,original = self._datos(snapshot=True)
            recuerdos = datos.setdefault("recuerdos", [])
            if texto.casefold() in {item.casefold() for item in recuerdos}:
                return False
            if len(recuerdos) >= MAX_RECUERDOS:
                raise MemoriaError("La memoria está llena; conservé los recuerdos")
            recuerdos.append(texto)
            self._guardar(datos,original)
        return True

    def olvidar(self, numero: int) -> str:
        with self._bloqueo():
            datos,original = self._datos(snapshot=True)
            recuerdos = datos.setdefault("recuerdos", [])
            if not 1 <= numero <= len(recuerdos):
                raise MemoriaError("Número inexistente; consulta /recuerdos")
            eliminado = recuerdos.pop(numero - 1)
            self._guardar(datos,original)
            return eliminado

    @staticmethod
    def _etiqueta_campo(texto):
        # Preserve punctuation, accents, numbers and negation. The only
        # equivalence is a leading grammatical article and case/spacing.
        t=" ".join(unicodedata.normalize("NFC",unicodedata.normalize("NFC",texto).lower()).split())
        return re.sub(r"^(?:el|la|los|las) ","",t,count=1)

    @classmethod
    def _candidatos_campo(cls,datos,campo):
        etiqueta=cls._etiqueta_campo(campo)
        if not etiqueta:return []
        return [a for a in datos.get("aprendizajes",[]) if
                etiqueta in {cls._etiqueta_campo(t) for t in [a["pregunta"]]+a.get("variantes",[])}]

    @staticmethod
    def _actualizar_item(item,respuesta,fecha,origen):
        if item["respuesta"]==respuesta:return "ya existe"
        if len(item["historial"])>=25:
            raise MemoriaError("Historial lleno; conservé todas las versiones")
        item["historial"].append({"respuesta":item["respuesta"],"fecha":item["fecha"],"origen":item.get("origen","usuario")})
        item.update(respuesta=respuesta,fecha=fecha,origen=origen)
        return "corregido"

    def corregir_campo(self,campo,anterior,nuevo):
        """Compare and replace exactly one known field under the same lock.
        No fuzzy match, new field, context guess or automatic extraction.
        """
        campo=self._validar(campo,160)
        anterior=self._validar(anterior,160)
        nuevo=self._validar(nuevo,160)
        if re.search(r"(?i)\b(?:ese|esa|eso|este|esta|esto|aquel|aquella|aquello)\b",campo):
            raise CorreccionNoAplicada("No cambié nada. ¿Qué campo exacto quieres corregir?")
        with self._bloqueo():
            datos,original=self._datos(snapshot=True)
            opciones=self._candidatos_campo(datos,campo)
            if len(opciones)!=1:
                raise CorreccionNoAplicada("No cambié nada. ¿Qué campo exacto quieres corregir? No encontré una coincidencia única.")
            item=opciones[0]
            # Exact comparison of value, not normalized punctuation or
            # case: identifiers and decimal notation may be significant.
            if item["respuesta"]!=anterior:
                raise CorreccionNoAplicada("No cambié nada: el valor anterior no coincide con lo guardado. ¿Cuál es el valor anterior exacto?")
            estado=self._actualizar_item(item,nuevo,datetime.now(timezone.utc).isoformat(),"usuario")
            if estado=="corregido":self._guardar(datos,original)
            return estado

    def recuperar_campo(self,campo):
        """Read exact named field only; never choose between duplicates."""
        if not isinstance(campo,str) or len(campo)>160:return None
        opciones=self._candidatos_campo(self._datos(),campo)
        if len(opciones)>1:
            raise CorreccionNoAplicada("Hay más de un campo coincidente. ¿Cuál es el campo exacto?")
        return (opciones[0],"campo exacto") if opciones else None

    def aprender(self, pregunta: str, respuesta: str, origen="usuario") -> str:
        pregunta = self._validar(pregunta, 240)
        respuesta = self._validar(respuesta, 600)
        clave = self._clave_aprendizaje(pregunta)
        if not clave or pregunta.startswith("/"):
            raise MemoriaError("Escribe una pregunta válida, sin comandos")
        if origen not in {"usuario","respuesta_aprobada"}:raise MemoriaError("Origen de aprendizaje no autorizado")
        fecha = datetime.now(timezone.utc).isoformat()
        with self._bloqueo():
            datos,original = self._datos(snapshot=True)
            lista = datos.setdefault("aprendizajes", [])
            coincidencias=[item for item in lista if clave==self._clave_aprendizaje(item["pregunta"]) or clave in {self._clave_aprendizaje(v) for v in item.get("variantes",[])}]
            if len(coincidencias)>1:raise MemoriaError("Aprendizaje ambiguo; no se modificó nada.")
            for item in coincidencias:
                if item:
                    estado=self._actualizar_item(item,respuesta,fecha,origen)
                    if estado=="corregido":self._guardar(datos,original)
                    return estado
            if len(lista) >= 300:
                raise MemoriaError("Memoria llena; conservé los aprendizajes")
            lista.append({"pregunta": pregunta, "respuesta": respuesta, "fecha": fecha, "historial": [], "origen":origen, "variantes":[], "usos":0})
            self._guardar(datos,original)
            return "guardado"

    def consultar(self, pregunta):
        clave = self._clave_aprendizaje(pregunta)
        if not clave:
            return None
        lista=self._datos().get("aprendizajes", [])
        exactos=[item for item in lista if self._clave_aprendizaje(item["pregunta"])==clave]
        propietarios=[item for item in lista if clave in {self._clave_aprendizaje(t) for t in [item["pregunta"]]+item.get("variantes",[])}]
        return exactos[0] if len(exactos)==len(propietarios)==1 else None

    @classmethod
    def _forma(cls,texto):
        """Quita únicamente fórmulas iniciales equivalentes; conserva negaciones y cifras."""
        clave=cls._clave_aprendizaje(texto)
        for prefijo in ("por favor dime ","me puedes decir ","puedes decirme ","dime ","cuál es ","cuáles son ","cual es ","cuales son "):
            if clave.startswith(prefijo):
                return clave[len(prefijo):]
        return clave

    def agregar_variante(self,pregunta,variante):
        pregunta=self._validar(pregunta,240)
        variante=self._validar(variante,240)
        clave=self._clave_aprendizaje(variante)
        if not clave or variante.startswith("/"):raise MemoriaError("Variante inválida")
        with self._bloqueo():
            datos,original=self._datos(snapshot=True)
            lista=datos.get("aprendizajes",[])
            principal=self._clave_aprendizaje(pregunta)
            raiz=[a for a in lista if self._clave_aprendizaje(a["pregunta"])==principal]
            propietarios_raiz=[a for a in lista if principal in {self._clave_aprendizaje(v) for v in [a["pregunta"]]+a.get("variantes",[])}]
            if not principal or len(raiz)!=1 or len(propietarios_raiz)!=1:
                raise MemoriaError("Indica la pregunta original exacta de un aprendizaje.")
            item=raiz[0]
            propietarios=[a for a in lista if clave in {self._clave_aprendizaje(v) for v in [a["pregunta"]]+a.get("variantes",[])}]
            if any(a is not item for a in propietarios):
                raise MemoriaError("Esa variante pertenece a otro aprendizaje; no la sobrescribí.")
            if propietarios:return "ya existe"
            variantes=item.setdefault("variantes",[])
            if len(variantes)>=12:raise MemoriaError("Límite de variantes; conservé las anteriores.")
            variantes.append(variante)
            self._guardar(datos,original)
        return "guardada"

    def recuperar(self,pregunta,contar=False):
        clave=self._clave_aprendizaje(pregunta)
        if not clave or len(pregunta)>240:return None
        def elegir(datos):
            lista=datos.get("aprendizajes",[])
            exactos=[a for a in lista if self._clave_aprendizaje(a["pregunta"])==clave]
            alias=[a for a in lista if clave in {self._clave_aprendizaje(v) for v in a.get("variantes",[])}]
            propietarios={id(a) for a in exactos+alias}
            if len(propietarios)>1:return None
            if len(exactos)==1:return exactos[0],"exacta"
            if len(alias)==1:return alias[0],"variante autorizada"
            forma=self._forma(pregunta)
            if len(forma.split())<2:return None
            formas=[a for a in lista if forma in {self._forma(t) for t in [a["pregunta"]]+a.get("variantes",[])}]
            if len(formas)==1:return formas[0],"formulación equivalente"
            return None
        previo=elegir(self._datos())
        if not contar or previo is None:return previo
        if not all(memory_safe(previo[0][k],proteger_secretos) for k in ("pregunta","respuesta")):return previo
        try:
            with self._bloqueo():
                datos,original=self._datos(snapshot=True)
                hallazgo=elegir(datos)
                if hallazgo:
                    item,modo=hallazgo
                    if not all(memory_safe(item[k],proteger_secretos) for k in ("pregunta","respuesta")):return hallazgo
                    item["usos"]=min(1000000,item.get("usos",0)+1)
                    try:self._guardar(datos,original)
                    except (MemoriaError,OSError):
                        # Re-read a validated snapshot; do not claim a
                        # counter or current value that could not be saved.
                        h=elegir(self._datos())
                        return (h[0],h[1]+"; lectura local, contador no confirmado") if h else None
                return hallazgo
        except MemoriaOcupada:
            # Lock was fully checked, but another writer is active.
            # Re-read and validate; any corrupt/changed path still fails.
            h=elegir(self._datos())
            return (h[0],h[1]+"; instantánea validada mientras se actualiza, sin contar esta consulta") if h else None

    def resumen_aprendizaje(self):
        lista=self._datos().get("aprendizajes",[])
        return (f"Aprendizajes locales: {len(lista)}\n"
                f"Correcciones conservadas: {sum(len(a['historial']) for a in lista)}\n"
                f"Variantes autorizadas: {sum(len(a.get('variantes',[])) for a in lista)}\n"
                f"Recuperaciones registradas: {sum(a.get('usos',0) for a in lista)}\n"
                "Origen: enseñanzas y respuestas aprobadas por ti, no hechos verificados externamente.")

    def contar_aprendizajes(self):
        return len(self._datos().get("aprendizajes", []))

    def buscar(self, consulta):
        comunes=set("que de la el los las un una y en para por con a es me mi mis tu tus sobre recuerdo recuerdos memoria busca buscar dime recuerdas sabes se lo te del al".split())
        palabras = set(self._clave(consulta).split())-comunes
        if not palabras:
            raise MemoriaError("Usa /buscar_recuerdo palabras")
        datos = self._datos()
        candidatos = [f"{i}. {t}" for i, t in enumerate(datos.get("recuerdos", []), 1)]
        candidatos += [f"Enseñado: {a['pregunta']} — {a['respuesta']}"
                       for a in datos.get("aprendizajes", [])]
        filas = []
        for i, texto in enumerate(candidatos):
            contenido = texto.split(". ", 1)[-1] if i < len(datos.get("recuerdos", [])) else texto
            tokens = set(self._clave(contenido).split())
            coincidencias=tokens & palabras
            if coincidencias:
                puntos=sum(len(p) for p in coincidencias)
                filas.append((-len(coincidencias), -puntos, i, memory_display(texto,proteger_secretos)))
        return [t for _, _, _, t in sorted(filas)[:8]]


class DocumentoActual:
    def __init__(self, ruta: Path):
        self.ruta = ruta

    def guardar(self, nombre: str, texto: str) -> None:
        if not texto.strip() or len(texto) > MAX_DOCUMENTO_CHARS + 100:
            raise MemoriaError("No puedo conservar este documento")
        _guardar_privado(self.ruta, {
            "version": 1,
            "nombre": Path(nombre).name[:120],
            "texto": texto,
            "guardado_utc": datetime.now(timezone.utc).isoformat(),
        })

    def cargar(self) -> dict | None:
        datos = _leer_privado(self.ruta, 256 * 1024)
        if datos is None:
            return None
        if not isinstance(datos.get("nombre"), str) or not isinstance(datos.get("texto"), str):
            raise MemoriaError("El último documento está dañado; no lo sobrescribí")
        return datos

    def olvidar(self) -> bool:
        existia = self.ruta.exists()
        self.ruta.unlink(missing_ok=True)
        return existia


class PreferenciaVoz:
    def __init__(self, ruta: Path):
        self.ruta = ruta

    def activa(self) -> bool:
        datos = _leer_privado(self.ruta, 1024) or {}
        return datos.get("responder_audios_con_voz") is True

    def establecer(self, activa: bool) -> None:
        _guardar_privado(self.ruta, {"responder_audios_con_voz": bool(activa)})


def _normalizar(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", texto.casefold())
    return "".join(c for c in texto if not unicodedata.combining(c))


def seleccionar_documento(texto: str, pregunta: str, limite: int = MAX_CONTEXTO_DOCUMENTO) -> str:
    """Devuelve fragmentos trazables; nunca dice haber leído lo que no seleccionó."""
    if len(texto) <= limite:
        if "[documento recortado" in texto or "[Lectura parcial:" in texto:
            return "LECTURA PARCIAL: el texto original no se extrajo entero.\n\n" + texto
        return texto
    bloques = []
    paginas = []
    pagina_actual = None
    for parrafo in re.split(r"\n\s*\n", texto):
        parrafo = parrafo.strip()
        marcador = re.search(r"\[Página (\d+)\]", parrafo)
        if marcador:
            pagina_actual = int(marcador.group(1))
        while len(parrafo) > 1800:
            corte = parrafo.rfind(" ", 900, 1800)
            corte = corte if corte > 0 else 1800
            bloques.append(parrafo[:corte].strip())
            paginas.append(pagina_actual)
            parrafo = parrafo[corte:].strip()
        if parrafo:
            bloques.append(parrafo)
            paginas.append(pagina_actual)
    if not bloques:
        return texto[:limite]

    palabras = {
        palabra for palabra in re.findall(r"[a-z0-9]{4,}", _normalizar(pregunta))
        if palabra not in {
            "este", "esta", "documento", "archivo", "pagina", "texto", "resume",
            "resumen", "sobre", "para", "donde", "cuales", "quiero", "tiene",
        }
    }
    pagina_pedida = re.search(r"p[aá]gina\s+(\d+)", pregunta, flags=re.IGNORECASE)
    if pagina_pedida or palabras:
        numero_pagina = int(pagina_pedida.group(1)) if pagina_pedida else None
        orden = sorted(
            range(len(bloques)),
            key=lambda i: (
                -(1000 if numero_pagina is not None and paginas[i] == numero_pagina else 0)
                -sum(_normalizar(bloques[i]).count(p) for p in palabras), i
            ),
        )
    else:
        # Un resumen toma principio, centro y final; no presenta el comienzo
        # como si fuera el documento completo.
        orden = list(dict.fromkeys(
            list(range(min(3, len(bloques))))
            + [len(bloques) // 2, max(0, len(bloques) - 2), len(bloques) - 1]
            + list(range(len(bloques)))
        ))
    elegidos = []
    usados = 0
    for i in orden:
        bloque = bloques[i]
        if usados + len(bloque) + 80 > limite:
            continue
        elegidos.append(i)
        usados += len(bloque) + 80
    elegidos.sort()
    contenido = "\n\n".join(f"[Fragmento {i + 1}/{len(bloques)}]\n{bloques[i]}" for i in elegidos)
    return (
        f"LECTURA PARCIAL: {len(elegidos)} de {len(bloques)} fragmentos. "
        "Si la respuesta no aparece aquí, dilo y pide una pregunta más concreta.\n\n"
        + contenido
    )

class FotosPrivadas:
    """Archivo de referencias fotográficas, separado del repositorio y de la IA."""
    def __init__(self, ruta: Path):
        self.ruta = ruta

    def _archivos(self):
        if self.ruta.is_symlink():
            raise MemoriaError("La carpeta de fotos no puede ser un enlace.")
        if not self.ruta.exists():
            return []
        return [p for p in self.ruta.iterdir()
                if re.fullmatch(r"[a-f0-9]{64}\.(?:jpg|png|webp)",p.name)
                and p.is_file() and not p.is_symlink()]

    def cantidad(self):
        return len(self._archivos())

    def guardar(self, datos: bytes):
        import hashlib
        if not isinstance(datos, bytes) or not datos or len(datos)>12*1024*1024:
            raise MemoriaError("Foto vacía o superior a 12 MB.")
        if datos.startswith(b"\xff\xd8\xff"):
            ext="jpg"
        elif datos.startswith(b"\x89PNG\r\n\x1a\n"):
            ext="png"
        elif len(datos)>=12 and datos[:4]==b"RIFF" and datos[8:12]==b"WEBP":
            ext="webp"
        else:
            raise MemoriaError("Formato de imagen no admitido.")
        import fcntl
        self._archivos()
        self.ruta.mkdir(mode=0o700,parents=True,exist_ok=True)
        self.ruta.chmod(0o700)
        destino=self.ruta/(hashlib.sha256(datos).hexdigest()+"."+ext)
        lockpath=self.ruta/".guardar.lock"
        fd=os.open(lockpath,os.O_CREAT|os.O_RDWR|getattr(os,"O_NOFOLLOW",0),0o600)
        with os.fdopen(fd,"a+b") as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            archivos=self._archivos()
            if destino.is_symlink() or (destino.exists() and not destino.is_file()):
                raise MemoriaError("Destino de imagen no seguro.")
            if destino in archivos:
                return False
            if len(archivos)>=20 or sum(p.stat().st_size for p in archivos)+len(datos)>64*1024*1024:
                raise MemoriaError("Archivo de fotos lleno. No se eliminó ninguna foto.")
            temporal=None
            try:
                with tempfile.NamedTemporaryFile(dir=self.ruta,delete=False) as f:
                    temporal=Path(f.name);os.chmod(temporal,0o600)
                    f.write(datos);f.flush();os.fsync(f.fileno())
                # Termux/Android puede no ofrecer os.link; el bloqueo evita
                # carreras entre escritores y replace publica la foto completa.
                os.replace(temporal,destino)
                return True
            finally:
                if temporal is not None:
                    temporal.unlink(missing_ok=True)
