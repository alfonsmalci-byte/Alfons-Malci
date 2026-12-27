    # Optional one-turn typed continuation. Separate file keeps receipt schema
    # v2 readable by the previous version and never contains message bodies.
    def _context_key(self):
        return (self.d["bot"],self.d["epoca"],self.offset,self.d["incidencias"],self.d["fecha"])

    def _context_clock(self):
        boot=reloj_presente()
        wall=time.time()
        if boot is None or boot<0 or wall<0:return None
        return [int(boot*1000),int(wall*1000)]

    @staticmethod
    def _context_fact(fact):
        if not isinstance(fact,(tuple,list)) or not all(type(v) is str for v in fact):
            return None
        def num(v):
            return re.fullmatch(r"[0-9][0-9., ]{0,31}",v) is not None
        if (len(fact)==3 and fact[0]=="speed" and re.fullmatch(r"[+]?[0-9]{1,12}(?:[.,][0-9]{1,6})?",fact[1]) and fact[2] in ("mph","km/h")):
            return tuple(fact)
        if (len(fact)==5 and fact[0]=="budget" and num(fact[1]) and
                re.fullmatch(r"[0-9]{1,9}",fact[2]) and fact[3] in
                ("unidades","productos","artículos","cajas","botellas","piezas","paquetes") and num(fact[4])):
            return tuple(fact)
        return None

    def olvidar_contexto_local(self):
        path=self.root/".luna_contexto_local_ack.json"
        try:
            raw=_read(path)
            if raw is not None and raw!=b"null":_atomic(path,b"null",raw)
            return True
        except (OSError,EntregaError):
            return False

    def tomar_contexto_local(self,owner,fecha):
        """Consume once before another reservation; fail closed on invalid state."""
        path=self.root/".luna_contexto_local_ack.json"
        try:
            raw=_read(path)
            if raw in (None,b"null"):return None
            # A context is unusable even if a later handler fails. Never
            # restore the previous context, or overwrite suspicious files.
            _atomic(path,b"null",raw)
            data=json.loads(raw,object_pairs_hook=_unique_pairs)
            if (not isinstance(data,dict) or set(data)!={"schema","key","owner","clock","fact","firma"}
                    or data["schema"]!=1 or type(data["schema"]) is not int
                    or data["key"]!=list(self._context_key()) or not isinstance(data["key"],list)
                    or not all(type(v) is int for v in data["key"])
                    or not isinstance(data["firma"],str) or not _firma(data["firma"]) or not _owner(owner)
                    or owner is None or type(data["owner"]) is not int or data["owner"]!=owner
                    or self.d["active"] is not None or not _fecha(fecha)
                    or not _fecha(self.d["fecha"]) or not 0<=fecha-self.d["fecha"]<=600):
                return None
            pending=[x for x in self.d["pendientes"] if x["id"]==self.offset-1]
            if pending and pending[0]["firma"]!=data["firma"]:return None
            c=data["clock"];now=self._context_clock()
            if (now is None or not isinstance(c,list) or len(c)!=2
                    or not all(type(v) is int and v>=0 for v in c)):return None
            db,dw=now[0]-c[0],now[1]-c[1]
            if not (0<=db<=600000 and 0<=dw<=600000 and abs(db-dw)<=10000):return None
            return self._context_fact(data["fact"])
        except (OSError,EntregaError,ValueError,TypeError,KeyError,OverflowError):
            return None

    def guardar_contexto_local(self,owner,uid,fecha,firma,fact):
        """Only called after the actual ACK and successful durable finalizer."""
        f=self._context_fact(fact);clock=self._context_clock()
        finalized=self.__dict__.pop("_context_finalized",None)
        if (finalized!=(uid,owner,self.d["epoca"]) or f is None or clock is None or not _owner(owner) or owner is None
                or type(self.d["bot"]) is not int or self.d["active"] is not None
                or self.offset!=uid+1 or self.d["cursor"]!=uid+1
                or not _fecha(fecha) or self.d["fecha"]!=fecha
                or not isinstance(firma,str) or not _firma(firma)
                or not any(p["id"]==uid and p["firma"]==firma for p in self.d["pendientes"])):return False
        path=self.root/".luna_contexto_local_ack.json"
        try:
            raw=_read(path)
            # Previous turn must have been consumed. If consumption was
            # blocked, do not overwrite it or publish a new contextual fact.
            if raw not in (None,b"null"):return False
            data={"schema":1,"key":list(self._context_key()),"owner":owner,"clock":clock,"fact":list(f),"firma":firma}
            _atomic(path,json.dumps(data,sort_keys=True,separators=(",",":")).encode(),raw)
            return True
        except (OSError,EntregaError,ValueError,TypeError,OverflowError):
            return False

