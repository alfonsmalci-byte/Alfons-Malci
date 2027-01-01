#!/usr/bin/env bash
# Despliega Luna desde GitHub en Oracle y verifica el servicio antes de parar Termux.
set -Eeuo pipefail
umask 077

REPO_URL="${LUNA_REPO_URL:-https://github.com/alfonsmalci-byte/Alfons-Malci.git}"
BRANCH="${LUNA_REPO_BRANCH:-luna-auditoria-20261209}"
REVISION="${LUNA_APPROVED_COMMIT:-}"
LUNA_DIR="${LUNA_DIR:-$HOME/luna}"
HOST="${LUNA_CLOUD_HOST:-}"
REMOTE_USER="${LUNA_CLOUD_USER:-opc}"
PORT="${LUNA_CLOUD_PORT:-22}"
KEY="${LUNA_CLOUD_KEY:-}"
COPY_KEYS=0
SOLO_COMPROBAR=0

uso() {
  printf '%s\n' \
    "Uso: bash desplegar_luna_oracle.sh --host IP --key RUTA.pem [opciones]" \
    "  --user USUARIO       Usuario SSH (por defecto: opc)" \
    "  --port PUERTO        Puerto SSH (por defecto: 22)" \
    "  --copiar-claves      Copia .env por SSH si Oracle todavía no tiene uno" \
    "  --solo-comprobar     Consulta SSH y systemd sin instalar ni arrancar" \
    "  --repo URL           Repositorio GitHub" \
    "  --commit SHA        Commit aprobado para el traspaso" \
    "  --branch RAMA        Rama GitHub (por defecto: luna-auditoria-20261209)"
}

while (($#)); do
  case "$1" in
    --host) HOST="${2:-}"; shift 2 ;;
    --user) REMOTE_USER="${2:-}"; shift 2 ;;
    --port) PORT="${2:-}"; shift 2 ;;
    --key) KEY="${2:-}"; shift 2 ;;
    --solo-comprobar) SOLO_COMPROBAR=1; shift ;;
    --copiar-claves) COPY_KEYS=1; shift ;;
    --repo) REPO_URL="${2:-}"; shift 2 ;;
    --commit) REVISION="${2:-}"; shift 2 ;;
    --branch) BRANCH="${2:-}"; shift 2 ;;
    -h|--help) uso; exit 0 ;;
    *) printf '❌ Opción desconocida: %s\n' "$1" >&2; uso; exit 2 ;;
  esac
done

if ((! SOLO_COMPROBAR)) && [[ ! "$REVISION" =~ ^[0-9a-f]{40}$ ]]; then
  echo "Indica el SHA completo del commit aprobado con --commit." >&2
  exit 2
fi

if [[ -z "$HOST" ]]; then
  read -r -p "IP pública de la instancia Oracle: " HOST
fi
if [[ -z "$KEY" ]]; then
  read -r -p "Ruta de la clave privada SSH (.pem): " KEY
fi
KEY="${KEY/#\~/$HOME}"

[[ "$HOST" =~ ^[A-Za-z0-9_.:-]+$ ]] || { printf '❌ Host inválido.\n' >&2; exit 2; }
[[ "$REMOTE_USER" =~ ^[A-Za-z_][A-Za-z0-9_.-]*$ ]] || { printf '❌ Usuario inválido.\n' >&2; exit 2; }
[[ "$PORT" =~ ^[0-9]+$ ]] && ((PORT >= 1 && PORT <= 65535)) || { printf '❌ Puerto inválido.\n' >&2; exit 2; }
[[ "$REPO_URL" =~ ^https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+(\.git)?$ ]] || { printf '❌ URL de GitHub inválida.\n' >&2; exit 2; }
[[ "$BRANCH" =~ ^[A-Za-z0-9._/-]+$ && "$BRANCH" != *".."* ]] || { printf '❌ Rama inválida.\n' >&2; exit 2; }
[[ -f "$KEY" ]] || { printf '❌ No existe la clave SSH: %s\n' "$KEY" >&2; exit 2; }


