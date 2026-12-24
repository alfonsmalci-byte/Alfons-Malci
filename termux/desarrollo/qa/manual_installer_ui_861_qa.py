"""QA-only one-run Spanish UI for a trusted manual installer.
Not a release, does not fetch or install Luna itself. Real callbacks need
the original motor, verified lifecycle and honest result inspection.
Raw fixture diagnostics stay in private logs; no upload or secret output.
"""
from __future__ import annotations
import contextlib,os,stat,sys,tempfile,traceback
from pathlib import Path
LOGDIR=".luna_instalador_logs_qa"

def private_logs(home):
    home=Path(home).resolve(strict=True)
    s=home.stat()
    if not stat.S_ISDIR(s.st_mode) or s.st_uid!=os.getuid():raise RuntimeError("HOME no verificable")
    target=home/LOGDIR
    try:target.mkdir(mode=0o700)
    except FileExistsError:pass
    s=target.lstat()
    if not stat.S_ISDIR(s.st_mode) or stat.S_IMODE(s.st_mode)!=0o700 or s.st_uid!=os.getuid():raise RuntimeError("registro privado no verificable")
    return target

@contextlib.contextmanager
def local_log(directory,stage):
    fd,name=tempfile.mkstemp(prefix=stage+"-",suffix=".log",dir=directory)
    path=Path(name)
    # Capture Python + subprocess output through OS fds. No pipe deadlock.
    # Single-threaded manual installer only; not a Telegram worker.
    saved=[]
    sys.stdout.flush();sys.stderr.flush()
    try:
        for i in (1,2):
            saved.append((i,os.dup(i)));os.dup2(fd,i)
        yield path
    finally:
        try:sys.stdout.flush();sys.stderr.flush();os.fsync(fd)
        finally:
            for i,old in saved:
                os.dup2(old,i);os.close(old)
            os.close(fd)

def run(home,inspect,preflight,install,recover,*,ask=input,screen=None,confirmation_note=''):
    """inspect() -> 'old', 'new', 'pending' or 'unknown'.
    'old'/'new' may be returned ONLY when exact code/seal and intended
    service state verified, no pending journals. A result string alone
    from install() never grants success; inspect independently.
    """
    screen=screen or sys.stdout
    def say(s):
        print(s,file=screen,flush=True)
    logs=private_logs(home)
    def stage(name,fn):
        with local_log(logs,name) as path:
            try:result=fn()
            except (Exception,KeyboardInterrupt) as e:
                # The printable message may contain private paths or key
                # details; save only the error class here. Callback's
                # actual diagnostics remain local in stdout/stderr.
                print("Resultado no confirmado:",type(e).__name__,file=sys.stderr,flush=True)
                for frame in traceback.extract_tb(e.__traceback__):
                    print(Path(frame.filename).name,frame.lineno,frame.name,file=sys.stderr,flush=True)
                return False,None,path
            return True,result,path
    def check():
        try:
            s=inspect()
            return s if s in {"old","new","pending","unknown"} else "unknown"
        except Exception:return "unknown"
    def confirm(word):
        try:return ask("").strip()==word
        except (EOFError,KeyboardInterrupt):return False
    def show_end(state,path):
        if state=="new":
            say("Actualización verificada. Abre Telegram y comprueba /version una sola vez.")
            return "installed"
        if state=="old":
            say("No se instaló la actualización. La versión anterior está comprobada.")
            say("Registro local: "+path.name)
            return "restored"
        say("La instalación no está confirmada. Conserva los archivos; vuelve a ejecutar este mismo instalador para revisar la recuperación.")
        say("Registro local: "+path.name)
        return "pending"
    state=check()
    if state=="pending":
        say("Hay una recuperación pendiente. Escribe RECUPERAR para comprobarla; cualquier otra respuesta cancela.")
        if not confirm("RECUPERAR"):
            say("Cancelado. La recuperación sigue pendiente, no se cambió nada.")
            return "cancelled_recovery"
        say("Recuperando Luna. No cierres Termux.")
        ok,result,path=stage("recuperacion",recover)
        state=check()
        if state=="new" and (not ok or result!="new"):
            say("La versión nueva aparece comprobada, pero hubo un error al finalizar. Revisa el registro local: "+path.name)
            return "committed_with_error"
        return show_end(state,path)
    if state=="new":
        say("Esta actualización ya está comprobada. No se instalará otra vez.")
        return "already_installed"
    if state!="old":
        say("No se pudo comprobar la versión y los servicios. No se modificó Luna.")
        return "blocked"
    say("Comprobando una copia de Luna. Todavía no se modifica tu instalación.")
    ok,result,path=stage("comprobacion",preflight)
    if not ok or result is not True or check()!="old":
        say("No se superó la comprobación. No se inició la instalación.")
        say("Registro local: "+path.name)
        return "preflight_failed"
    if confirmation_note:say(confirmation_note)
    say("Comprobación correcta. Escribe INSTALAR para continuar; cualquier otra respuesta cancela.")
    if not confirm("INSTALAR"):
        say("Cancelado. No se modificó Luna.")
        return "cancelled"
    # Recheck after the person had time to answer. Actual installer repeats
    # original pinned guard and package QA under the channel lock.
    if check()!="old":
        say("El estado cambió mientras esperábamos. No se inició la instalación.")
        return "blocked"
    say("Instalando y verificando Luna. No cierres Termux.")
    ok,result,path=stage("instalacion",install)
    state=check()
    if state=="new" and (not ok or result!="new"):
        # A committed update might have completed before an unrelated error;
        # do not announce it as normal successful installation from this run.
        say("La versión nueva aparece comprobada, pero hubo un error al finalizar. Revisa el registro local: "+path.name)
        return "committed_with_error"
    return show_end(state,path)
