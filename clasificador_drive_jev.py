#!/usr/bin/env python3
"""
🧠 Clasificador Inteligente de Google Drive con TypeSafe JEV 1.13
Analiza el censo de archivos y determina la carpeta destino (01 a 05) y la acción requerida.
"""

import sys
import os
import json
import time
from typing import Dict, Any, List

sys.path.append('/root/hermes-agent/CORE_PERMANENTE/orquestador')
from jev_client import decidir

QUESTIONS_CURATOR = {
    "carpeta_destino": {
        "type": "choice",
        "instructions": "¿A cuál de las 5 Carpetas Maestras de Movilidad debe asignarse este archivo?",
        "criteria": {
            "01_CONTRATO_ENRUTA_1668": "Contrato 1668-2026 de gerencia integral, pliegos, resoluciones, análisis del sector, precios unitarios de bolsa de mantenimiento, cuadros comparativos, estudios previos de ENRUTA.",
            "02_SEMAFORIZACION_ELECTRONICA_E_INVENTARIO": "Equipos controladores (Siemens SX, C900V, Solutraffic), stock de bodega, seriales 2026, vandalismo, hurto, cuadrillas de terreno.",
            "03_CENTRALES_DE_TRAFICO_Y_SISTEMAS": "Centrales de tráfico SCALA y RTS, protocolos OCIT, Decreto 0662 de 2021, fibra óptica, redes dedicadas, cámaras e interconexión.",
            "04_PLANEAMIENTO_DE_TRAFICO": "Aforos, corredores, tiempos semafóricos, estudios viales de planeamiento. NOTA: Proyecto 100 queda excluido.",
            "05_ENTES_DE_CONTROL_Y_LIQUIDACIONES": "Liquidación de contratos anteriores Lotes 1 y 2 (CCD), oficios de Contraloría, Personería, auditorías o requerimientos judiciales.",
            "DESCARTAR_O_HISTORICO": "Archivos temporales, Thumbs.db, copias duplicadas antiguas marcadas con (1)(2)(7), zips residuales o borradores vacíos."
        }
    },
    "es_version_canonica": {
        "type": "noul",
        "instructions": "¿Este archivo representa una versión oficial, definitiva o insumo canónico (frente a un borrador o copia duplicada)?"
    }
}


def filtrar_basura_obvia(name: str) -> bool:
    """Detecta archivos de sistema o basura técnica obvia."""
    n_lower = name.lower()
    if n_lower in ["thumbs.db", ".ds_store", "desktop.ini"]:
        return True
    if n_lower.endswith(".tmp") or n_lower.endswith(".bak"):
        return True
    return False