SSH=(ssh -o BatchMode=yes -o ConnectTimeout=12 -o StrictHostKeyChecking=yes -p "$PORT" -i "$KEY")
SCP=(scp -q -o BatchMode=yes -o ConnectTimeout=12 -o StrictHostKeyChecking=yes -P "$PORT" -i "$KEY")
DESTINO="$REMOTE_USER@$HOST"

printf '🔌 Comprobando SSH con Oracle...\n'
REMOTE_HOME="$("${SSH[@]}" "$DESTINO" 'printf %s "$HOME"')"
[[ "$REMOTE_HOME" =~ ^/[A-Za-z0-9._/-]+$ ]] || { printf '❌ Oracle no devolvió un HOME válido.\n' >&2; exit 1; }
printf '✅ SSH verificado: %s@%s\n' "$REMOTE_USER" "$HOST"

if ((SOLO_COMPROBAR)); then
  "${SSH[@]}" "$DESTINO" 'systemctl is-active luna-telegram.service'
  exit
fi

[[ -d "$LUNA_DIR/.git" && -f "$LUNA_DIR/.env" && -s "$LUNA_DIR/.telegram_owner" ]] || {
  echo 'Faltan el repositorio, .env o el propietario vinculado en Termux.' >&2
  exit 2
}
command -v sv >/dev/null
SERVICIO_LOCAL="${PREFIX:?Ejecuta el traspaso desde Termux}/var/service/luna-telegram"
MARCA_ORACLE="$LUNA_DIR/.luna_en_oracle"
[[ -d "$SERVICIO_LOCAL" && ! -e "$SERVICIO_LOCAL/down" && ! -e "$MARCA_ORACLE" ]]
estado_local="$(sv status "$SERVICIO_LOCAL")"
[[ "$estado_local" == run:* ]]
"${SSH[@]}" "$DESTINO" 'estado=$(systemctl is-active luna-telegram.service 2>/dev/null || true); case "$estado" in inactive|failed|unknown) exit 0;; *) exit 1;; esac' || {
  echo 'Oracle ya tiene un servicio activo o su estado no pudo verificarse.' >&2
  exit 1
}

printf '📦 Preparando Git y Python en Oracle...\n'
"${SSH[@]}" -t "$DESTINO" \
  'if command -v dnf >/dev/null; then sudo dnf install -y git python3.11 python3.11-pip; elif command -v apt-get >/dev/null; then sudo apt-get update && sudo apt-get install -y git python3 python3-pip; else echo "No hay gestor compatible" >&2; exit 1; fi'
REMOTE_PYTHON="$("${SSH[@]}" "$DESTINO" 'for p in python3.12 python3.11 python3.10 python3; do command -v "$p" >/dev/null 2>&1 || continue; "$p" -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)" && { command -v "$p"; exit 0; }; done; exit 1')" || {
  printf '❌ Oracle no tiene Python 3.10 o superior.\n' >&2
  exit 1
}
[[ "$REMOTE_PYTHON" =~ ^/[A-Za-z0-9._/-]+$ ]] || { printf '❌ Ruta de Python remota inválida.\n' >&2; exit 1; }

printf '⬇️ Instalando el código desde GitHub...\n'
"${SSH[@]}" "$DESTINO" sh -s -- "$REPO_URL" "$BRANCH" "$REMOTE_HOME" "$REMOTE_PYTHON" "$REVISION" <<'REMOTE_INSTALL'
set -eu
repo=$1
branch=$2
remote_home=$3
remote_python=$4
revision=$5
if [ -d "$remote_home/luna/.git" ]; then
  [ "$(git -C "$remote_home/luna" remote get-url origin)" = "$repo" ]
  [ -z "$(git -C "$remote_home/luna" status --porcelain --untracked-files=no)" ]
  git -C "$remote_home/luna" fetch origin "$branch"
  git -C "$remote_home/luna" checkout "$branch"
  git -C "$remote_home/luna" pull --ff-only origin "$branch"
