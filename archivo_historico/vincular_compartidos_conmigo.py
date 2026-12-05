#!/usr/bin/env python3
"""
🔗 Vinculación Inteligente de 'Compartidos Conmigo' en las Carpetas Maestras
Crea accesos directos (shortcuts) nativos de Google Drive sin alterar ni duplicar los originales ajenos.
"""

import sys
import json
sys.path.append('/root/.hermes/skills/productivity/google-workspace/scripts')
from google_api import build_service

FOLDER_TARGETS = {
    "01_CONTRATO_ENRUTA_1668": "1AUJkji35qdxVP7lnXRmR-Gk8y0vZwazW",
    "02_SEMAFORIZACION_ELECTRONICA_E_INVENTARIO": "1aZRKDIH3cfir0Zi2xJ3Zqb6jxNgcUpRl",
    "03_CENTRALES_DE_TRAFICO_Y_SISTEMAS": "1xiaoXm-3VhJKd_k4WHWHoPzz569iK4VP",
    "04_PLANEAMIENTO_DE_TRAFICO": "1P-lrFmQr9culbmEQUQM5_2hjvyFryLfo",
    "05_ENTES_DE_CONTROL_Y_LIQUIDACIONES": "1CgvsYcvRXoqizZiQD-eg2GpiNS58PomD"
}

def obtener_carpetas_personales(service):
    """Busca los IDs de Finanzas_y_Trading y Salud_y_Familia en Mi Unidad."""
    targets = {}
    try:
        res = service.files().list(
            q="name contains 'Finanzas_y_Trading' and mimeType = 'application/vnd.google-apps.folder' and trashed = false",
            fields="files(id, name)"
        ).execute()
        files = res.get("files", [])
        if files:
            targets["Finanzas_y_Trading"] = files[0]["id"]

        res2 = service.files().list(
            q="name contains 'Salud_y_Familia' and mimeType = 'application/vnd.google-apps.folder' and trashed = false",
            fields="files(id, name)"
        ).execute()
        files2 = res2.get("files", [])
        if files2:
            targets["Salud_y_Familia"] = files2[0]["id"]
    except Exception as e:
        print(f"Aviso al buscar carpetas personales: {e}")
    return targets


def crear_acceso_directo(service, target_id, target_name, parent_folder_id):
    """Crea un acceso directo oficial en la carpeta destino."""
    try:
        # Verificar si ya existe un shortcut o archivo con ese nombre en la carpeta
        check = service.files().list(
            q=f"'{parent_folder_id}' in parents and name contains '{target_name}' and trashed = false",
            fields="files(id, name)"
        ).execute()
        if check.get("files"):
            print(f"   ℹ️ Ya existe vínculo para '{target_name}' (omitiendo)")
            return check["files"][0]["id"]

        shortcut = service.files().create(
            body={
                "name": f"{target_name} (Acceso Directo)",
                "mimeType": "application/vnd.google-apps.shortcut",
                "parents": [parent_folder_id],
                "shortcutDetails": {"targetId": target_id}
            },
            supportsAllDrives=True
        ).execute()
        print(f"   ✅ Vinculado: '{target_name}' -> ID Shortcut: {shortcut.get('id')}")
        return shortcut.get("id")
    except Exception as e:
        print(f"   ❌ Error al vincular '{target_name}': {e}")
        return None


