"""Copias locales de datos: SQLite online y restauración en carpeta aislada."""
import hashlib,json,os,sqlite3,tempfile,time,shutil
from contextlib import closing, ExitStack
import stat, fcntl, re
from pathlib import Path
from luna_reparacion_segura import BASES,ruta_segura
MAX_DB=8*1024*1024
MAX_JSON=2*1024*1024
JSONS=('memoria_privada.json','memoria_telegram.json','memoria_telegram_reserva.json','memoria_telegram_offset.json','estado_entrega_telegram.json','rendimiento_proveedores.json','estado_busquedas.json','recuerdos_luna.json')
# Ingresos resides in the owner's Termux home, not inside the code tree.
# The separate snapshot name never enters the existing auto-repair BASES list.
INCOME='ingresos-mercado.sqlite3'
INCOME_REL='.luna-ingresos/mercado.sqlite3'
INCOME_TABLES={
    'meta':('k','v'), 'jobs':('id','title','company','url','region','salary','publication','track','observed'),
    'receipts':('id',), 'notified':('id',),
    'results':('id','track','received','cost','minutes','note','created'),
}

def _income_enabled(root):
    # Only the existing canonical installation, not an arbitrary source checkout
    # or existing temporary verification directory, may inspect this store.
    home=Path.home().resolve()
    module=root/'luna_ingresos.py'
    return root==home/'luna' and module.is_file() and not module.is_symlink()

def _income_expected(root):
    if not _income_enabled(root):return False
    parent=Path.home().resolve()/'.luna-ingresos'
    if parent.exists() or parent.is_symlink():return True
    # A missing previously-backed-up store must not be reported as a successful
    # backup. Read only the same three recent private slots as the recovery audit.
    base=ruta_segura(root,'.luna_backups/automejora')
    return any((d/INCOME).exists() or (d/INCOME).is_symlink() or
               _recibo(d,INCOME).exists() or _recibo(d,INCOME).is_symlink()
               for d in sorted((d for d in base.glob('memoria-*') if d.is_dir() and not d.is_symlink()),reverse=True)[:3])

def _income_schema(p):
    with closing(sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True,timeout=.2)) as db:
        # Fixed names only; inspect stored schema without running owner queries.
        names={row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT GLOB 'sqlite_*'")}
        if names!=set(INCOME_TABLES):raise ValueError('esquema de Ingresos incompatible')
        for table,expected in INCOME_TABLES.items():
            present=db.execute("SELECT type FROM sqlite_master WHERE name=?",(table,)).fetchone()
            if present!=('table',):raise ValueError('esquema de Ingresos incompleto')
            cols=tuple(row[1] for row in db.execute('PRAGMA table_info('+table+')'))
            if cols!=expected:raise ValueError('esquema de Ingresos incompatible')


def _limitado(p,maximo):
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as f:
        import stat
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):raise ValueError('no regular')
        data=f.read(maximo+1)
    if len(data)>maximo:raise ValueError('límite')
    return data

def _db_ok(p):
    if p.is_symlink() or p.stat().st_size>MAX_DB:raise ValueError('base fuera de límite')
    with closing(sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True,timeout=.2)) as db:
        fin=time.monotonic()+2
        db.set_progress_handler(lambda:int(time.monotonic()>fin),1000)
        if db.execute('PRAGMA quick_check(1)').fetchone()!=('ok',):raise ValueError('integridad SQLite')

def _renombrar_exclusivo(tmp,destino):
    # Linux/Android: publicar el temporal completo sin sustituir el destino.
    # Si el kernel/libc no admite RENAME_NOREPLACE, fallar cerrado; no usar
    # os.replace ni una comprobación exists() seguida de rename().
    import errno
    try:
        import ctypes
        rename=ctypes.CDLL(None,use_errno=True).renameat2
    except (AttributeError,ImportError,OSError) as exc:
        raise OSError(errno.ENOTSUP,'Publicación exclusiva no disponible') from exc
    rename.argtypes=(ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint)
    rename.restype=ctypes.c_int
    if rename(-100,os.fsencode(tmp),-100,os.fsencode(destino),1)==0:return True
    codigo=ctypes.get_errno()
    if codigo==errno.EEXIST:return False
    raise OSError(codigo,os.strerror(codigo))

def _enlazar(tmp,destino):
    import errno
    os.chmod(tmp,0o600)
    with open(tmp,'rb') as f:os.fsync(f.fileno())
    # No sustituir una copia existente, incluso si otra tarea concurre.
    enlace=getattr(os,'link',None)
    if enlace is not None:
        try:enlace(tmp,destino);return True
        except FileExistsError:return False
        except OSError as exc:
            if exc.errno not in (errno.ENOSYS,errno.ENOTSUP,errno.EPERM,errno.EACCES):raise
    return _renombrar_exclusivo(tmp,destino)

