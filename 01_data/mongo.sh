#!/usr/bin/env bash
# Portable MongoDB 4.4 for the SmartSHARK 2.2 restore (Git Bash on Windows).
# Usage: bash 01_data/mongo.sh start|stop|status|restore
# Everything lives under data/ (git-ignored):
#   data/mongodb/   MongoDB 4.4.29 + database tools 100.9.5 (unzipped)
#   data/db/        database files
#   data/raw/       smartshark_2_2_small.agz (https://doi.org/10.25625/MLODEH)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
D="$ROOT/data"
BIN="$D/mongodb/mongodb-win32-x86_64-windows-4.4.29/bin"
TOOLS="$D/mongodb/mongodb-database-tools-windows-x86_64-100.9.5/bin"
PORT=27017

ping() { "$BIN/mongo.exe" --quiet --port $PORT --eval 'db.runCommand({ping:1}).ok' >/dev/null 2>&1; }

case "${1:-}" in
  start)
    mkdir -p "$D/db" "$D/logs"
    if ping; then echo "already running"; exit 0; fi
    ("$BIN/mongod.exe" --dbpath "$D/db" --bind_ip 127.0.0.1 --port $PORT \
        --wiredTigerCacheSizeGB 8 --logpath "$D/logs/mongod.log" --logappend &)
    for _ in $(seq 1 60); do ping && { echo "mongod running on 127.0.0.1:$PORT"; exit 0; }; sleep 1; done
    echo "mongod did not start; see data/logs/mongod.log" >&2; exit 1 ;;
  stop)
    "$BIN/mongo.exe" --quiet --port $PORT admin --eval 'db.shutdownServer()' >/dev/null 2>&1 || true
    echo "stopped" ;;
  status)
    ping && echo "running" || echo "not running" ;;
  restore)
    # The .agz is a gzipped mongodump archive. Restore takes hours and ~65 GB.
    "$TOOLS/mongorestore.exe" --port $PORT --gzip --archive="$D/raw/smartshark_2_2_small.agz" \
        --numInsertionWorkersPerCollection 4 ;;
  *)
    echo "usage: $0 start|stop|status|restore" >&2; exit 2 ;;
esac
