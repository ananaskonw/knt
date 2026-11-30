#!/usr/bin/env bash
# Start/stop the detached bot daemon without matching this script in pkill patterns.
set -u
DIR="$(cd "$(dirname "$0")" && pwd)"
PIDFILE=/tmp/mcpbot.pid
LOG=/tmp/bot.log

stop() {
  if [ -f "$PIDFILE" ]; then
    kill "$(cat "$PIDFILE")" 2>/dev/null
    sleep 1
    kill -9 "$(cat "$PIDFILE")" 2>/dev/null
    rm -f "$PIDFILE"
  fi
}

start() {
  cd "$DIR" || exit 1
  setsid nohup node src/server.js >>"$LOG" 2>&1 </dev/null &
  echo $! >"$PIDFILE"
  echo "started pid $(cat "$PIDFILE")"
}

case "${1:-start}" in
  start) start ;;
  stop) stop ;;
  restart) stop; start ;;
  *) echo "usage: $0 start|stop|restart" ;;
esac