def verify_and_sync(root, parts, expected_sha, expected_size):
    if not parts or any(not p or p in ('.', '..') or '/' in p or '\x00' in p for p in parts):
        raise ValueError('Unsafe relative path')
    if expected_size < 0 or len(expected_sha) != 64:
        raise ValueError('Invalid expected snapshot identity')
    with ExitStack() as stack:
        def opened(path, flags, **kwargs):
            fd = os.open(path, flags, **kwargs)
            stack.callback(os.close, fd)
            return fd
        flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
        dirs = [opened(root, flags)]
        for p in parts[:-1]:
            dirs.append(opened(p, flags, dir_fd=dirs[-1]))
        fd = opened(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=dirs[-1])
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_size != expected_size:
            raise ValueError('Unexpected backup type or size')
        h = hashlib.sha256()
        left = expected_size
        while left:
            chunk = os.read(fd, min(left, 65536))
            if not chunk:
                raise ValueError('Truncated backup')
            h.update(chunk)
            left -= len(chunk)
        if os.read(fd, 1) or h.hexdigest() != expected_sha:
            raise ValueError('Snapshot identity mismatch')
        # Never turn an uncertain publication into success just because it exists.
        os.fsync(fd)
        for d in reversed(dirs):
            os.fsync(d)
        return True

