#!/usr/bin/env python3
"""
Escaneo e Inventario Exhaustivo de Unidades Compartidas y Compartidos Conmigo
Genera el censo completo para posterior clasificación con TypeSafe Jev.
"""
import sys
import os
import json
sys.path.append('/root/.hermes/skills/productivity/google-workspace/scripts')
from google_api import build_service

SHARED_DRIVES = [
    {"name": "VISITA ENRUTA", "id": "0AEmsOxynjqy5Uk9PVA", "target": "01_CONTRATO_ENRUTA_1668"},
    {"name": "SEMAFORIZACION ELECTRONICA", "id": "0AK9QF_WkrKmVUk9PVA", "target": "02_SEMAFORIZACION_ELECTRONICA_E_INVENTARIO"},
    {"name": "INFORMACION CENTRALES DE TRAFICO", "id": "0ADKzCwJPDu4PUk9PVA", "target": "03_CENTRALES_DE_TRAFICO_Y_SISTEMAS"},
    {"name": "PLANEAMIENTO DE TRAFICO_2026", "id": "0AN4nki9FAbAdUk9PVA", "target": "04_PLANEAMIENTO_DE_TRAFICO"},
    {"name": "PROYECTO 100 PLANEAMIENTO", "id": "0AEHIUjBUt4NnUk9PVA", "target": "04_PLANEAMIENTO_DE_TRAFICO"},
    {"name": "VIDEOS PLANEAMIENTO 2024", "id": "0AE1XeuMX02rQUk9PVA", "target": "04_PLANEAMIENTO_DE_TRAFICO"},
    {"name": "Otros", "id": "0AF5DqDreI2RaUk9PVA", "target": "05_ENTES_DE_CONTROL_Y_LIQUIDACIONES"}
]

def escanear():
    service = build_service('drive', 'v3')
    inventario_total = {
        "shared_drives": {},
        "shared_with_me": []
    }

    # 1. Escanear cada Unidad Compartida
    print("=== ESCANEANDO UNIDADES COMPARTIDAS ===")
    for sd in SHARED_DRIVES:
        sd_name = sd["name"]
        sd_id = sd["id"]
        print(f"-> Escaneando: {sd_name} (ID: {sd_id})...")
        
        archivos_drive = []
        page_token = None
        while True:
            try:
                res = service.files().list(
                    corpora="drive",
                    driveId=sd_id,
                    includeItemsFromAllDrives=True,
                    supportsAllDrives=True,
                    pageSize=100,
                    pageToken=page_token,
                    fields="nextPageToken, files(id, name, mimeType, size, modifiedTime, webViewLink, parents)"
                ).execute()
                items = res.get("files", [])
                archivos_drive.extend(items)
                page_token = res.get("nextPageToken")
                if not page_token:
                    break
            except Exception as e:
                print(f"   [ERROR en {sd_name}]: {e}")
                break
        
        print(f"   Total encontrados en {sd_name}: {len(archivos_drive)}")
        inventario_total["shared_drives"][sd_name] = {
            "id": sd_id,
            "target_sugerido": sd["target"],
            "total_archivos": len(archivos_drive),
            "archivos": archivos_drive
        }

    # 2. Escanear Archivos y Carpetas Compartidos Conmigo (Movilidad / Semaforización)
    print("\n=== ESCANEANDO COMPARTIDOS CONMIGO (MOVILIDAD) ===")
    page_token = None
    shared_files = []
    while True:
        try:
            res = service.files().list(
                q="sharedWithMe = true and trashed = false",
                pageSize=100,
                pageToken=page_token,
                fields="nextPageToken, files(id, name, mimeType, size, modifiedTime, webViewLink, owners)"
            ).execute()
            items = res.get("files", [])
            shared_files.extend(items)
            page_token = res.get("nextPageToken")
            if not page_token or len(shared_files) >= 300:
                break
        except Exception as e:
            print(f"   [ERROR en sharedWithMe]: {e}")
            break

    print(f"   Total 'Compartidos Conmigo' recuperados: {len(shared_files)}")
    inventario_total["shared_with_me"] = shared_files

    # Guardar reporte JSON
    output_path = "/root/hermes-agent/censo_archivos_drive.json"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(inventario_total, f, indent=2, ensure_ascii=False)
    
    print(f"\n✅ Censo completo guardado exitosamente en: {output_path}")

    # Resumen rápido
    total_gral = sum(len(d["archivos"]) for d in inventario_total["shared_drives"].values()) + len(shared_files)
    print(f"📊 Total acumulado de archivos y carpetas identificados: {total_gral}")

if __name__ == '__main__':
    escanear()