def procesar_censo():
    censo_path = "/root/hermes-agent/censo_archivos_drive.json"
    if not os.path.exists(censo_path):
        print(f"Error: no existe {censo_path}")
        sys.exit(1)

    with open(censo_path, "r", encoding="utf-8") as f:
        censo = json.load(f)

    # Recolectar candidatos
    candidatos = []

    # 1. Archivos en VISITA ENRUTA (59)
    for a in censo["shared_drives"].get("VISITA ENRUTA", {}).get("archivos", []):
        candidatos.append({**a, "origen": "SHARED_DRIVE:VISITA ENRUTA"})

    # 2. Documentos y carpetas clave en SEMAFORIZACION ELECTRONICA
    for a in censo["shared_drives"].get("SEMAFORIZACION ELECTRONICA", {}).get("archivos", []):
        mime = a.get("mimeType", "")
        name = a.get("name", "")
        # Filtrar solo carpetas, spreadsheets, pdfs y docs importantes
        if any(t in mime for t in ["folder", "spreadsheet", "pdf", "document", "sheet"]) or "precio" in name.lower() or "serial" in name.lower():
            candidatos.append({**a, "origen": "SHARED_DRIVE:SEMAFORIZACION ELECTRONICA"})

    # 3. INFORMACION CENTRALES DE TRAFICO
    for a in censo["shared_drives"].get("INFORMACION CENTRALES DE TRAFICO", {}).get("archivos", []):
        candidatos.append({**a, "origen": "SHARED_DRIVE:CENTRALES"})

    # 4. Compartidos conmigo clave
    for a in censo.get("shared_with_me", []):
        name = a.get("name", "").lower()
        if any(k in name for k in ["enruta", "precio", "semafor", "contralor", "serial", "bodega", "lote", "intersecc", "scala", "rts", "vandalismo"]):
            candidatos.append({**a, "origen": "SHARED_WITH_ME"})

    print(f"Total candidatos de alto valor seleccionados para evaluación JEV: {len(candidatos)}")

    manifiesto = {
        "fecha": time.strftime("%Y-%m-%d %H:%M:%S"),
        "total_evaluados": len(candidatos),
        "carpetas": {
            "01_CONTRATO_ENRUTA_1668": [],
            "02_SEMAFORIZACION_ELECTRONICA_E_INVENTARIO": [],
            "03_CENTRALES_DE_TRAFICO_Y_SISTEMAS": [],
            "04_PLANEAMIENTO_DE_TRAFICO": [],
            "05_ENTES_DE_CONTROL_Y_LIQUIDACIONES": [],
            "DESCARTAR_O_HISTORICO": []
        }
    }

    inicio_t = time.time()
    costo_acum_cop = 0.0

    for idx, item in enumerate(candidatos, 1):
        name = item.get("name", "")
        mime = item.get("mimeType", "")
        origen = item.get("origen", "")

        # Filtro de basura técnica obvia (0 tokens)
        if filtrar_basura_obvia(name) or "proyecto 100" in name.lower():
            manifiesto["carpetas"]["DESCARTAR_O_HISTORICO"].append({
                **item,
                "motivo_jev": "Descarte automático (basura técnica o proyecto excluido)"
            })
            continue

        # Consulta estructurada a TypeSafe JEV
        state = f"Archivo: '{name}' | MIME: '{mime}' | Origen: '{origen}'"
        resultado = decidir(state, QUESTIONS_CURATOR, timeout_sec=4.0)

        if resultado["success"]:
            answers = resultado["answers"]
            carpeta = answers.get("carpeta_destino", {}).get("choice", "02_SEMAFORIZACION_ELECTRONICA_E_INVENTARIO")
            conf = answers.get("carpeta_destino", {}).get("confidence", 0.0)
            es_canonica = answers.get("es_version_canonica", {}).get("noul", 0.5)
            costo_acum_cop += resultado.get("cost_cop", 0.0)
        else:
            # Fallback heurístico inteligente si JEV no responde
            if "enruta" in name.lower() or "1668" in name.lower() or "gerencia" in name.lower():
                carpeta = "01_CONTRATO_ENRUTA_1668"
            elif "scala" in name.lower() or "rts" in name.lower() or "central" in name.lower() or "ocit" in name.lower() or "red" in name.lower():
                carpeta = "03_CENTRALES_DE_TRAFICO_Y_SISTEMAS"
            elif "contralor" in name.lower() or "lote" in name.lower() or "liquidacion" in name.lower():
                carpeta = "05_ENTES_DE_CONTROL_Y_LIQUIDACIONES"
            elif "planeamiento" in name.lower() or "aforo" in name.lower():
                carpeta = "04_PLANEAMIENTO_DE_TRAFICO"
            else:
                carpeta = "02_SEMAFORIZACION_ELECTRONICA_E_INVENTARIO"
            conf = 0.5
            es_canonica = 0.5

        if carpeta not in manifiesto["carpetas"]:
            carpeta = "02_SEMAFORIZACION_ELECTRONICA_E_INVENTARIO"

        manifiesto["carpetas"][carpeta].append({
            "id": item.get("id"),
            "name": name,
            "mimeType": mime,
            "origen": origen,
            "webViewLink": item.get("webViewLink"),
            "confianza_jev": conf,
            "prob_canonica": es_canonica
        })

        if idx % 15 == 0 or idx == len(candidatos):
            print(f"[{idx}/{len(candidatos)}] Evaluado con JEV: '{name[:35]}' -> {carpeta} ({conf:.2f})")

    duracion = time.time() - inicio_t
    print(f"\n✅ Clasificación completada en {duracion:.2f}s | Costo estimado: ${costo_acum_cop:.2f} COP")

    # Guardar manifiesto
    out_manifiesto = "/root/hermes-agent/manifiesto_curacion_drive_jev.json"
    with open(out_manifiesto, "w", encoding="utf-8") as f:
        json.dump(manifiesto, f, indent=2, ensure_ascii=False)

    print(f"📋 Manifiesto guardado en: {out_manifiesto}")

    # Resumen
    print("\n=== RESUMEN DEL DICTAMEN DE JEV ===")
    for k, v in manifiesto["carpetas"].items():
        print(f"📂 {k}: {len(v)} archivos seleccionados")


if __name__ == '__main__':
    procesar_censo()
