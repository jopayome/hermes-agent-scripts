#!/usr/bin/env bash
set -euo pipefail

FECHA=$(date +%Y%m%d_%H%M%S)
CAPSULA_DIR="/root/capsulas"
TMP_DIR="/root/capsulas/tmp_$FECHA"
AGE_PUB="/root/.hermes/backup_age.pub"
ARCHIVO_CAPSULA="$CAPSULA_DIR/hermes_capsula_${FECHA}.tar.gz.age"
DRIVE_FOLDER_ID="1T5yGmXa0a0fcVgfHzVf3q5G-LRGx4mPO"
MAX_CAPSULAS=2

if [ ! -s "$AGE_PUB" ]; then
    echo "ERROR CRÍTICO: No existe la llave pública age en $AGE_PUB. Abortando para no subir respaldo sin cifrar." >&2
    exit 1
fi

cleanup() {
    rm -rf "$TMP_DIR"
}
trap cleanup EXIT

echo "=================================================="
echo " INICIANDO GENERACIÓN DE CÁPSULA CIFRADA (age)"
echo " Fecha: $FECHA"
echo "=================================================="

mkdir -p "$CAPSULA_DIR" "$TMP_DIR/hermes_root" "$TMP_DIR/databases"
chmod 700 "$CAPSULA_DIR" "$TMP_DIR"

# 1. Backups atómicos de TODAS las bases de datos SQLite (con verificación de integridad)
echo "[1/6] Realizando backups atómicos de TODAS las bases SQLite..."
DB_COUNT=0
while IFS= read -r -d '' db; do
    [ -s "$db" ] || continue
    rel="${db#/root/}"
    safe_name="${rel//\//__}"
    dest="$TMP_DIR/databases/${safe_name}.backup"
    sqlite3 "$db" ".timeout 10000" ".backup '$dest'"
    chk=$(sqlite3 -readonly "$dest" "PRAGMA quick_check;" 2>&1 || true)
    if [ "$chk" != "ok" ]; then
        echo "ERROR: Integrity check falló en $db ($chk)" >&2
        exit 1
    fi
    DB_COUNT=$((DB_COUNT + 1))
done < <(find /root/.hermes /root/hermes-agent -maxdepth 4 -type f -name "*.db" \
    -not -path "*/state-snapshots/*" -not -path "*/.git/*" -not -path "*/obsidian_vault/*" -print0)
echo "    ✓ $DB_COUNT bases SQLite respaldadas atómicamente y verificadas."

# 2. Exportar configuraciones del sistema
echo "[2/6] Exportando crontab y servicios systemd..."
crontab -l > "$TMP_DIR/crontab.txt" 2>/dev/null || true
for unit in /etc/systemd/system/hermes-gateway.service /etc/systemd/system/sello-campo.service; do
    [ -f "$unit" ] && cp "$unit" "$TMP_DIR/"
done

# 3. Copiar credenciales y cerebro de Hermes
echo "[3/6] Recolectando credenciales y cerebro de Hermes..."
cp -a /root/.hermes/.env "$TMP_DIR/hermes_root/" 2>/dev/null || true
cp -a /root/.hermes/config.yaml "$TMP_DIR/hermes_root/" 2>/dev/null || true
cp -a /root/.hermes/auth.json "$TMP_DIR/hermes_root/" 2>/dev/null || true
cp -a /root/.hermes/SOUL.md "$TMP_DIR/hermes_root/" 2>/dev/null || true
cp -a /root/.hermes/google_*.json "$TMP_DIR/hermes_root/" 2>/dev/null || true
cp -a /root/.hermes/gcp-creds.json "$TMP_DIR/hermes_root/" 2>/dev/null || true
cp -a /root/.hermes/memories "$TMP_DIR/hermes_root/" 2>/dev/null || true
cp -a /root/.hermes/skills "$TMP_DIR/hermes_root/" 2>/dev/null || true

# 4. Empaquetar y cifrar al vuelo con age (excluyendo .db vivas para evitar copias corruptas)
echo "[4/6] Comprimiendo y cifrando cápsula ($ARCHIVO_CAPSULA)..."
tar -czf - \
    --exclude='*.log' \
    --exclude='*.sock' \
    --exclude='*.pid' \
    --exclude='*.lock' \
    --exclude='*.db' \
    --exclude='*.db-wal' \
    --exclude='*.db-shm' \
    --exclude='__pycache__' \
    -C "$TMP_DIR" . \
    -C /root hermes-agent | age -R "$AGE_PUB" -o "$ARCHIVO_CAPSULA"

chmod 600 "$ARCHIVO_CAPSULA"
ln -sf "$ARCHIVO_CAPSULA" "$CAPSULA_DIR/hermes_capsula_latest.tar.gz.age"
rm -rf "$TMP_DIR"

TAMANO=$(du -h "$ARCHIVO_CAPSULA" | cut -f1)
echo "✓ Cápsula cifrada generada con éxito: $TAMANO"

# 5. Subir a Google Drive
echo "[5/6] Subiendo a Google Drive (Carpeta: Capsulas Hermes Backup)..."
python3 /root/.hermes/skills/productivity/google-workspace/scripts/google_api.py drive upload \
    --parent "$DRIVE_FOLDER_ID" \
    --name "hermes_capsula_${FECHA}.tar.gz.age" \
    "$ARCHIVO_CAPSULA"

# 6. Rotación automática: Mantener solo las últimas MAX_CAPSULAS
echo "[6/6] Aplicando política de rotación (Mantener últimas $MAX_CAPSULAS copias)..."

# A. Purga local en VPS
cd "$CAPSULA_DIR"
TOTAL_LOCAL=$(ls -1t hermes_capsula_*.tar.gz.age 2>/dev/null | wc -l)
if [ "$TOTAL_LOCAL" -gt "$MAX_CAPSULAS" ]; then
    echo "    Purgando cápsulas locales antiguas..."
    ls -1t hermes_capsula_*.tar.gz.age 2>/dev/null | tail -n +$((MAX_CAPSULAS + 1)) | xargs -r rm -f
    echo "    ✓ Almacenamiento local optimizado."
fi

# B. Purga remota en Google Drive
python3 - << 'PYEOF'
import json, subprocess

folder_id = "1T5yGmXa0a0fcVgfHzVf3q5G-LRGx4mPO"
api_script = "/root/.hermes/skills/productivity/google-workspace/scripts/google_api.py"
max_keep = 4

try:
    res = subprocess.run(
        ["python3", api_script, "drive", "search", f"'{folder_id}' in parents and trashed = false", "--raw-query"],
        capture_output=True, text=True, check=True
    )
    files = json.loads(res.stdout)
    capsulas = [f for f in files if f.get("name", "").startswith("hermes_capsula_")]
    capsulas.sort(key=lambda x: x.get("name", ""), reverse=True)

    if len(capsulas) > max_keep:
        sobrantes = capsulas[max_keep:]
        print(f"    Purgando {len(sobrantes)} cápsula(s) antigua(s) en Google Drive...")
        for c in sobrantes:
            file_id = c["id"]
            file_name = c["name"]
            subprocess.run(["python3", api_script, "drive", "delete", "--permanent", file_id], check=True)
            print(f"    - Eliminada de Drive: {file_name}")
        print("    ✓ Google Drive optimizado.")
    else:
        print(f"    Cápsulas en Drive ({len(capsulas)}/{max_keep}). No requiere purga.")
except Exception as e:
    print(f"    [Aviso en purga Drive]: {e}")
PYEOF

echo "=================================================="
echo " ¡CÁPSULA CIFRADA COMPLETADA Y RETENCIÓN APLICADA!"
echo "=================================================="
