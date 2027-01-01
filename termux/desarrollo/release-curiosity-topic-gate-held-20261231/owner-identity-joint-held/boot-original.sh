#!/data/data/com.termux/files/usr/bin/sh
termux-wake-lock 2>/dev/null || true
export SVDIR="$PREFIX/var/service"
export LOGDIR="$PREFIX/var/log"
pid_file="$PREFIX/var/run/service-daemon.pid"
daemon_ok=0
if [ -r "$pid_file" ]; then
  IFS= read -r daemon_pid < "$pid_file" || true
  if [ -n "${daemon_pid:-}" ] && kill -0 "$daemon_pid" 2>/dev/null; then daemon_ok=1; fi
fi
if [ "$daemon_ok" -eq 0 ]; then
  rm -f "$pid_file"
  service-daemon start
fi
rm -f "$SVDIR/luna-telegram/down"
sv up luna-telegram