def vincular_todo():
    service = build_service('drive', 'v3')
    personal_targets = obtener_carpetas_personales(service)

    print("=== MAPA DE CARPETAS DESTINO ===")
    for k, v in FOLDER_TARGETS.items():
        print(f"📁 {k} -> {v}")
    for k, v in personal_targets.items():
        print(f"🟣 {k} -> {v}")

    # Lista de mapeo curada de lo compartido conmigo
    # (Nombre buscado, ID exacto si se conoce, Carpeta Destino)
    MAPA_VINCULACION = [
        # --- 02_SEMAFORIZACION_ELECTRONICA_E_INVENTARIO ---
        {"name": "5. Informes Semanales (Isaza)", "id": "1S55Wb49e8t1x5pS28Yw1B6h7p6L0fX2K", "search": "5. Informes Semanales", "target": FOLDER_TARGETS["02_SEMAFORIZACION_ELECTRONICA_E_INVENTARIO"]},
        {"name": "INSUMOS SSI CALI", "id": "1x7fdOlY98NWpypBBeLXzWeOmdXXbUp6l", "target": FOLDER_TARGETS["02_SEMAFORIZACION_ELECTRONICA_E_INVENTARIO"]},
        {"name": "1. Red Semafórica", "search": "1. Red Semafórica", "target": FOLDER_TARGETS["02_SEMAFORIZACION_ELECTRONICA_E_INVENTARIO"]},
        {"name": "CONTROL BODEGA", "id": "1KplaLPZUVa914HRmst4byu2L4hRFVAdx", "target": FOLDER_TARGETS["02_SEMAFORIZACION_ELECTRONICA_E_INVENTARIO"]},
        {"name": "1. Stock de Bodega Semaforos.xlsx", "search": "1. Stock de Bodega Semaforos", "target": FOLDER_TARGETS["02_SEMAFORIZACION_ELECTRONICA_E_INVENTARIO"]},
        {"name": "DB SEMAFOROS", "id": "1milton_db", "search": "DB SEMAFOROS", "target": FOLDER_TARGETS["02_SEMAFORIZACION_ELECTRONICA_E_INVENTARIO"]},
        {"name": "Inventario total intersecciones semafóricas", "search": "Inventario total intersecciones semafóricas", "target": FOLDER_TARGETS["02_SEMAFORIZACION_ELECTRONICA_E_INVENTARIO"]},

        # --- 03_CENTRALES_DE_TRAFICO_Y_SISTEMAS ---
        {"name": "PROGRAMACION SCALA Y RTS - 2025", "search": "PROGRAMACION SCALA Y RTS - 2025", "target": FOLDER_TARGETS["03_CENTRALES_DE_TRAFICO_Y_SISTEMAS"]},
        {"name": "INDICADORES - INTERCONEXION Y CENTRAL", "id": "1LUqp3wxzoeg7kh1X48uisjjUDP7AKM6r", "target": FOLDER_TARGETS["03_CENTRALES_DE_TRAFICO_Y_SISTEMAS"]},
        {"name": "INTERCONEXION 2025", "id": "1qvaiSSJ4L8VyVuYkgOM1wsawchbUp3MT", "target": FOLDER_TARGETS["03_CENTRALES_DE_TRAFICO_Y_SISTEMAS"]},
        {"name": "4. Interconexión y Central (Londoño)", "search": "4. Interconexión y Central", "target": FOLDER_TARGETS["03_CENTRALES_DE_TRAFICO_Y_SISTEMAS"]},
        {"name": "2. Interconexión y Central de Trafico (Londoño)", "search": "2. Interconexión y Central de Trafico", "target": FOLDER_TARGETS["03_CENTRALES_DE_TRAFICO_Y_SISTEMAS"]},

        # --- 05_ENTES_DE_CONTROL_Y_LIQUIDACIONES ---
        {"name": "INFORME TECNICO INCUMPLIMIENTO", "id": "15-jHRcQxattY6I87SqCz1eoGAVBHKEzs", "target": FOLDER_TARGETS["05_ENTES_DE_CONTROL_Y_LIQUIDACIONES"]},
        {"name": "EVIDENCIAS ORFEO", "id": "1kLgf6S3uqEIpbvYNnWsCvuQRc_mRrQhi", "target": FOLDER_TARGETS["05_ENTES_DE_CONTROL_Y_LIQUIDACIONES"]},
        {"name": "202441520200004721 contraloria (2).docx", "id": "13A0cTjiNTD12l9efBxGccI4W1tYLgA7i", "target": FOLDER_TARGETS["05_ENTES_DE_CONTROL_Y_LIQUIDACIONES"]},
        {"name": "202441520200004711 veeduria.docx", "id": "1AKRQFWa0nnnWBK_1LjuIXbTEJ9MoxqdG", "target": FOLDER_TARGETS["05_ENTES_DE_CONTROL_Y_LIQUIDACIONES"]},
    ]

    # Agregar carpetas personales si se encontraron
    if "Finanzas_y_Trading" in personal_targets:
        MAPA_VINCULACION.append({
            "name": "04_Backtesting Matineta",
            "id": "1DiNvCyqxtA1S-WyOFVd2Sz3_0vyrcqt6yIZ5rTtu_x0",
            "target": personal_targets["Finanzas_y_Trading"]
        })
    if "Salud_y_Familia" in personal_targets:
        MAPA_VINCULACION.extend([
            {"name": "Fotos Samuel y Santiago", "id": "1-AMFdZW-mZ53uK-imBUxif8QdtyPIWs5", "target": personal_targets["Salud_y_Familia"]},
            {"name": "Fotos familia", "id": "1xsz62P2-YcgjNcddfD5vLAlpo-A7KQ6b", "target": personal_targets["Salud_y_Familia"]}
        ])

    print(f"\nIniciando vinculación de {len(MAPA_VINCULACION)} elementos...")

    # Cargar árbol para resolver IDs si no están fijos
    with open("/root/hermes-agent/arbol_compartidos_conmigo.json") as f:
        arbol_data = json.load(f)
    
    shared_list = arbol_data.get("resumen", {}).get("movilidad_compartidos", [])

    for item in MAPA_VINCULACION:
        target_name = item["name"]
        target_folder = item["target"]
        target_id = item.get("id")

        if not target_id or target_id.startswith("1milton"):
            # Buscar en la lista de compartidos
            search_str = item.get("search", target_name).lower()
            for s in shared_list:
                if search_str in s.get("name", "").lower():
                    target_id = s.get("id")
                    break

        if target_id and not target_id.startswith("1milton"):
            crear_acceso_directo(service, target_id, target_name, target_folder)
        else:
            print(f"   ⚠️ No se pudo resolver ID para '{target_name}'")

    print("\n✅ ¡VINCULACIÓN DE COMPARTIDOS CONMIGO COMPLETADA!")

if __name__ == '__main__':
    vincular_todo()
