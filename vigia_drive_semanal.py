#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
🛰️ VIGÍA DRIVE SEMANAL - Sentinel Incremental de Google Drive
Monitorea Unidades Compartidas y 'Compartidos conmigo' buscando archivos nuevos/modificados.
Clasifica con TypeSafe JEV 1.13 y reglas heurísticas de bajo costo, crea accesos directos
nativos en las 5 Carpetas Maestras de Jimmy Opayome y notifica ejecutivamente a Telegram.

Costo estimado: ~$2 a $5 COP por corrida semanal (~$0.0005 USD).
"""

import sys
import os
import json
import datetime
import argparse
import subprocess
from typing import Dict, Any, List, Optional

# Rutas de librerías oficiales en VPS
sys.path.append('/root/.hermes/skills/productivity/google-workspace/scripts')
sys.path.append('/root/hermes-agent/CORE_PERMANENTE/orquestador')

try:
    from google_api import build_service
except ImportError:
    build_service = None

try:
    from jev_client import decidir
except ImportError:
    decidir = None

STATE_FILE = "/root/hermes-agent/vigia_drive_estado.json"
CENSO_FILE = "/root/hermes-agent/censo_archivos_drive.json"

FOLDER_TARGETS = {
    "01_CONTRATO_ENRUTA_1668": "1AUJkji35qdxVP7lnXRmR-Gk8y0vZwazW",
    "02_SEMAFORIZACION_ELECTRONICA_E_INVENTARIO": "1aZRKDIH3cfir0Zi2xJ3Zqb6jxNgcUpRl",
    "03_CENTRALES_DE_TRAFICO_Y_SISTEMAS": "1xiaoXm-3VhJKd_k4WHWHoPzz569iK4VP",
    "04_PLANEAMIENTO_DE_TRAFICO": "1P-lrFmQr9culbmEQUQM5_2hjvyFryLfo",
    "05_ENTES_DE_CONTROL_Y_LIQUIDACIONES": "1CgvsYcvRXoqizZiQD-eg2GpiNS58PomD",
    "06_SISTEMA_SEMAFORIZACION_INTELIGENTE_SSI": "1zqlvg4sPr66o0_DS1VS3zuqusfmEjX-B"
}

# Unidades compartidas auditadas (PROYECTO 100 EXCLUIDO POR ORDEN EXPLÍCITA)
SHARED_DRIVES = [
    {"name": "VISITA ENRUTA", "id": "0AEmsOxynjqy5Uk9PVA", "default_folder": "01_CONTRATO_ENRUTA_1668"},
    {"name": "SEMAFORIZACION ELECTRONICA", "id": "0AK9QF_WkrKmVUk9PVA", "default_folder": "02_SEMAFORIZACION_ELECTRONICA_E_INVENTARIO"},
    {"name": "INFORMACION CENTRALES DE TRAFICO", "id": "0ADKzCwJPDu4PUk9PVA", "default_folder": "03_CENTRALES_DE_TRAFICO_Y_SISTEMAS"},
    {"name": "PLANEAMIENTO DE TRAFICO_2026", "id": "0AN4nki9FAbAdUk9PVA", "default_folder": "04_PLANEAMIENTO_DE_TRAFICO"},
    {"name": "Otros", "id": "0AF5DqDreI2RaUk9PVA", "default_folder": "05_ENTES_DE_CONTROL_Y_LIQUIDACIONES"}
]

JEV_QUESTIONS = {
    "carpeta_destino": {
        "type": "choice",
        "instructions": "¿A cuál de las 5 Carpetas Maestras de Movilidad de Jimmy Opayome pertenece este archivo nuevo?",
        "criteria": {
            "01_CONTRATO_ENRUTA_1668": "Contrato 1668-2026 de gerencia integral, actas de comité, pólizas, precios unitarios, anexos técnicos o cotizaciones de ENRUTA.",
            "02_SEMAFORIZACION_ELECTRONICA_E_INVENTARIO": "Seriales de controladores, stock de bodega, inventario de cruces, reportes semanales de Julián Isaza, reportes de cuadrillas o vandalismo.",
            "03_CENTRALES_DE_TRAFICO_Y_SISTEMAS": "Centrales SCALA, RTS, protocolos OCIT, conectividad de fibra óptica, cámaras, conmutadores o redes dedicadas.",
            "04_PLANEAMIENTO_DE_TRAFICO": "Aforos, estudios de tránsito, tiempos de semáforos, corredores de planeamiento. (PROYECTO 100 EXCLUIDO).",
            "05_ENTES_DE_CONTROL_Y_LIQUIDACIONES": "Contraloría, Personería, veedurías, respuestas a entes de control, liquidación de contratos CCD Lotes 1 y 2.",
            "DESCARTAR_O_HISTORICO": "Archivos temporales, borradores sin valor, duplicados obsoletos o archivos de sistema."
        }
    }
}

def cargar_estado() -> Dict[str, Any]:
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"Aviso al leer estado: {e}")
    return {"ultimo_escaneo": None, "archivos_procesados": {}}

def guardar_estado(estado: Dict[str, Any]):
    try:
        with open(STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(estado, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"Error guardando estado: {e}")

def sembrar_linea_base(service=None):
    """Inicializa el archivo de estado con el censo histórico para no re-procesar el pasado."""
    print("🌱 Sembrando línea base histórica en vigia_drive_estado.json...")
    estado = {"ultimo_escaneo": datetime.datetime.now().isoformat(), "archivos_procesados": {}}
    
    if os.path.exists(CENSO_FILE):
        try:
            with open(CENSO_FILE, "r", encoding="utf-8") as f:
                censo = json.load(f)
            
            # 1. Archivos en Shared Drives
            for sd_name, sd_data in censo.get("shared_drives", {}).items():
                for a in sd_data.get("archivos", []):
                    aid = a.get("id")
                    if aid:
                        estado["archivos_procesados"][aid] = {
                            "name": a.get("name"),
                            "accion": "LINEA_BASE_CENSO",
                            "origen": f"SharedDrive:{sd_name}",
                            "fecha": datetime.datetime.now().isoformat()
                        }
            
            # 2. Archivos en Shared With Me
            for a in censo.get("shared_with_me", []):
                aid = a.get("id")
                if aid:
                    estado["archivos_procesados"][aid] = {
                        "name": a.get("name"),
                        "accion": "LINEA_BASE_CENSO",
                        "origen": "SharedWithMe",
                        "fecha": datetime.datetime.now().isoformat()
                    }
            print(f"✅ Sembrados {len(estado['archivos_procesados'])} archivos históricos como línea base.")
        except Exception as e:
            print(f"Error procesando censo histórico: {e}")

    guardar_estado(estado)
    return estado

def es_descartable(item: Dict[str, Any]) -> bool:
    """Filtra carpetas internas, binarios de apps móviles o basura técnica."""
    mime = item.get("mimeType", "")
    name = item.get("name", "").lower()

    # Omitir carpetas (solo vinculamos archivos concretos: PDFs, Sheets, Docs, etc.)
    if mime == "application/vnd.google-apps.folder":
        return True

    # Omitir basura técnica y temporales
    if any(name.endswith(ext) for ext in [".tmp", ".bak", ".crdownload", ".part", ".lock"]):
        return True
    if name in ["thumbs.db", ".ds_store", "desktop.ini"]:
        return True

    # Omitir nombres genéricos o subproductos de compilación móvil
    if name in ["web", "android", "ios", "web_admin", "web admin", "fuente"]:
        return True
    if "untitled" in name or "sin título" in name:
        return True
    if "copia de magt04" in name:
        return True

    # Regla de oro de Jimmy: Proyecto 100 excluido
    if "proyecto 100" in name:
        return True

    return False

def clasificar_rapido(name: str, origen: str) -> Optional[str]:
    """Clasificación determinista de costo 0 para patrones conocidos."""
    n = name.lower()
    if any(k in n for k in ["enruta", "1668", "gerencia integral", "oficio 32p", "anexo 1", "cotizaciones"]):
        return "01_CONTRATO_ENRUTA_1668"
    if any(k in n for k in ["stock de bodega", "informes semanales", "insumos ssi", "db semaforos", "vandalismo", "seriales", "intersecciones"]):
        return "02_SEMAFORIZACION_ELECTRONICA_E_INVENTARIO"
    if any(k in n for k in ["scala", "rts", "ocit", "interconexi", "central de trafico", "fibra"]):
        return "03_CENTRALES_DE_TRAFICO_Y_SISTEMAS"
    if any(k in n for k in ["contralor", "veeduria", "liquidaci", "lote 1", "lote 2", "orfeo", "personeria"]):
        return "05_ENTES_DE_CONTROL_Y_LIQUIDACIONES"
    if any(k in n for k in ["aforo", "planeamiento", "tiempos"]):
        return "04_PLANEAMIENTO_DE_TRAFICO"
    return None

def clasificar_con_jev(name: str, mime: str, origen: str, default_folder: Optional[str] = None) -> str:
    """Clasifica mediante TypeSafe JEV 1.13 si no encajó en reglas rápidas."""
    fast = clasificar_rapido(name, origen)
    if fast:
        return fast

    if default_folder:
        return default_folder

    if decidir is None:
        return "02_SEMAFORIZACION_ELECTRONICA_E_INVENTARIO"

    state = f"Archivo: '{name}' | MIME: '{mime}' | Origen: '{origen}'"
    res = decidir(state, JEV_QUESTIONS, timeout_sec=4.0)
    if res.get("success"):
        return res["answers"].get("carpeta_destino", {}).get("choice", "02_SEMAFORIZACION_ELECTRONICA_E_INVENTARIO")
    return "02_SEMAFORIZACION_ELECTRONICA_E_INVENTARIO"

def crear_acceso_directo(service, target_id: str, target_name: str, parent_folder_id: str) -> Optional[str]:
    """Crea un acceso directo oficial en Google Drive si no existe ya."""
    try:
        check = service.files().list(
            q=f"'{parent_folder_id}' in parents and trashed = false and (name = '{target_name} (Acceso Directo)' or name = '{target_name}')",
            fields="files(id, name)"
        ).execute()
        if check.get("files"):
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
        return shortcut.get("id")
    except Exception as e:
        print(f"Error creando shortcut para '{target_name}': {e}")
        return None

def notificar_telegram(mensaje: str):
    """Envía notificación ejecutiva a Telegram usando el CLI oficial de Hermes."""
    hermes_bins = ["/usr/local/bin/hermes", "/root/.local/bin/hermes", "/usr/local/lib/hermes-agent/venv/bin/hermes"]
    bin_path = next((b for b in hermes_bins if os.path.exists(b)), None)
    if not bin_path:
        print("Aviso: No se encontró binario hermes para Telegram.")
        return

    try:
        subprocess.run([bin_path, "send", "--to", "telegram", mensaje], capture_output=True, text=True, timeout=20)
        print("Notificación transmitida a Telegram.")
    except Exception as e:
        print(f"Error enviando telegram: {e}")

def registrar_en_bitacora(nuevos_archivos: List[Dict[str, Any]]):
    """Anota los nuevos hallazgos en la bitácora diaria de Obsidian y sincroniza con Git."""
    hoy_str = datetime.datetime.now().strftime("%Y-%m-%d")
    vault_diario = f"/root/hermes-agent/obsidian_vault/01_Diario/{hoy_str}.md"
    hora_str = datetime.datetime.now().strftime("%H:%M")

    lineas = [f"\n### 🛰️ Vigía Semanal Drive ({hora_str})\n", "Se detectaron y vincularon nuevos insumos en las carpetas maestras:\n"]
    for a in nuevos_archivos:
        lineas.append(f"- **{a['name']}** ➔ Carpeta: `{a['carpeta']}` (Origen: {a['origen']})\n")

    try:
        os.makedirs(os.path.dirname(vault_diario), exist_ok=True)
        with open(vault_diario, "a", encoding="utf-8") as f:
            f.writelines(lineas)
        subprocess.run("cd /root/hermes-agent/obsidian_vault && git add . && git commit -m 'chore: log vigia drive semanal' && git push origin main", shell=True, capture_output=True, timeout=30)
    except Exception as e:
        print(f"Aviso al anotar en bitácora Obsidian: {e}")

def ejecutar_vigia(dias: int = 7, dry_run: bool = False):
    print(f"=== INICIANDO VIGÍA DRIVE (Ventana: últimos {dias} días) ===")
    if build_service is None:
        print("Error: build_service no disponible.")
        sys.exit(1)

    service = build_service('drive', 'v3')
    estado = cargar_estado()
    procesados = estado.setdefault("archivos_procesados", {})

    # Si el estado está vacío, sugerir sembrar
    if not procesados:
        print("⚠️ Estado vacío: inicializando línea base automáticamente...")
        estado = sembrar_linea_base(service)
        procesados = estado["archivos_procesados"]

    limite_dt = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=dias)
    limite_iso = limite_dt.isoformat()
    print(f"Buscando elementos modificados después de: {limite_iso}")

    candidatos = []

    # 1. Escaneo en Unidades Compartidas
    for sd in SHARED_DRIVES:
        sd_name = sd["name"]
        sd_id = sd["id"]
        try:
            res = service.files().list(
                corpora="drive",
                driveId=sd_id,
                includeItemsFromAllDrives=True,
                supportsAllDrives=True,
                q=f"modifiedTime > '{limite_iso}' and trashed = false",
                fields="files(id, name, mimeType, modifiedTime, webViewLink)"
            ).execute()
            items = res.get("files", [])
            for item in items:
                item["origen"] = f"Unidad: {sd_name}"
                item["default_folder"] = sd.get("default_folder")
                candidatos.append(item)
        except Exception as e:
            print(f"Error consultando unidad '{sd_name}': {e}")

    # 2. Escaneo en 'Compartidos conmigo'
    try:
        res = service.files().list(
            q=f"sharedWithMe = true and modifiedTime > '{limite_iso}' and trashed = false",
            fields="files(id, name, mimeType, modifiedTime, webViewLink)"
        ).execute()
        items = res.get("files", [])
        for item in items:
            item["origen"] = "Compartidos Conmigo"
            candidatos.append(item)
    except Exception as e:
        print(f"Error consultando 'Compartidos conmigo': {e}")

    print(f"Total modificaciones detectadas en el periodo: {len(candidatos)}")

    nuevos_vinculados = []

    for c in candidatos:
        file_id = c["id"]
        file_name = c["name"]
        mime = c.get("mimeType", "")
        origen = c.get("origen", "")
        default_folder = c.get("default_folder")

        # Omitir si ya fue procesado con anterioridad
        if file_id in procesados:
            continue

        # Filtro de archivos basura o descartables
        if es_descartable(c):
            procesados[file_id] = {"name": file_name, "accion": "DESCARTE", "fecha": datetime.datetime.now().isoformat()}
            continue

        # Clasificación
        carpeta_destino = clasificar_con_jev(file_name, mime, origen, default_folder)
        if carpeta_destino == "DESCARTAR_O_HISTORICO":
            procesados[file_id] = {"name": file_name, "accion": "DESCARTADO_JEV", "fecha": datetime.datetime.now().isoformat()}
            continue

        folder_id = FOLDER_TARGETS.get(carpeta_destino)
        if not folder_id:
            continue

        print(f"📍 Detectado archivo de valor: '{file_name}' ➔ Carpeta: {carpeta_destino}")

        if dry_run:
            print(f"   [DRY-RUN] Se crearía acceso directo en {carpeta_destino}")
            nuevos_vinculados.append({**c, "carpeta": carpeta_destino})
        else:
            shortcut_id = crear_acceso_directo(service, file_id, file_name, folder_id)
            if shortcut_id:
                print(f"   ✅ Shortcut creado con ID: {shortcut_id}")
                procesados[file_id] = {
                    "name": file_name,
                    "shortcut_id": shortcut_id,
                    "carpeta": carpeta_destino,
                    "fecha": datetime.datetime.now().isoformat()
                }
                nuevos_vinculados.append({**c, "carpeta": carpeta_destino, "shortcut_id": shortcut_id})

    # Guardar estado actualizado
    estado["ultimo_escaneo"] = datetime.datetime.now().isoformat()
    if not dry_run:
        guardar_estado(estado)

    # Notificaciones si hubo novedades
    if nuevos_vinculados:
        print(f"\n🎉 Total nuevos archivos vinculados: {len(nuevos_vinculados)}")
        if not dry_run:
            # Anotar en Obsidian
            registrar_en_bitacora(nuevos_vinculados)

            # Enviar Telegram a Jimmy
            lineas_msg = [
                "🛰️ *Hermes Vigía Drive - Novedades Semanales*",
                f"Se detectaron *{len(nuevos_vinculados)}* archivos nuevos en las unidades de la Secretaría:\n"
            ]
            for a in nuevos_vinculados[:8]:
                c_nom = a['carpeta'].replace('_', ' ')
                lineas_msg.append(f"• `{a['name']}`\n  ↳ 📁 *{c_nom}*")

            if len(nuevos_vinculados) > 8:
                lineas_msg.append(f"\n_...y {len(nuevos_vinculados) - 8} archivos adicionales vinculados._")

            notificar_telegram("\n".join(lineas_msg))
    else:
        print("\n✅ Sin nuevos archivos relevantes en este ciclo de vigía.")

def main():
    parser = argparse.ArgumentParser(description="Vigía Semanal de Google Drive")
    parser.add_argument("--dias", type=int, default=7, help="Días hacia atrás para escanear (default: 7)")
    parser.add_argument("--dry-run", action="store_true", help="Modo simulación sin crear atajos ni enviar alertas")
    parser.add_argument("--seed", action="store_true", help="Sembrar el estado con los 2.122 archivos del censo histórico")
    args = parser.parse_args()

    if args.seed:
        sembrar_linea_base()
    else:
        ejecutar_vigia(dias=args.dias, dry_run=args.dry_run)

if __name__ == "__main__":
    main()
