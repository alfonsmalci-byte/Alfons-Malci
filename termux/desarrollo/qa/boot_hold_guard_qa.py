"""QA only: reproduce and guard one *published* legacy boot script.
The function returns bytes, never touches any boot script. The real
Termux:Boot companion and all other boot scripts are not verified.
"""
import hashlib
ORIGINAL_SHA="e090c492ad4f80113a18d70bb0b52e5d02f712adc2fb8ea63239d95971298611"
ANCHOR=b'rm -f "$SVDIR/luna-telegram/down"\nsv up luna-telegram\n'
REPLACEMENT=b'''# Preserve a durable hold while either update transaction needs recovery.
if [ -e "$HOME/luna/.luna_manual_lifecycle_qa.json" ] || [ -L "$HOME/luna/.luna_manual_lifecycle_qa.json" ] || [ -e "$HOME/luna/.luna_transaccion_actualizacion.json" ] || [ -L "$HOME/luna/.luna_transaccion_actualizacion.json" ]; then
  :
else
  rm -f "$SVDIR/luna-telegram/down"
  sv up luna-telegram
fi
'''
def guarded(original):
    if hashlib.sha256(original).hexdigest()!=ORIGINAL_SHA or original.count(ANCHOR)!=1:
        raise RuntimeError("script de arranque distinto; no se cambia")
    return original.replace(ANCHOR,REPLACEMENT)