else
  [ ! -e "$remote_home/luna" ] || [ -z "$(ls -A "$remote_home/luna")" ]
  git clone --branch "$branch" --single-branch "$repo" "$remote_home/luna"
fi
[ "$(git -C "$remote_home/luna" rev-parse HEAD)" = "$revision" ] || {
  echo 'La revisión remota difiere del commit aprobado.' >&2
  exit 1
}
"$remote_python" -m unittest discover -s "$remote_home/luna" -q
if ! "$remote_python" -c 'import pypdf' 2>/dev/null; then
  printf '%s\n' 'PDF pendiente: pypdf no está instalado en este Python.'
fi
REMOTE_INSTALL

# El directorio privado existe solo durante el traspaso.
REMOTO_TEMP="$("${SSH[@]}" "$DESTINO" 'umask 077; mktemp -d "$HOME/luna/.traspaso.XXXXXXXX"')"
[[ "$REMOTO_TEMP" == "$REMOTE_HOME"/luna/.traspaso.* && "$REMOTO_TEMP" =~ ^/[A-Za-z0-9._/-]+$ ]]
TMP_DIR="$(mktemp -d)"
LOCAL_PAUSADO=0
REMOTO_ARRANCADO=0
COMPLETADO=0
limpiar() {
  local codigo=$?
  trap - EXIT
  if ((LOCAL_PAUSADO && ! COMPLETADO)); then
    if ((! REMOTO_ARRANCADO)); then
      rm -f -- "$SERVICIO_LOCAL/down" "$MARCA_ORACLE"
      sv up "$SERVICIO_LOCAL" || echo 'No se pudo reactivar Termux.' >&2
    else
      if "${SSH[@]}" "$DESTINO" 'sudo -n systemctl disable --now luna-telegram.service && test "$(systemctl show -p ActiveState --value luna-telegram.service)" = inactive'; then
        echo 'Oracle detenido. Termux sigue pausado hasta reconciliar memoria y cursor.' >&2
      else
        echo 'Estado de Oracle incierto. Termux sigue pausado hasta verificarlo y reconciliar la memoria y el cursor.' >&2
      fi
    fi
  fi
  "${SSH[@]}" "$DESTINO" rm -rf -- "$REMOTO_TEMP" || true
  rm -rf -- "$TMP_DIR"
  exit "$codigo"
}
trap limpiar EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

if ((COPY_KEYS)); then
  "${SCP[@]}" "$LUNA_DIR/.env" "$DESTINO:$REMOTO_TEMP/.env"
  "${SSH[@]}" "$DESTINO" sh -s -- "$REMOTO_TEMP" <<'REMOTE_ENV'
set -eu
cd "$HOME/luna"
chmod 600 "$1/.env"
if [ -e .env ]; then
  cmp -s .env "$1/.env" || { echo 'Oracle ya tiene un .env distinto. Se conservó.' >&2; exit 1; }
else
  ln "$1/.env" .env
fi
REMOTE_ENV
fi

# Compara el bot local y remoto sin imprimir ni copiar el token al comando SSH.
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
huella_local="$(cd "$SCRIPT_DIR" && python - "$LUNA_DIR/.env" <<'FINGERPRINT'
import sys
from pathlib import Path
from telegram_luna import huella_token
print(huella_token(Path(sys.argv[1])))
FINGERPRINT
)"
huella_remota="$("${SSH[@]}" "$DESTINO" "cd ~/luna && $REMOTE_PYTHON telegram_luna.py --huella-token")"
[[ "$huella_local" == "$huella_remota" ]] || {
  echo 'Termux y Oracle tienen configuraciones de bots distintas.' >&2
  exit 1
}
"${SSH[@]}" "$DESTINO" "cd ~/luna && $REMOTE_PYTHON telegram_luna.py --check-telegram"

cat >"$TMP_DIR/luna-telegram.service" <<SERVICE
[Unit]
Description=Luna Telegram en Oracle
Wants=network-online.target
After=network-online.target

