#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
📦 Mover Archivos Reales Propios a 06_SISTEMA_SEMAFORIZACION_INTELIGENTE_SSI
Mueve los documentos físicos originales de Jimmy Opayome (PDFs, Words, Excels, PPTs)
a 4 subcarpetas ordenadas dentro de la carpeta maestra SSI.
"""

import sys
import os
import json
from typing import Dict, Any, List

sys.path.append('/root/.hermes/skills/productivity/google-workspace/scripts')
from google_api import build_service

FOLDER_SSI_ID = "1zqlvg4sPr66o0_DS1VS3zuqusfmEjX-B"

SUBFOLDERS = {
    "01_Anexos_y_Contratos_Lote1_y_Lote2": None,
    "02_Informes_Incumplimiento_y_Entes_Control": None,
    "03_Visitas_de_Campo_y_Verificaciones": None,
    "04_Inventarios_y_Presentaciones": None
}

def asegurar_subcarpetas(service) -> Dict[str, str]:
    """Crea o busca las 4 subcarpetas dentro de 06_SISTEMA_SEMAFORIZACION_INTELIGENTE_SSI."""
    res = service.files().list(
        q=f"'{FOLDER_SSI_ID}' in parents and mimeType = 'application/vnd.google-apps.folder' and trashed = false",
        fields="files(id, name)"
    ).execute()
    existentes = {f["name"]: f["id"] for f in res.get("files", [])}

    subfolder_ids = {}
    for name in SUBFOLDERS.keys():
        if name in existentes:
            subfolder_ids[name] = existentes[name]
            print(f"📁 Subcarpeta ya existente: {name} ({subfolder_ids[name]})")
        else:
            meta = {
                "name": name,
                "mimeType": "application/vnd.google-apps.folder",
                "parents": [FOLDER_SSI_ID]
            }
            f = service.files().create(body=meta, fields="id").execute()
            subfolder_ids[name] = f["id"]
            print(f"✨ Creada subcarpeta: {name} ({subfolder_ids[name]})")

    return subfolder_ids

def clasificar_archivo_ssi(name: str) -> str:
    """Clasifica el archivo real en una de las 4 subcarpetas."""
    n = name.lower()

    # 1. Anexos y Contratos
    if any(k in n for k in ["anexo 1a", "anexo 1b", "anexo 25", "suministro ajustado", "contrato no. 4152.010.26.1.003", "modificatorio no", "alcance consecutivo 1b"]):
        return "01_Anexos_y_Contratos_Lote1_y_Lote2"

    # 2. Informes de Incumplimiento y Entes de Control
    if any(k in n for k in ["incumplimiento", "contraloria", "procuraduria", "acta de liquidaci", "convocatoria mesa virtual"]):
        return "02_Informes_Incumplimiento_y_Entes_Control"

    # 3. Visitas de Campo y Verificaciones
    if any(k in n for k in ["visita de campo", "visita bodega", "verificación ssi", "verificacion ssi", "informe de verificación", "informe parcial visita", "pruebas conectividad", "verificación elementos", "cable multicolor", "evidencia_c14", "c16 k70 ssi"]):
        return "03_Visitas_de_Campo_y_Verificaciones"

    # 4. Inventarios, Presentaciones y Estados
    if any(k in n for k in ["inventario lote 2", "intersecciones ssi", "necesidades ssi", "afectaciones x interseccion", "propuesta de recorridos", "presentación ssi", "presentacion ssi", "semaforizacion inteligente", "avance proyecto lote 1", "estado de intersecciones", "cali inteligente"]):
        return "04_Inventarios_y_Presentaciones"

    # Default
    return "04_Inventarios_y_Presentaciones"

def recolectar_archivos_reales(service) -> List[Dict[str, Any]]:
    """Busca los archivos reales de Jimmy en Mi Unidad sobre SSI (excluyendo accesos directos y trading)."""
    query = "trashed = false and 'me' in owners"
    page_token = None
    candidatos = []

    # Ignorar carpetas y trading
    palabras_clave = ["ssi", "inteligente", "lote 2", "lote 1", "consorcio"]
    ignorar = ["session_", "sniper_", "linear_regression", "matineta", "trading", ".py"]

    while True:
        res = service.files().list(
            q=query,
            pageSize=100,
            pageToken=page_token,
            fields="nextPageToken, files(id, name, mimeType, parents, size, modifiedTime)"
        ).execute()

        for f in res.get("files", []):
            mime = f.get("mimeType", "")
            name = f.get("name", "")
            n_lower = name.lower()

            # Solo archivos reales (no carpetas ni accesos directos)
            if mime in ["application/vnd.google-apps.folder", "application/vnd.google-apps.shortcut"]:
                continue

            # Omitir trading o scripts de desarrollo
            if any(ign in n_lower for ign in ignorar):
                continue

            # Coincidencia con SSI
            if any(k in n_lower for k in palabras_clave):
                candidatos.append(f)

        page_token = res.get("nextPageToken")
        if not page_token:
            break

    print(f"Total archivos reales propios recolectados: {len(candidatos)}")
    return candidatos

def mover_archivos():
    service = build_service('drive', 'v3')
    subfolders = asegurar_subcarpetas(service)
    archivos = recolectar_archivos_reales(service)

    movidos = {k: 0 for k in subfolders.keys()}

    print("\n=== MOVIENDO ARCHIVOS REALES A LAS SUBCARPETAS DE SSI ===")
    for idx, f in enumerate(archivos, 1):
        f_id = f["id"]
        f_name = f["name"]
        parents = f.get("parents", [])

        sub_dest = clasificar_archivo_ssi(f_name)
        target_id = subfolders[sub_dest]

        # Si ya está en esa subcarpeta, omitir
        if target_id in parents:
            print(f"[{idx}/{len(archivos)}] ℹ️ Ya en destino: '{f_name}'")
            continue

        # Mover agregando nuevo padre y quitando padres antiguos
        try:
            prev_parents_str = ",".join(parents) if parents else ""
            service.files().update(
                fileId=f_id,
                addParents=target_id,
                removeParents=prev_parents_str,
                fields="id, parents"
            ).execute()
            print(f"[{idx}/{len(archivos)}] 🚚 Movido: '{f_name}' ➔ {sub_dest}")
            movidos[sub_dest] += 1
        except Exception as e:
            print(f"[{idx}/{len(archivos)}] ❌ Error al mover '{f_name}': {e}")

    print("\n=== RESUMEN DE ARCHIVOS REALES MOVIDOS ===")
    for k, v in movidos.items():
        print(f"📂 {k}: {v} archivos")
    print(f"Total general movidos: {sum(movidos.values())}")

if __name__ == "__main__":
    mover_archivos()