def _lock(dest):
    return os.open(dest/'.luna_copia.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW|os.O_NONBLOCK,0o600)

def _json_validado(raw,n):
    if n=="memoria_telegram_reserva.json":
        import luna_historial_guard as guard
        try:guard.validate_reserve(raw)
        except guard.HistorialError as exc:raise ValueError("reserva de historial no comprobable") from exc
    elif n=="recuerdos_luna.json":
        from memoria_avanzada_luna import Recuerdos
        Recuerdos.validar(raw)
    else:json.loads(raw)

def _identity(p,n):
    raw=_limitado(p,MAX_JSON if n in JSONS else MAX_DB)
    if n in JSONS:_json_validado(raw,n)
    else:
        _db_ok(p)
        if n==INCOME:_income_schema(p)
    return {'size':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}

def _confirm(root,p,d):
    return verify_and_sync(root,p.relative_to(root).parts,d['sha256'],d['size'])

def _publicar(root,tmp,dst,d):
    _confirm(root,tmp,d)
    if not _enlazar(tmp,dst):raise FileExistsError('destino preservado')
    _confirm(root,dst,d)

def _recibo(dest,n):
    return dest/('.recibo-'+n+'.json')

def _read_receipt(root,dest,n):
    rec=_recibo(dest,n);raw=_limitado(rec,4096);d=json.loads(raw)
    limit=MAX_JSON if n in JSONS else MAX_DB
    if not (isinstance(d,dict) and set(d)=={'name','stage','size','sha256'} and d['name']==n
        and isinstance(d['stage'],str) and re.fullmatch(r'\.part-[a-zA-Z0-9_]{8,32}',d['stage'])
        and type(d['size']) is int and 0<=d['size']<=limit
        and isinstance(d['sha256'],str) and re.fullmatch(r'[0-9a-f]{64}',d['sha256'])):
        raise ValueError('recibo inválido')
    _confirm(root,rec,{'size':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
    return d

def _stage(src,dest,n,*,captured=None):
    # Bound accumulated temporary work after abrupt exits; preserve every orphan.
    if sum(1 for _ in dest.glob('.part-*'))>=2*len(JSONS+BASES+((INCOME,) if n==INCOME else ())):
        raise OSError('etapas pendientes de revisión')
    if shutil.disk_usage(dest).free<32*1024*1024:raise OSError('sin margen')
    fd,name=tempfile.mkstemp(prefix='.part-',dir=dest);os.close(fd);p=Path(name)
    try:
        if n in JSONS:
            raw=_limitado(src,MAX_JSON) if captured is None else captured;_json_validado(raw,n)
            with p.open('wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
        else:
            if src.is_symlink() or not src.is_file() or src.stat().st_size>MAX_DB:raise ValueError('base fuera de límite')
            if n==INCOME:
                for suffix in ('-wal','-shm','-journal'):
                    side=src.with_name(src.name+suffix)
                    if side.is_symlink() or (side.exists() and
                       (not side.is_file() or side.stat().st_size>4*MAX_DB)):
                        raise ValueError('archivo auxiliar de Ingresos no seguro')
            fin=time.monotonic()+5
            def progreso(status,restantes,total):
                if time.monotonic()>fin or total*page_size>MAX_DB:raise TimeoutError('límite de copia')
            with closing(sqlite3.connect(src.resolve().as_uri()+'?mode=ro',uri=True,timeout=.2)) as db:
                page_size=db.execute('PRAGMA page_size').fetchone()[0]
                if db.execute('PRAGMA page_count').fetchone()[0]*page_size>MAX_DB:raise ValueError('límite')
                with closing(sqlite3.connect(p)) as backup:db.backup(backup,pages=32,progress=progreso,sleep=.05)
        return p
    except BaseException:
        p.unlink(missing_ok=True)
        raise

def _conservar(root,src,dest,n,*,captured=None):
    dst=dest/n;rec=_recibo(dest,n)
    if rec.exists() or rec.is_symlink():
        d=_read_receipt(root,dest,n)
        if captured is not None and (d['size']!=len(captured) or d['sha256']!=hashlib.sha256(captured).hexdigest()):
            raise ValueError('etapa de entrega de otra generación; conservada')
    else:
        if dst.exists() or dst.is_symlink():return False # Do not backfill trust for historical copies.
        tmp=_stage(src,dest,n,captured=captured);receipt_tmp=None
        try:
            d={'name':n,'stage':tmp.name,**_identity(tmp,n)}
            _confirm(root,tmp,d)
            raw=json.dumps(d,sort_keys=True,separators=(',',':')).encode()
            with tempfile.NamedTemporaryFile(prefix='.recibo-etapa-',dir=dest,delete=False) as f:
                receipt_tmp=Path(f.name);f.write(raw);f.flush();os.fsync(f.fileno())
            _publicar(root,receipt_tmp,rec,{'size':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
        finally:
            if receipt_tmp is not None:receipt_tmp.unlink(missing_ok=True)
            if not rec.exists() and not rec.is_symlink():tmp.unlink(missing_ok=True)
    stage=dest/d['stage']
    if dst.exists() or dst.is_symlink():_confirm(root,dst,d)
    else:_publicar(root,stage,dst,d)
    if stage.exists() and not stage.is_symlink() and stage.stat().st_ino==dst.stat().st_ino and stage.stat().st_dev==dst.stat().st_dev:
        stage.unlink()
    return True

HISTORY=("memoria_telegram.json","memoria_telegram_reserva.json")

def _history_slots(root):
    base=ruta_segura(root,'.luna_backups/automejora')
    return sorted((d for d in base.glob('memoria-*') if d.is_dir() and not d.is_symlink()),reverse=True)[:3]

def _history_expected(root,dirs):
    locations=(root,*dirs)
    if any(os.path.lexists(d/HISTORY[1]) for d in locations):return HISTORY
    return HISTORY[:1] if any(os.path.lexists(d/HISTORY[0]) for d in locations) else ()

def _history_snapshot(root,folder,names,receipts):
    """Confirm a synchronized generation, not merely two valid JSON files.
    The guard intentionally permits pending/rolling recovery separately;
    those are not falsely reported here as a synchronized daily copy."""
    import luna_historial_guard as guard
    raw={}
    for n in names:
        limit=guard.LIMIT if n==HISTORY[0] else guard.RESERVE_LIMIT
        data=guard.read(folder/n,limit=limit,private=True)
        if data is None:raise ValueError("historial incompleto")
        if receipts:
            r=_read_receipt(root,folder,n)
            _confirm(root,folder/n,r)
            if len(data)!=r["size"] or hashlib.sha256(data).hexdigest()!=r["sha256"]:
                raise ValueError("huella de copia de historial cambiada")
        raw[n]=data
    guard.parse(raw[HISTORY[0]])
    if len(names)==2:
        _,current,data,_=guard.validate_reserve(raw[HISTORY[1]])
        # Same invariant as evidence_rows/inspect: current digest and the
        # exact authenticated reserve payload must match the saved primary.
        if current!=hashlib.sha256(raw[HISTORY[0]]).hexdigest() or data!=raw[HISTORY[0]]:
            raise ValueError("generación de historial no sincronizada; copias conservadas")
    return raw

def _daily_history(root,dest,write):
    import luna_historial_guard as guard
    names=_history_expected(root,(dest,*_history_slots(root)))
    if not names:return 0,0
    try:
        if write:
            with guard.lock(root/HISTORY[0]):
                names=_history_expected(root,(dest,*_history_slots(root)))
                _history_snapshot(root,root,names,False)
                for n in names:
                    if not _conservar(root,ruta_segura(root,n),dest,n):
                        raise ValueError("copia previa no confirmada")
                _history_snapshot(root,dest,names,True)
        else:
            _history_snapshot(root,dest,names,True)
        return len(names),0
    except (OSError,ValueError,guard.HistorialError):
        return 0,len(names)

DELIVERY=("memoria_telegram_offset.json","estado_entrega_telegram.json")

def _delivery_expected(root,dirs):
    return tuple(n for n in DELIVERY if any(
        os.path.lexists(d/n) or os.path.lexists(_recibo(d,n))
        for d in (root,*dirs)))

def _delivery_snapshot(root,folder,names,receipts):
    """Read an idle, coherent receipt/cursor generation without modifying it.
    This is archive evidence, not permission to restore or acknowledge Telegram."""
    import luna_entrega_telegram as delivery
    try:
        # Receipt first and again last: ordinary consumer writes advance cursor,
        # pending state or epoch. Never splice independently re-read generations.
        ordered=tuple(reversed(names))
        raw={}
        for n in ordered:
            data=delivery._read(folder/n)
            if data is None:raise ValueError("entrega incompleta")
            if receipts:
                r=_read_receipt(root,folder,n)
                _confirm(root,folder/n,r)
                if len(data)!=r["size"] or hashlib.sha256(data).hexdigest()!=r["sha256"]:
                    raise ValueError("huella de copia de entrega cambiada")
            raw[n]=data
        for n in ordered:
            if delivery._read(folder/n)!=raw[n]:
                raise ValueError("generación de entrega cambió")
        offset=delivery._offset(raw.get(DELIVERY[0]))
        if DELIVERY[1] in raw:
            d=json.loads(raw[DELIVERY[1]],object_pairs_hook=delivery._unique_pairs)
            d=delivery._migrate(d) if isinstance(d,dict) and d.get("schema")==1 else delivery._validate(d)
            if d["active"] is not None or d["reiniciando"] is not None or d["cursor"]!=offset:
                raise ValueError("generación de entrega no sincronizada; copias conservadas")
        elif offset is None:
            raise ValueError("cursor ausente")
        return raw
    except (delivery.EntregaError,TypeError,KeyError,UnicodeError) as exc:
        raise ValueError("entrega no comprobable") from exc

def _daily_delivery(root,dest,write):
    names=_delivery_expected(root,(dest,*_history_slots(root)))
    if not names:return 0,0
    try:
        # An already complete generation remains immutable, even when the
        # active receipt has advanced. Resume partial publication only from
        # the same captured bytes as the existing authenticated receipt.
        if write:
            try:
                _delivery_snapshot(root,dest,names,True)
                return len(names),0
            except (OSError,ValueError):
                pass
            raw=_delivery_snapshot(root,root,names,False)
            # Check every existing stage before publishing any missing member.
            # No re-sealing of historical unauthenticated files and no mixing
            # partial daily snapshots with a newer live generation.
            for n in names:
                dst=dest/n;rec=_recibo(dest,n)
                if os.path.lexists(rec):
                    r=_read_receipt(root,dest,n)
                    if r["size"]!=len(raw[n]) or r["sha256"]!=hashlib.sha256(raw[n]).hexdigest():
                        raise ValueError("etapa de entrega de otra generación")
                    _confirm(root,dst if os.path.lexists(dst) else dest/r["stage"],r)
                elif os.path.lexists(dst):
                    raise ValueError("copia previa no confirmada")
            for n in names:
                if not _conservar(root,ruta_segura(root,n),dest,n,captured=raw[n]):
                    raise ValueError("copia previa no confirmada")
        _delivery_snapshot(root,dest,names,True)
        return len(names),0
    except (OSError,ValueError):
        return 0,len(names)

def _daily(raiz,destino,write):
    root=Path(raiz).resolve();dest=Path(destino)
    state={'confirmadas':0,'pendientes':0};fd=None
    try:
        dest=ruta_segura(root,str(dest.relative_to(root)))
        if write:
            dest.chmod(0o700)
            fd=_lock(dest)
            if not stat.S_ISREG(os.fstat(fd).st_mode):raise ValueError('lock no regular')
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        names=JSONS+BASES+((INCOME,) if _income_expected(root) else ())
        done,pending=_daily_history(root,dest,write)
        state['confirmadas']+=done;state['pendientes']+=pending
        done,pending=_daily_delivery(root,dest,write)
        state['confirmadas']+=done;state['pendientes']+=pending
        for n in names:
            if n in HISTORY or n in DELIVERY:continue
            try:
                src=(ruta_segura(Path.home().resolve(),INCOME_REL) if n==INCOME else ruta_segura(root,n))
                if not src.is_file():
                    if n==INCOME:state['pendientes']+=1
                    continue
                if write:ok=_conservar(root,src,dest,n)
                else:
                    d=_read_receipt(root,dest,n);ok=_confirm(root,dest/n,d)
                state['confirmadas' if ok else 'pendientes']+=1
            except (OSError,ValueError,sqlite3.DatabaseError):state['pendientes']+=1
    except (OSError,ValueError):state['pendientes']+=1
    finally:
        if fd is not None:os.close(fd)
    return state

def guardar_diario(raiz,destino):
    return _daily(raiz,destino,True)

def comprobar_diario(raiz,destino):
    return _daily(raiz,destino,False)


def ensayar(raiz):
    """Reabre copias reales ya existentes; restaura sólo en temporal privado, nunca sobre datos activos."""
    raiz=Path(raiz).resolve();include_income=_income_expected(raiz)
    names=JSONS+BASES+((INCOME,) if include_income else ())
    dirs=_history_slots(raiz)
    buenos=0;errores=0;vistos=set()
    history_names=_history_expected(raiz,dirs)
    with tempfile.TemporaryDirectory(prefix='luna-restauracion-qa-') as t:
        if history_names:
            import luna_historial_guard as guard
            # One generation from the newest history-bearing slot. Never
            # silently combine files from different days or hide a bad slot
            # by replacing it with an older one. Legacy primary-only slots
            # remain readable when no reserve is expected.
            chosen=next((d for d in dirs if any(os.path.lexists(d/n) for n in history_names)),None)
            if chosen is not None:
                present={n for n in history_names if os.path.lexists(chosen/n)}
                vistos.update(present)
                try:
                    has_receipts=len(history_names)==2 or any(os.path.lexists(_recibo(chosen,n)) for n in history_names)
                    raw=_history_snapshot(raiz,chosen,history_names,has_receipts)
                    isolated=Path(t)
                    for n,data in raw.items():
                        q=isolated/n;q.write_bytes(data);q.chmod(0o600)
                    if _history_snapshot(raiz,isolated,history_names,False)!=raw:
                        raise ValueError("copia aislada no comprobable")
                    buenos+=len(history_names)
                except (OSError,ValueError,guard.HistorialError):
                    errores+=len(present)
        delivery_names=_delivery_expected(raiz,dirs)
        if delivery_names:
            chosen=next((d for d in dirs if any(os.path.lexists(d/n) or
                os.path.lexists(_recibo(d,n)) for n in delivery_names)),None)
            if chosen is not None:
                present={n for n in delivery_names if os.path.lexists(chosen/n)}
                vistos.update(present)
                try:
                    raw=_delivery_snapshot(raiz,chosen,delivery_names,True)
                    isolated=Path(t)
                    for n,data in raw.items():
                        q=isolated/n;q.write_bytes(data);q.chmod(0o600)
                    if _delivery_snapshot(raiz,isolated,delivery_names,False)!=raw:
                        raise ValueError("entrega aislada no comprobable")
                    buenos+=len(delivery_names)
                except (OSError,ValueError):
                    errores+=len(present)
        for d in dirs:
            for nombre in names:
                if nombre in HISTORY or nombre in DELIVERY or nombre in vistos:continue
                p=d/nombre
                if p.is_symlink() or not p.is_file():continue
                vistos.add(nombre)
                try:
                    if nombre==INCOME:
                        receipt=_read_receipt(raiz,d,INCOME)
                        _confirm(raiz,p,receipt)
                    raw=_limitado(p,MAX_JSON if nombre in JSONS else MAX_DB)
                    if nombre==INCOME and (len(raw)!=receipt['size'] or hashlib.sha256(raw).hexdigest()!=receipt['sha256']):
                        raise ValueError('huella de Ingresos cambiada')
                    q=Path(t)/nombre;q.write_bytes(raw);q.chmod(0o600)
                    if hashlib.sha256(raw).digest()!=hashlib.sha256(q.read_bytes()).digest():raise ValueError('huella')
                    if nombre in JSONS:_json_validado(q.read_bytes(),nombre)
                    else:
                        _db_ok(q)
                        if nombre==INCOME:_income_schema(q)
                    buenos+=1
                except (OSError,ValueError,sqlite3.DatabaseError):errores+=1
    esperados={n for n in JSONS+BASES if (raiz/n).is_file() and not (raiz/n).is_symlink()}
    esperados.update(history_names)
    esperados.update(delivery_names)
    if include_income:esperados.add(INCOME)
    return buenos,errores,len(esperados-vistos)
