"""Owner-local plan for known historical boot hook; no writes or execution.

Only exact published template and its exact previously guarded derivative.
The final installer must authenticate old hooks/wrappers, close admission and
preserve old bytes before exchanging any boot path. Unknown hooks HOLD.
"""
import hashlib
ORIGINAL_SHA="e090c492ad4f80113a18d70bb0b52e5d02f712adc2fb8ea63239d95971298611"
ANCHOR=b'rm -f "$SVDIR/luna-telegram/down"\nsv up luna-telegram\n'
OLD_REPLACEMENT=b'''# Preserve a durable hold while either update transaction needs recovery.
if [ -e "$HOME/luna/.luna_manual_lifecycle_qa.json" ] || [ -L "$HOME/luna/.luna_manual_lifecycle_qa.json" ] || [ -e "$HOME/luna/.luna_transaccion_actualizacion.json" ] || [ -L "$HOME/luna/.luna_transaccion_actualizacion.json" ]; then
  :
else
  rm -f "$SVDIR/luna-telegram/down"
  sv up luna-telegram
fi
'''
REPLACEMENT=b'''# The owner controls persistent runit enablement. Never remove down or
# force a consumer up here: the installer alone releases a verified hold.
# service-daemon already starts every enabled service and respects down.
'''
def variants(original):
    if type(original) is not bytes or hashlib.sha256(original).hexdigest()!=ORIGINAL_SHA or original.count(ANCHOR)!=1:
        raise ValueError("arranque original no autenticado")
    return original, original.replace(ANCHOR,OLD_REPLACEMENT), original.replace(ANCHOR,REPLACEMENT)
def plan(original,current,backup_verified=False):
    legacy,prior,desired=variants(original)
    if type(current) is not bytes:raise ValueError("arranque no reconocido")
    if current==legacy:return "legacy",desired
    if current==prior and backup_verified is True:return "guarded-v1",desired
    if current==desired and backup_verified is True:return "guarded-v2",desired
    raise ValueError("arranque o respaldo no reconocido; conservar")
