#!/usr/bin/env bash
set -e

FECHA=$(date +%Y%m%d_%H%M%S)
CAPSULA_DIR="/root/capsulas"
TMP_DIR="/root/capsulas/tmp_$FECHA"
ARCHIVO_CAPSULA="$CAPSULA_DIR/hermes_capsula_$FECHA.tar.gz"
DRIVE_FOLDER_ID="1T5yGmXa0a0fcVgfHzVf3q5G-LRGx4mPO"
MAX_CAPSULAS=4

echo "=================================================="
echo " INICIANDO GENERACIÓN DE CÁPSULA DE SUPERVIVENCIA"
echo " Fecha: $FECHA"
echo "=================================================="

mkdir -p "$CAPSULA_DIR" "$TMP_DIR/hermes_root" "$TMP_DIR/databases"

# 1. Backups atómicos de bases de datos SQLite
echo "[1/6] Realizando backups atómicos de bases de datos SQLite..."
if [ -f /root/.hermes/state.db ]; then
    sqlite3 /root/.hermes/state.db ".backup '$TMP_DIR/databases/state.db'"
fi
if [ -f /root/.hermes/kanban.db ]; then
    sqlite3 /root/.hermes/kanban.db ".backup '$TMP_DIR/databases/kanban.db'"
fi
if [ -f /root/hermes-agent/inventario_ssi.db ]; then
    sqlite3 /root/hermes-agent/inventario_ssi.db ".backup '$TMP_DIR/databases/inventario_ssi.db'"
fi

# 2. Exportar configuraciones del sistema
echo "[2/6] Exportando crontab y servicio systemd..."
crontab -l > "$TMP_DIR/crontab.txt" 2>/dev/null || true
if [ -f /etc/systemd/system/hermes-gateway.service ]; then
    cp /etc/systemd/system/hermes-gateway.service "$TMP_DIR/hermes-gateway.service"
fi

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

# 4. Empaquetar comprimido excluyendo temporales y logs
echo "[4/6] Comprimiendo cápsula ($ARCHIVO_CAPSULA)..."
tar -czf "$ARCHIVO_CAPSULA" \
    --exclude='*.log' \
    --exclude='*.sock' \
    --exclude='*.pid' \
    --exclude='*.lock' \
    --exclude='__pycache__' \
    -C "$TMP_DIR" . \
    -C /root hermes-agent

ln -sf "$ARCHIVO_CAPSULA" "$CAPSULA_DIR/hermes_capsula_latest.tar.gz"
rm -rf "$TMP_DIR"

TAMANO=$(du -h "$ARCHIVO_CAPSULA" | cut -f1)
echo "✓ Cápsula generada con éxito: $TAMANO"

# 5. Subir a Google Drive
echo "[5/6] Subiendo a Google Drive (Carpeta: Capsulas Hermes Backup)..."
python3 /root/.hermes/skills/productivity/google-workspace/scripts/google_api.py drive upload \
    --parent "$DRIVE_FOLDER_ID" \
    --name "hermes_capsula_$FECHA.tar.gz" \
    "$ARCHIVO_CAPSULA"

# 6. Rotación automática: Mantener solo las últimas MAX_CAPSULAS
echo "[6/6] Aplicando política de rotación (Mantener últimas $MAX_CAPSULAS copias)..."

# A. Purga local en VPS
cd "$CAPSULA_DIR"
TOTAL_LOCAL=$(ls -1t hermes_capsula_*.tar.gz 2>/dev/null | wc -l)
if [ "$TOTAL_LOCAL" -gt "$MAX_CAPSULAS" ]; then
    echo "    Purgando cápsulas locales antiguas..."
    ls -1t hermes_capsula_*.tar.gz 2>/dev/null | tail -n +$((MAX_CAPSULAS + 1)) | xargs -r rm -f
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
echo " ¡CÁPSULA COMPLETADA Y POLÍTICA DE RETENCIÓN APLICADA!"
echo "=================================================="
