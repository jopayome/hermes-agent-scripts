#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
🧠 Creación y Poblado Inteligente de la Carpeta 06_SISTEMA_SEMAFORIZACION_INTELIGENTE_SSI
Utiliza TypeSafe JEV 1.13 para identificar y vincular todos los insumos históricos y técnicos
del Proyecto SSI (Sistema de Semaforización Inteligente) desde 2023 en Google Drive.
"""

import sys
import os
import json
import time
from typing import Dict, Any, List

sys.path.append('/root/.hermes/skills/productivity/google-workspace/scripts')
sys.path.append('/root/hermes-agent/CORE_PERMANENTE/orquestador')

from google_api import build_service
from jev_client import decidir

PARENT_MOVILIDAD_ID = "11nt6-eNXufUPXPCp6XaJAQxeKydhZan_"
FOLDER_NAME = "06_SISTEMA_SEMAFORIZACION_INTELIGENTE_SSI"
CENSO_FILE = "/root/hermes-agent/censo_archivos_drive.json"

JEV_QUESTIONS = {
    "es_insumo_ssi": {
        "type": "choice",
        "instructions": "¿Este archivo o carpeta forma parte relevante del Proyecto Sistema de Semaforización Inteligente (SSI / Cali Inteligente / Lote 2 / Modernización desde 2023)?",
        "criteria": {
            "VINCULAR_A_SSI": "Documentos técnicos, matrices de inventario físico SSI, especificaciones de Lote 2, cronogramas 2023, actas de entrega de Cali Inteligente, tipos de intersección o contratos de semaforización inteligente.",
            "DESCARTAR_O_IGNORAR": "Archivos no relacionados directamente con el proyecto SSI, basura técnica, temporales, o archivos de otros temas."
        }
    },
    "relevancia_tecnica": {
        "type": "noul",
        "instructions": "¿Qué tan relevante es este documento como insumo técnico o histórico del SSI (0.0 = irrelevante, 1.0 = canónico/imprescindible)?"
    }
}

def obtener_o_crear_carpeta_ssi(service) -> str:
    """Busca o crea la carpeta 06_SISTEMA_SEMAFORIZACION_INTELIGENTE_SSI en 01_MOVILIDAD_CALI_2026."""
    res = service.files().list(
        q=f"'{PARENT_MOVILIDAD_ID}' in parents and name = '{FOLDER_NAME}' and mimeType = 'application/vnd.google-apps.folder' and trashed = false",
        fields="files(id, name)"
    ).execute()
    files = res.get("files", [])
    if files:
        folder_id = files[0]["id"]
        print(f"📁 Carpeta existente encontrada: {FOLDER_NAME} (ID: {folder_id})")
        return folder_id

    metadata = {
        "name": FOLDER_NAME,
        "mimeType": "application/vnd.google-apps.folder",
        "parents": [PARENT_MOVILIDAD_ID]
    }
    folder = service.files().create(body=metadata, fields="id").execute()
    folder_id = folder.get("id")
    print(f"✨ Carpeta creada con éxito: {FOLDER_NAME} (ID: {folder_id})")
    return folder_id

def buscar_candidatos_ssi() -> List[Dict[str, Any]]:
    if not os.path.exists(CENSO_FILE):
        print(f"Error: {CENSO_FILE} no existe")
        sys.exit(1)

    with open(CENSO_FILE, "r", encoding="utf-8") as f:
        censo = json.load(f)

    candidatos = []
    palabras_clave = ["ssi", "inteligente", "lote 2", "consorcio", "cali inteligente", "anexo 1b", "anexo 25"]

    # Shared drives
    for sd_name, sd_data in censo.get("shared_drives", {}).items():
        if "PROYECTO 100" in sd_name:
            continue
        for a in sd_data.get("archivos", []):
            name = a.get("name", "").lower()
            if any(k in name for k in palabras_clave):
                candidatos.append({**a, "origen": f"SharedDrive:{sd_name}"})

    # Shared with me
    for a in censo.get("shared_with_me", []):
        name = a.get("name", "").lower()
        if any(k in name for k in palabras_clave):
            candidatos.append({**a, "origen": "SharedWithMe"})

    print(f"Total candidatos detectados para evaluación: {len(candidatos)}")
    return candidatos

def crear_acceso_directo(service, target_id: str, target_name: str, parent_id: str):
    try:
        check = service.files().list(
            q=f"'{parent_id}' in parents and trashed = false and (name = '{target_name} (Acceso Directo)' or name = '{target_name}')",
            fields="files(id, name)"
        ).execute()
        if check.get("files"):
            print(f"   ℹ️ Ya vinculado: '{target_name}'")
            return check["files"][0]["id"]

        shortcut = service.files().create(
            body={
                "name": f"{target_name} (Acceso Directo)",
                "mimeType": "application/vnd.google-apps.shortcut",
                "parents": [parent_id],
                "shortcutDetails": {"targetId": target_id}
            },
            supportsAllDrives=True
        ).execute()
        print(f"   ✅ Vinculado: '{target_name}' -> Shortcut ID: {shortcut.get('id')}")
        return shortcut.get("id")
    except Exception as e:
        print(f"   ❌ Error al vincular '{target_name}': {e}")
        return None

def ejecutar():
    print("=== INICIANDO ESTRUCTURACIÓN SSI CON TYPESAFE JEV ===")
    service = build_service('drive', 'v3')
    folder_ssi_id = obtener_o_crear_carpeta_ssi(service)

    candidatos = buscar_candidatos_ssi()

    # Deduplicar por ID
    vistos = set()
    unicos = []
    for c in candidatos:
        if c["id"] not in vistos:
            vistos.add(c["id"])
            unicos.append(c)

    print(f"Candidatos únicos a evaluar por JEV: {len(unicos)}")

    aprobados = []
    costo_total_cop = 0.0

    for idx, item in enumerate(unicos, 1):
        name = item.get("name", "")
        mime = item.get("mimeType", "")
        origen = item.get("origen", "")

        # Filtro directo si es exactamente la carpeta o anexo SSI conocido
        name_lower = name.lower()
        if name_lower in ["proyecto ssi", "cali inteligente"] or "anexo 1b" in name_lower or "inventario fisico ssi" in name_lower:
            print(f"[{idx}/{len(unicos)}] ⚡ FAST-PATH APROBADO: '{name}'")
            aprobados.append(item)
            continue

        state = f"Archivo: '{name}' | MIME: '{mime}' | Origen: '{origen}'"
        res = decidir(state, JEV_QUESTIONS, timeout_sec=4.0)

        if res.get("success"):
            answers = res["answers"]
            choice = answers.get("es_insumo_ssi", {}).get("choice", "DESCARTAR_O_IGNORAR")
            relevancia = answers.get("relevancia_tecnica", {}).get("noul", 0.0)
            costo_total_cop += res.get("cost_cop", 0.0)

            if choice == "VINCULAR_A_SSI" and relevancia >= 0.5:
                print(f"[{idx}/{len(unicos)}] 🧠 JEV APROBADO ({relevancia:.2f}): '{name}'")
                aprobados.append(item)
            else:
                print(f"[{idx}/{len(unicos)}] ⏭️ JEV OMITIDO ({choice}): '{name}'")
        else:
            # Fallback heurístico
            if "ssi" in name_lower or "inteligente" in name_lower:
                aprobados.append(item)

    print(f"\nTotal insumos aprobados para SSI: {len(aprobados)} (Costo JEV: ${costo_total_cop:.2f} COP)")

    # Materializar atajos en la carpeta SSI
    vinculados_exito = 0
    for a in aprobados:
        s_id = crear_acceso_directo(service, a["id"], a["name"], folder_ssi_id)
        if s_id:
            vinculados_exito += 1

    print(f"\n🎉 Finalizado con éxito: {vinculados_exito} insumos de SSI vinculados en {FOLDER_NAME} (ID: {folder_ssi_id})")

    # Guardar manifiesto local
    manifiesto = {
        "fecha": time.strftime("%Y-%m-%d %H:%M:%S"),
        "folder_ssi_id": folder_ssi_id,
        "total_vinculados": vinculados_exito,
        "archivos": [{"id": a["id"], "name": a["name"], "origen": a["origen"]} for a in aprobados]
    }
    with open("/root/hermes-agent/manifiesto_ssi_jev.json", "w", encoding="utf-8") as f:
        json.dump(manifiesto, f, ensure_ascii=False, indent=2)
    print("Manifiesto guardado en /root/hermes-agent/manifiesto_ssi_jev.json")

if __name__ == "__main__":
    ejecutar()
