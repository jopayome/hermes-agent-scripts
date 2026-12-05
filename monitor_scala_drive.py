#!/usr/bin/env python3
"""
Cronjob: Monitor y Procesador Automático de Telemetría SCALA Sitraffic
Revisa la carpeta de Google Drive 'Telemetria_SCALA_Insumos'.
Si encuentra un archivo CSV nuevo o modificado:
  1. Lo descarga al VPS.
  2. Ejecuta procesar_scala.py (clasificación, actualización de Google Sheets y cálculo de tiempos).
  3. Envía notificación ejecutiva a Jimmy vía Hermes en Telegram.
  4. Registra el archivo en SQLite para evitar reprocesamiento.
"""

import os
import sys
import json
import sqlite3
import subprocess
from datetime import datetime
from google.oauth2.credentials import Credentials
import googleapiclient.discovery
import io
from googleapiclient.http import MediaIoBaseDownload

TOKEN_PATH = '/root/.hermes/google_token.json'
FOLDER_ID = '1fz9AP8CmNb6AyWCLUrm_fpSHG-CaeRpk'
SPREADSHEET_ID = '1xLPLhhp3LUOQNp-QBoG0-r6UcGgBVwquGqCd0DFZxwg'
DB_PATH = '/root/hermes-agent/inventario_ssi.db'
CACHE_DIR = '/root/.hermes/cache/scala_inbox'

def notificar_telegram(mensaje):
    try:
        hermes_bin = "/usr/local/lib/hermes-agent/venv/bin/hermes"
        res = subprocess.run([hermes_bin, "send", "--to", "telegram", mensaje], capture_output=True, text=True, timeout=25)
        if res.returncode == 0:
            print("✅ Notificación enviada a Telegram con éxito.")
        else:
            print(f"⚠️ Error enviando a Telegram: {res.stderr}")
    except Exception as e:
        print(f"❌ Excepción enviando a Telegram: {e}")

def get_drive_service():
    creds = Credentials.from_authorized_user_file(TOKEN_PATH)
    return googleapiclient.discovery.build('drive', 'v3', credentials=creds)

def main():
    os.makedirs(CACHE_DIR, exist_ok=True)
    drive_service = get_drive_service()

    # Listar archivos en la carpeta de Drive
    q = f"'{FOLDER_ID}' in parents and trashed = false"
    res = drive_service.files().list(q=q, fields="files(id, name, modifiedTime, size)").execute()
    archivos = res.get('files', [])

    if not archivos:
        print("Carpeta vacía en Drive. Nada que procesar.")
        return

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    for arc in archivos:
        file_id = arc['id']
        name = arc['name']
        mod_time = arc['modifiedTime']

        # Verificar si es CSV o de texto
        if not (name.lower().endswith('.csv') or 'nodelist' in name.lower()):
            continue

        # Verificar si ya fue procesado con esa misma fecha de modificación
        cur.execute("SELECT id FROM scala_archivos_procesados WHERE drive_file_id = ? AND fecha_modificacion = ?", (file_id, mod_time))
        if cur.fetchone():
            print(f"Archivo '{name}' (ID: {file_id}) ya procesado previamente. Saltando.")
            continue

        print(f"📥 Nuevo archivo detectado: '{name}' ({file_id}). Descargando...")
        request = drive_service.files().get_media(fileId=file_id)
        local_path = os.path.join(CACHE_DIR, f"{file_id}_{name}")
        
        with open(local_path, 'wb') as fh:
            downloader = MediaIoBaseDownload(fh, request)
            done = False
            while not done:
                status, done = downloader.next_chunk()

        print(f"⚙️ Procesando telemetría de '{name}'...")
        
        # Importar y ejecutar procesar_archivo
        sys.path.append('/root/hermes-agent')
        from procesar_scala import procesar_archivo

        resultado = procesar_archivo(local_path)

        # Registrar en BD
        cur.execute('''
            INSERT INTO scala_archivos_procesados 
            (drive_file_id, nombre_archivo, fecha_modificacion, fecha_procesado, total_cruces, conectadas, desconectadas, alarmas)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            file_id, name, mod_time, datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            resultado['total'], resultado['conectadas'], resultado['desconectadas'], resultado['alarmas']
        ))
        conn.commit()

        # Construir y enviar notificación ejecutiva a Telegram
        total = resultado['total']
        con = resultado['conectadas']
        des = resultado['desconectadas']
        pct_con = round(con * 100 / total, 1) if total else 0
        pct_des = round(des * 100 / total, 1) if total else 0
        ala = resultado['alarmas']
        man = resultado['manuales']
        loc = resultado['locales']

        mensaje_tg = (
            f"🛰️ **Telemetría SCALA Sitraffic Procesada**\n"
            f"📁 Archivo: `{name}` (desde Google Drive)\n\n"
            f"• **Cruces Analizados:** {total}\n"
            f"• 🟢 **Conectadas:** {con} ({pct_con}%)\n"
            f"• 🔴 **Desconectadas:** {des} ({pct_des}%)\n"
            f"• 🚨 **Alarmas Críticas:** {ala}\n"
            f"• 🖐️ **En Manual:** {man} | 📍 **En Local:** {loc}\n\n"
            f"📊 **[Abrir Tablero Maestro en Google Sheets](https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}/edit)**\n"
            f"*(Trazabilidad actualizada y filtros listos)*"
        )

        notificar_telegram(mensaje_tg)
        print(f"✅ Proceso completo para {name}.")

    conn.close()

if __name__ == '__main__':
    main()