[Service]
Type=simple
User=$REMOTE_USER
WorkingDirectory=$REMOTE_HOME/luna
ExecStart=$REMOTE_PYTHON $REMOTE_HOME/luna/telegram_luna.py
Restart=on-failure
RestartSec=10
RestartPreventExitStatus=3
Environment=PYTHONUNBUFFERED=1
Environment=LUNA_RUNNING_IN_CLOUD=1
UMask=0077

[Install]
WantedBy=multi-user.target
SERVICE
"${SCP[@]}" "$TMP_DIR/luna-telegram.service" "$DESTINO:$REMOTO_TEMP/luna-telegram.service"
"${SSH[@]}" "$DESTINO" "sudo -n install -m 644 $REMOTO_TEMP/luna-telegram.service /etc/systemd/system/luna-telegram.service && sudo -n systemctl daemon-reload"

# Persiste la pausa antes de copiar la memoria y el cursor del último mensaje.
LOCAL_PAUSADO=1
touch "$SERVICIO_LOCAL/down" "$MARCA_ORACLE"
sv -w 30 stop "$SERVICIO_LOCAL"
(cd "$SCRIPT_DIR" && python - "$LUNA_DIR" <<'LOCAL_LOCK'
import fcntl
import sys
from pathlib import Path
with (Path(sys.argv[1]) / ".luna_telegram.lock").open("a") as lock:
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
LOCAL_LOCK
)
estado_local="$(sv status "$SERVICIO_LOCAL")"
[[ "$estado_local" == down:* ]]
for nombre in .telegram_owner memoria_telegram.json memoria_telegram_offset.json memoria_privada.json; do
  if [[ -f "$LUNA_DIR/$nombre" ]]; then
    "${SCP[@]}" "$LUNA_DIR/$nombre" "$DESTINO:$REMOTO_TEMP/$nombre"
  fi
done

"${SSH[@]}" "$DESTINO" sh -s -- "$REMOTO_TEMP" <<'REMOTE_STATE'
set -eu
cd "$HOME/luna"
test -s "$1/.telegram_owner"
for nombre in .telegram_owner memoria_telegram.json memoria_telegram_offset.json memoria_privada.json; do
  if [ -e "$nombre" ] && ! cmp -s "$nombre" "$1/$nombre"; then
    printf 'Oracle tiene una versión distinta de %s. Ambas copias se conservaron.\n' "$nombre" >&2
    exit 1
  fi
done
for nombre in .telegram_owner memoria_telegram.json memoria_telegram_offset.json memoria_privada.json; do
  [ -f "$1/$nombre" ] && [ ! -e "$nombre" ] || continue
  chmod 600 "$1/$nombre"
  ln "$1/$nombre" "$nombre"
done
test -s .telegram_owner
REMOTE_STATE

REMOTO_ARRANCADO=1
"${SSH[@]}" "$DESTINO" 'sudo -n systemctl start luna-telegram.service'
"${SSH[@]}" "$DESTINO" sh -s <<'REMOTE_POLL'
set -eu
id=$(systemctl show -p InvocationID --value luna-telegram.service)
test -n "$id"
for intento in $(seq 1 32); do
  systemctl is-active --quiet luna-telegram.service || exit 1
  if sudo -n journalctl "_SYSTEMD_INVOCATION_ID=$id" --no-pager -o cat | grep -Fxq LUNA_POLLING_OK; then
    test "$id" = "$(systemctl show -p InvocationID --value luna-telegram.service)"
    exit
  fi
  sleep 2
done
exit 1
REMOTE_POLL
COMPLETADO=1
"${SSH[@]}" "$DESTINO" 'sudo -n systemctl enable luna-telegram.service' || {
  echo 'Oracle completó getUpdates y Termux quedó pausado. Falta habilitar el arranque en Oracle.' >&2
  exit 1
}
printf '%s\n' \
  '✅ Oracle autenticó el bot y completó una consulta getUpdates.' \
  '✅ Termux quedó pausado de forma persistente. Los datos locales siguen en su sitio.' \
  '📌 Comprueba desde tu chat privado con /nube y un mensaje.'
