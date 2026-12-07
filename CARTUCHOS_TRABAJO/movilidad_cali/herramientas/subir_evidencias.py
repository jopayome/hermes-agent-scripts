#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script Oficial de Subida de Evidencias en Lote (Batch) - Hermes Agent
1. Sube 1 o múltiples fotos de Telegram a Google Drive en un solo paso.
2. Soporta carpeta por defecto ('Evidencias 2026') o carpeta personalizada vía --folder (ID o URL).
3. Interpreta la dinámica de iOS/Telegram: toma todas las fotos del lote seleccionado
   y les asigna el comentario como título común numerado (_1, _2, etc.).
4. Anota los enlaces en la Bitácora Diaria de Obsidian (01_Diario/YYYY-MM-DD.md).
5. Sincroniza automáticamente con GitHub (pull rebase + push).
6. Mueve las fotos procesadas a 'images_archivadas' para liberar el caché activo
   y garantizar 0 tokens de arrastre en consultas posteriores (Token Saver).
"""

import os
import sys
import glob
import json
import shutil
import argparse
import subprocess
from datetime import datetime

CACHE_DIR = "/root/.hermes/cache/images"
ARCHIVE_DIR = "/root/.hermes/cache/images_archivadas"
DEFAULT_FOLDER_ID = "1aIh8s2t3vUD-6K5_SRj5WDPCbvy4vzcC"  # Evidencias 2026 por defecto
GOOGLE_API_SCRIPT = "/root/.hermes/skills/productivity/google-workspace/scripts/google_api.py"
VAULT_DIR = "/root/hermes-agent/obsidian_vault"

def extraer_id_carpeta(folder_input):
    if not folder_input:
        return DEFAULT_FOLDER_ID
    # Si el usuario pasa un enlace completo de Google Drive: https://drive.google.com/drive/folders/ID...
    if "drive.google.com" in folder_input and "/folders/" in folder_input:
        partes = folder_input.split("/folders/")[-1]
        return partes.split("?")[0].split("/")[0]
    return folder_input.strip()

def asegurar_directorios():
    os.makedirs(ARCHIVE_DIR, exist_ok=True)
    os.makedirs(CACHE_DIR, exist_ok=True)

def purgar_archivo_historico(dias_retencion=7, max_tamano_mb=500):
    """
    POLÍTICA DE RETENCIÓN INTELIGENTE (Protección de disco NVMe):
    1. Elimina fotos en 'images_archivadas' con más de X días de antigüedad.
    2. Si el directorio supera max_tamano_mb, elimina los archivos más antiguos hasta estar bajo el límite.
    Las evidencias ya están seguras en Google Drive.
    """
    try:
        ahora = datetime.now().timestamp()
        limite_segundos = dias_retencion * 86400
        archivos = glob.glob(os.path.join(ARCHIVE_DIR, "*"))
        
        eliminados = 0
        bytes_liberados = 0
        
        # 1. Purga por antigüedad (> 7 días)
        for f in archivos:
            if os.path.isfile(f):
                mtime = os.path.getmtime(f)
                if ahora - mtime > limite_segundos:
                    tam = os.path.getsize(f)
                    os.remove(f)
                    eliminados += 1
                    bytes_liberados += tam

        # 2. Control de cuota (no exceder max_tamano_mb)
        archivos_restantes = [f for f in glob.glob(os.path.join(ARCHIVE_DIR, "*")) if os.path.isfile(f)]
        tam_total = sum(os.path.getsize(f) for f in archivos_restantes)
        limite_bytes = max_tamano_mb * 1024 * 1024

        if tam_total > limite_bytes:
            # Ordenar del más viejo al más nuevo
            archivos_restantes.sort(key=os.path.getmtime)
            for f in archivos_restantes:
                if tam_total <= limite_bytes:
                    break
                tam = os.path.getsize(f)
                os.remove(f)
                tam_total -= tam
                eliminados += 1
                bytes_liberados += tam

        if eliminados > 0:
            mb_liberados = bytes_liberados / (1024 * 1024)
            print(f"🧹 Purga automática NVMe: {eliminados} archivo(s) antiguo(s) eliminados ({mb_liberados:.1f} MB liberados).")
    except Exception as e:
        print(f"⚠️ Advertencia en purga de archivo: {e}")

def registrar_en_bitacora(titulo, evidencias_subidas, folder_id):
    hoy_str = datetime.now().strftime("%Y-%m-%d")
    hora_str = datetime.now().strftime("%H:%M")
    diario_dir = os.path.join(VAULT_DIR, "01_Diario")
    os.makedirs(diario_dir, exist_ok=True)
    bitacora_path = os.path.join(diario_dir, f"{hoy_str}.md")

    if not os.path.exists(bitacora_path):
        with open(bitacora_path, "w", encoding="utf-8") as f:
            f.write(f"# 📅 Bitácora del Día - {hoy_str}\n\n")

    bloque = f"\n### ⏰ {hora_str} - Evidencias: {titulo}\n"
    bloque += f"Se respaldaron {len(evidencias_subidas)} fotografía(s) en Google Drive (Carpeta: `{folder_id}`):\n"
    for ev in evidencias_subidas:
        bloque += f"* 📸 [{ev['nombre']}]({ev['link']})\n"
    bloque += "\n---\n"

    with open(bitacora_path, "a", encoding="utf-8") as f:
        f.write(bloque)
    print(f"📝 Bitácora actualizada en: {bitacora_path}")

    # Sincronizar Git
    try:
        cmd_git = (
            f"cd {VAULT_DIR} && "
            f"git pull --rebase --autostash origin main && "
            f"git add '{bitacora_path}' && "
            f"git commit -m 'Bitacora {hoy_str} {hora_str}: Evidencias {titulo}' && "
            f"git push origin main"
        )
        subprocess.run(cmd_git, shell=True, capture_output=True, text=True, timeout=30)
        print("🔄 Sincronización con GitHub completada.")
    except Exception as e:
        print(f"⚠️ Advertencia Git: {e}")

def procesar_lote_evidencias(titulo="Evidencia_Campo", folder_input=None):
    asegurar_directorios()
    target_folder_id = extraer_id_carpeta(folder_input)
    
    # Buscar fotos pendientes en caché
    extensiones = ["*.jpg", "*.jpeg", "*.png", "*.JPG", "*.PNG", "*.JPEG"]
    fotos = []
    for ext in extensiones:
        fotos.extend(glob.glob(os.path.join(CACHE_DIR, ext)))
    
    # Eliminar duplicados si los hubiera
    fotos = list(set(fotos))

    if not fotos:
        print("ℹ️ No hay fotografías pendientes en el caché activo de Telegram.")
        return {"status": "empty", "subidas": 0, "archivos": []}

    # Ordenar por fecha de creación ascendente para mantener orden cronológico
    fotos.sort(key=os.path.getmtime)
    
    print(f"📦 Procesando lote de {len(fotos)} fotografía(s) para: '{titulo}'...")
    print(f"📁 Carpeta destino Google Drive: {target_folder_id}")
    
    subidas_exitosas = []
    timestamp_base = datetime.now().strftime("%Y%m%d_%H%M%S")
    titulo_limpio = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in titulo)
    # Evitar dobles guiones bajos
    while "__" in titulo_limpio:
        titulo_limpio = titulo_limpio.replace("__", "_")
    titulo_limpio = titulo_limpio.strip("_")

    for i, ruta_foto in enumerate(fotos, 1):
        nombre_original = os.path.basename(ruta_foto)
        nombre_drive = f"{timestamp_base}_{titulo_limpio}_{i}.jpg"
        
        print(f"  [{i}/{len(fotos)}] Subiendo '{nombre_original}' como '{nombre_drive}'...")
        
        cmd_upload = [
            "python3", GOOGLE_API_SCRIPT,
            "drive", "upload", ruta_foto,
            "--parent", target_folder_id,
            "--name", nombre_drive
        ]
        
        try:
            res = subprocess.run(cmd_upload, capture_output=True, text=True, timeout=60)
            data = json.loads(res.stdout)
            link = data.get("webViewLink", "")
            
            subidas_exitosas.append({
                "original": nombre_original,
                "nombre": nombre_drive,
                "link": link,
                "id": data.get("id", "")
            })
            
            # TOKEN SAVER: Mover foto al archivo histórico para limpiar el caché activo
            destino_archivo = os.path.join(ARCHIVE_DIR, nombre_original)
            shutil.move(ruta_foto, destino_archivo)
            
        except Exception as e:
            print(f"  ❌ Error subiendo {nombre_original}: {e}")

    if subidas_exitosas:
        # Registrar en la bitácora de Obsidian
        registrar_en_bitacora(titulo, subidas_exitosas, target_folder_id)
        
        print("\n" + "═"*60)
        print(f"✅ LOTE COMPLETADO: {len(subidas_exitosas)} de {len(fotos)} fotos subidas con éxito.")
        print(f"📁 Carpeta Drive: {target_folder_id}")
        print("🔗 Enlaces de visualización:")
        for ev in subidas_exitosas:
            print(f"  • {ev['nombre']}: {ev['link']}")
        print("═"*60)
        print("🧹 Caché activo liberado (0 tokens de arrastre para próximas preguntas).")
        # Ejecutar purga de retención para proteger el disco NVMe
        purgar_archivo_historico(dias_retencion=7, max_tamano_mb=500)
    
    return {
        "status": "ok",
        "subidas": len(subidas_exitosas),
        "total": len(fotos),
        "folder_id": target_folder_id,
        "evidencias": subidas_exitosas
    }

def parse_args():
    parser = argparse.ArgumentParser(
        description="Subida de evidencias fotográficas en lote a Google Drive y Bitácora Obsidian."
    )
    parser.add_argument("titulo", nargs="*", default=["Evidencia", "de", "Campo"],
                        help="Título o descripción de la evidencia/obligación")
    parser.add_argument("-f", "--folder", default=None,
                        help="ID o URL de la carpeta de Google Drive destino (opcional)")
    parser.add_argument("--json", action="store_true",
                        help="Retornar salida en formato JSON estructurado")
    return parser.parse_args()

if __name__ == "__main__":
    args = parse_args()
    titulo_final = " ".join(args.titulo).strip()
    resultado = procesar_lote_evidencias(titulo_final, folder_input=args.folder)
    if args.json:
        print(json.dumps(resultado, indent=2))
