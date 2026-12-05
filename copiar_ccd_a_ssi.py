#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
🏛️ Extracción y Copia de Insumos Canónicos de Corporación Colombia Digital (CCD)
Copia fielmente en Google Drive los informes finales, presentaciones, bases de datos
georreferenciadas y los Excels maestros de liquidación Lote 1 y Lote 2.
Destino: 06_SISTEMA_SEMAFORIZACION_INTELIGENTE_SSI / Corporacion Colombia Digital
"""

import sys
import os
import json
import time
from typing import Dict, Any, List

sys.path.append('/root/.hermes/skills/productivity/google-workspace/scripts')
from google_api import build_service

PARENT_SSI_ID = "1zqlvg4sPr66o0_DS1VS3zuqusfmEjX-B"
MAIN_FOLDER_NAME = "Corporacion Colombia Digital"

# Insumos canónicos exactos a copiar
ARCHIVOS_A_COPIAR = [
    # 1. Informes y Presentación Final
    {
        "subfolder": "01_Informes_y_Presentacion_Final",
        "id": "1iRW4OyfbJBXncsN6hokVWG1RrOdKtIrt",
        "name": "Informe Final Diagnostico Técnico-Financiero Liquidación de Contratos Firmado.pdf"
    },
    {
        "subfolder": "01_Informes_y_Presentacion_Final",
        "id": "1JNSyJmcviRyDf9YvDz-Zh1OSG_Whtph-",
        "name": "Informe Final Diagnostico Técnico-Financiero Liquidación de Contratos.pdf"
    },
    {
        "subfolder": "01_Informes_y_Presentacion_Final",
        "id": "14LVfdfBlHONkoEivZixKvA3mmEPoVyPR",
        "name": "Presentación Colombia Digital - Semaforización Inteligente.pdf"
    },
    {
        "subfolder": "01_Informes_y_Presentacion_Final",
        "id": "1ttkx33mKLDWjPeLc3GjqeeO2_vljXgNn",
        "name": "Informe Diagnóstico Técnico en Campo - Inventario Lote 1 y 2.pdf"
    },

    # 2. Bases de Datos e Inventario Definitivo en Excel
    {
        "subfolder": "02_Bases_de_Datos_Inventario_Excel",
        "id": "1f0Lkp5umzL8MILXm19KSqnSrh7spCWJU",
        "name": "INVENTARIO LOTE 1 DEFINITIVO.xlsx"
    },
    {
        "subfolder": "02_Bases_de_Datos_Inventario_Excel",
        "id": "113cDua0SN_KwcbzOScne1ijJ3uYTKqaA",
        "name": "INVENTARIO LOTE 2 DEFINITIVO.xlsx"
    },
    {
        "subfolder": "02_Bases_de_Datos_Inventario_Excel",
        "id": "1NKu-_rwQhMLkefejyeUVjoVihHA1nIY2",
        "name": "Informe inventario físico de elementos verificados en Lote 1 y Lote 2.pdf"
    },

    # 3. Georreferenciación y Capas GIS
    {
        "subfolder": "03_Georreferenciacion_y_Capas_GIS",
        "id": "1P_HcL0kqlD2rWvR80A6sqCYmwIlb3ur4",
        "name": "Lote 1.kmz"
    },
    {
        "subfolder": "03_Georreferenciacion_y_Capas_GIS",
        "id": "1v976WLJFQ2nkc0smtCPz477CDllBtlLY",
        "name": "Lote 2.kmz"
    },
    {
        "subfolder": "03_Georreferenciacion_y_Capas_GIS",
        "id": "17bZfBHjHS19T2VN648iWDJ5tHdePor_M",
        "name": "Lote1_FGDB.zip"
    },
    {
        "subfolder": "03_Georreferenciacion_y_Capas_GIS",
        "id": "1xLmSBhUle41ked-YwKlfTw87lfIKCqPV",
        "name": "Lote2_FGDB.zip"
    },
    {
        "subfolder": "03_Georreferenciacion_y_Capas_GIS",
        "id": "1tw9QDEtVggvhzVIT9qAHzZCaLG1-tRx5",
        "name": "Anexo 3 Desarrollo de la Herramienta de captura de información.pdf"
    },

    # 4. Resultados de Pruebas de Interoperabilidad
    {
        "subfolder": "04_Resultados_Pruebas_Interoperabilidad",
        "id": "1FZNOtldHsq59BpmAuDhbJtGBRbU7-nug",
        "name": "Informe de Pruebas de Interoperabilidad Sistema Semaforos Inteligente - Cali.pdf"
    },
    {
        "subfolder": "04_Resultados_Pruebas_Interoperabilidad",
        "id": "1-JM8LUzYgabd-YMVlmJv6cx28qNR8VAs",
        "name": "Respuestas Dudas Interoperabilidad.docx"
    }
]

def obtener_o_crear_carpeta(service, name: str, parent_id: str) -> str:
    res = service.files().list(
        q=f"'{parent_id}' in parents and name = '{name}' and mimeType = 'application/vnd.google-apps.folder' and trashed = false",
        fields="files(id, name)"
    ).execute()
    files = res.get("files", [])
    if files:
        return files[0]["id"]
    meta = {
        "name": name,
        "mimeType": "application/vnd.google-apps.folder",
        "parents": [parent_id]
    }
    f = service.files().create(body=meta, fields="id").execute()
    return f.get("id")

def copiar_archivo(service, file_id: str, new_name: str, target_folder_id: str) -> str:
    """Realiza una copia física nativa en Google Drive (propiedad de Jimmy)."""
    # Verificar si ya existe una copia con ese nombre en la carpeta
    check = service.files().list(
        q=f"'{target_folder_id}' in parents and name = '{new_name}' and trashed = false",
        fields="files(id, name)"
    ).execute()
    if check.get("files"):
        print(f"   ℹ️ Ya existe en destino: '{new_name}'")
        return check["files"][0]["id"]

    body = {
        "name": new_name,
        "parents": [target_folder_id]
    }
    copied_file = service.files().copy(
        fileId=file_id,
        body=body,
        supportsAllDrives=True,
        fields="id, name"
    ).execute()
    print(f"   ✅ Copiado fielmente: '{new_name}' (Nuevo ID propio: {copied_file.get('id')})")
    return copied_file.get("id")

def ejecutar():
    print("=== INICIANDO COPIA DE INSUMOS DE CORPORACIÓN COLOMBIA DIGITAL ===")
    service = build_service('drive', 'v3')

    # 1. Crear carpeta principal
    ccd_main_id = obtener_o_crear_carpeta(service, MAIN_FOLDER_NAME, PARENT_SSI_ID)
    print(f"📁 Carpeta Principal: {MAIN_FOLDER_NAME} (ID: {ccd_main_id})")

    # 2. Asegurar subcarpetas
    subfolders_map = {}
    sub_names = list(set(item["subfolder"] for item in ARCHIVOS_A_COPIAR))
    for s_name in sorted(sub_names):
        sf_id = obtener_o_crear_carpeta(service, s_name, ccd_main_id)
        subfolders_map[s_name] = sf_id
        print(f"   📂 Subcarpeta lista: {s_name} (ID: {sf_id})")

    # 3. Copiar cada insumo canónico
    copiados_ok = 0
    manifest_results = []
    print("\n--- EJECUTANDO COPIAS FÍSICAS NATIVAS ---")
    for idx, item in enumerate(ARCHIVOS_A_COPIAR, 1):
        target_subfolder_id = subfolders_map[item["subfolder"]]
        orig_id = item["id"]
        target_name = item["name"]
        print(f"[{idx}/{len(ARCHIVOS_A_COPIAR)}] Procesando: '{target_name}'...")
        try:
            new_id = copiar_archivo(service, orig_id, target_name, target_subfolder_id)
            if new_id:
                copiados_ok += 1
                manifest_results.append({
                    "name": target_name,
                    "subfolder": item["subfolder"],
                    "original_id": orig_id,
                    "new_id": new_id
                })
        except Exception as e:
            print(f"   ❌ Error al copiar '{target_name}': {e}")

    print(f"\n🎉 Misión Cumplida: {copiados_ok}/{len(ARCHIVOS_A_COPIAR)} archivos copiados con éxito como propiedad de Jimmy.")

    # Guardar manifiesto
    manifiesto = {
        "fecha": time.strftime("%Y-%m-%d %H:%M:%S"),
        "ccd_folder_id": ccd_main_id,
        "total_copiados": copiados_ok,
        "archivos": manifest_results
    }
    with open("/root/hermes-agent/manifiesto_copia_ccd.json", "w", encoding="utf-8") as f:
        json.dump(manifiesto, f, ensure_ascii=False, indent=2)
    print("Manifiesto guardado en /root/hermes-agent/manifiesto_copia_ccd.json")

if __name__ == "__main__":
    ejecutar()
