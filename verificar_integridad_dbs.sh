#!/usr/bin/env bash
set -euo pipefail

FAILED=0
CHECKED=0
echo "=== Verificación de integridad SQLite ($(date '+%Y-%m-%d %H:%M:%S')) ==="
while IFS= read -r -d '' db; do
    [ -s "$db" ] || continue
    res=$(sqlite3 -readonly "$db" "PRAGMA integrity_check;" 2>&1 || true)
    CHECKED=$((CHECKED + 1))
    if [ "$res" = "ok" ]; then
        echo "OK   $db"
    else
        echo "FAIL $db -> $res" >&2
        FAILED=$((FAILED + 1))
    fi
done < <(find /root/.hermes /root/hermes-agent -maxdepth 4 -type f -name "*.db" \
    -not -path "*/state-snapshots/*" -not -path "*/.git/*" -not -path "*/obsidian_vault/*" -print0)

LATEST="/root/capsulas/hermes_capsula_latest.tar.gz.age"
if [ -s "$LATEST" ]; then
    echo "OK   Última cápsula cifrada: $(ls -lhL "$LATEST" | awk '{print $5, $9}')"
else
    echo "FAIL No existe cápsula cifrada válida en $LATEST" >&2
    FAILED=$((FAILED + 1))
fi

echo "Total verificadas: $CHECKED | Fallos: $FAILED"
exit $FAILED
