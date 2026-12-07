#!/usr/bin/env python3
"""
sincronizar_vault_drive.py - Sincronizador Automático Vault Obsidian <-> Google Drive
Mantiene la réplica de Google Drive ('hermes-notes-vault': 1Cg3N_s90oOkpmLzfhqFuTNy_36Emd0yB)
completamente al día con los cambios del Obsidian Vault en local/VPS para la tablet TCL y móviles.
"""

import os
import sys
import json
import hashlib
import argparse
import subprocess
import mimetypes
from pathlib import Path
from typing import Optional, Dict, Any, List

# Ruta a scripts de Google Workspace en VPS
WORKSPACE_SCRIPTS = "/root/.hermes/skills/productivity/google-workspace/scripts"
if os.path.exists(WORKSPACE_SCRIPTS) and WORKSPACE_SCRIPTS not in sys.path:
    sys.path.append(WORKSPACE_SCRIPTS)

VAULT_DIR = "/root/hermes-agent/obsidian_vault"
if not os.path.exists(VAULT_DIR):
    VAULT_DIR = "/Users/jimmyopayome/Documents/hermes-notes-vault"

# Mapeo oficial de los 6 Pilares en Google Drive dentro de 'hermes-notes-vault' (1Cg3N_s90oOkpmLzfhqFuTNy_36Emd0yB)
DRIVE_FOLDER_MAP: Dict[str, str] = {
    "": "1Cg3N_s90oOkpmLzfhqFuTNy_36Emd0yB",                         # Raíz del Vault

    # Pilar 01: Diario
    "01_Diario": "1iAvQiPrMYEr1SZ2sKvFyyaIxbyb0qCEk",

    # Pilar 02: Movilidad
    "02_Movilidad": "1LW-dGr3Uq8UVS_wVAbeQQs8gLAtyOQzz",
    "02_Movilidad/01_Contratos_y_Supervision": "11IvbMsGQDNuCjh9Vu2NciQo8XqQOx4AT",
    "02_Movilidad/01_Contratos_y_Supervision/_historico_informes": "1OafaKW58o48krKIP_3jDVdq0UA3UDVVR",
    "02_Movilidad/02_ENRUTA_WarRoom": "1PVJ_YlcQMXA-kIwijaI-13HLPsegzk78",
    "02_Movilidad/03_Cruces_e_Infraestructura": "1DYuzOWDc9FRm2fcx66ZW6m2-N_MSfCGO",
    "02_Movilidad/04_Vandalismo_y_Denuncias": "1aVQQvzdJpVwu5KVfsjE6dSps5TXZDEy0",

    # Pilar 03: Notas y Apuntes
    "03_Notas_y_Apuntes": "1GJFDHtQyymi1xUynJWOklwBchHeI6foQ",

    # Pilar 04: Homelab y Hardware
    "04_Homelab_y_Hardware": "11ZF4N68lAZIa3dV7qQYkAbXRMv_jYhQD",
    "04_Homelab_y_Hardware/01_Placa_H10_Microservidor": "1jgeOS1t7JK8h1BsU3rPXrx71skhPiqtZ",
    "04_Homelab_y_Hardware/02_Inventario_Cacharros": "1FrSSoZsnRVm7OJdUsC7m8ezxgf_Hxyf5",
    "04_Homelab_y_Hardware/03_Proyectos_Maker": "18RrhXphW2pdgeonPLQBdDhw7bEnaUyH8",
    "04_Homelab_y_Hardware/04_Red_y_Servidores": "1tF-EYQlhl8kyK26XYPMfufBDXrUy03lc",

    # Pilar 05: Hermes y Agentes
    "05_Hermes": "1LbTG0lw6ykDl_cc9CrsjWg7BZAIllpRi",
    "05_Hermes/01_Configuracion_y_Sistema": "1bYJDJ5Y0dS4ndg7MFt4UiUZeC0ZISS7T",
    "05_Hermes/02_Entregas_e_Informes": "1UCvt2JieZL04w8Ycogqbkf0x5BCFJUIZ",
    "05_Hermes/03_Manuales_y_Guias": "1vORCutkH-aJ-n5m0udqaZGKUZ1hvZRQ3",

    # Pilar 06: Bases de Conocimiento
    "06_Bases_de_Conocimiento": "1yA8xnQhgJBMAT3Gcneqq5F9bypiz-oo8",
    "06_Bases_de_Conocimiento/01_Google_Drive": "1v9XynGXWGUs9ZeuJ3qOXZg-JXRxvjEQo",
    "06_Bases_de_Conocimiento/02_NotebookLM": "1sxjpEBDOfpm4WTt8FfGH-jogvKpbNfNI",

    # Mapeos heredados por si algún script pasa ruta antigua
    "02_Contrato_Movilidad": "11IvbMsGQDNuCjh9Vu2NciQo8XqQOx4AT",
    "02_Contrato_Movilidad/ENRUTA_WarRoom": "1PVJ_YlcQMXA-kIwijaI-13HLPsegzk78",
    "04_Cruces_e_Infraestructura": "1DYuzOWDc9FRm2fcx66ZW6m2-N_MSfCGO",
    "05_Configuracion_Hermes": "1bYJDJ5Y0dS4ndg7MFt4UiUZeC0ZISS7T",
    "05_Entregas_Hermes": "1UCvt2JieZL04w8Ycogqbkf0x5BCFJUIZ",
}

# Cache en memoria de listado de archivos por carpeta en Drive para acelerar sincronizaciones
_FOLDER_CACHE: Dict[str, Dict[str, Dict[str, Any]]] = {}


def calcular_md5(ruta: Path) -> str:
    """Calcula el checksum MD5 de un archivo local en bloques de 64KB."""
    hasher = hashlib.md5()
    with open(ruta, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def obtener_servicio_drive():
    try:
        from google_api import build_service
        return build_service("drive", "v3")
    except Exception as e:
        print(f"❌ Error conectando a Google Drive API: {e}", file=sys.stderr)
        return None


def obtener_id_carpeta_drive(service, ruta_relativa_dir: str) -> str:
    """Devuelve el ID de carpeta en Google Drive para una ruta relativa dentro del vault."""
    norm = ruta_relativa_dir.strip("/").replace("\\", "/")
    if norm in DRIVE_FOLDER_MAP:
        return DRIVE_FOLDER_MAP[norm]

    partes = norm.split("/")
    parent_id = DRIVE_FOLDER_MAP[""]
    acumulado = ""

    for parte in partes:
        acumulado = f"{acumulado}/{parte}".strip("/")
        if acumulado in DRIVE_FOLDER_MAP:
            parent_id = DRIVE_FOLDER_MAP[acumulado]
            continue

        q = f"'{parent_id}' in parents and name = '{parte}' and mimeType = 'application/vnd.google-apps.folder' and trashed = false"
        res = service.files().list(q=q, fields="files(id, name)").execute()
        files = res.get("files", [])
        if files:
            folder_id = files[0]["id"]
        else:
            meta = {
                "name": parte,
                "mimeType": "application/vnd.google-apps.folder",
                "parents": [parent_id]
            }
            creada = service.files().create(body=meta, fields="id").execute()
            folder_id = creada["id"]

        DRIVE_FOLDER_MAP[acumulado] = folder_id
        parent_id = folder_id

    return parent_id


def obtener_archivos_en_carpeta(service, folder_id: str) -> Dict[str, Dict[str, Any]]:
    """Obtiene y cachea todos los archivos dentro de una carpeta de Drive."""
    if folder_id in _FOLDER_CACHE:
        return _FOLDER_CACHE[folder_id]

    archivos_map: Dict[str, Dict[str, Any]] = {}
    page_token = None
    while True:
        q = f"'{folder_id}' in parents and mimeType != 'application/vnd.google-apps.folder' and trashed = false"
        res = service.files().list(
            q=q,
            fields="nextPageToken, files(id, name, webViewLink, md5Checksum, modifiedTime)",
            pageSize=100,
            pageToken=page_token
        ).execute()
        for f in res.get("files", []):
            archivos_map[f["name"]] = f
        page_token = res.get("nextPageToken")
        if not page_token:
            break

    _FOLDER_CACHE[folder_id] = archivos_map
    return archivos_map


def sincronizar_archivo(service, ruta_completa_o_relativa: str, force: bool = False) -> Optional[Dict[str, Any]]:
    """Sube o actualiza un archivo individual en la carpeta correspondiente de Drive."""
    from googleapiclient.http import MediaFileUpload

    path_obj = Path(ruta_completa_o_relativa)
    if not path_obj.is_absolute():
        path_obj = Path(VAULT_DIR) / path_obj

    if not path_obj.exists() or path_obj.is_dir():
        return None

    try:
        rel_path = path_obj.relative_to(Path(VAULT_DIR))
    except ValueError:
        rel_path = Path(path_obj.name)

    rel_str = str(rel_path).replace("\\", "/")
    if rel_str.startswith(".git") or rel_str.startswith(".obsidian") or rel_str.startswith(".trash") or rel_str.startswith(".DS_Store"):
        return None

    # CANDADO DE CERO BASURA BINARIA: Solo sincronizar notas Markdown (.md) y texto ligero
    extensiones_prohibidas = {".pdf", ".docx", ".doc", ".xlsx", ".xls", ".pptx", ".ppt", ".zip", ".tar.gz", ".png", ".jpg", ".jpeg", ".mp4", ".m4a"}
    if path_obj.suffix.lower() in extensiones_prohibidas:
        return None

    nombre_archivo = path_obj.name
    dir_rel = str(rel_path.parent).replace("\\", "/")
    if dir_rel == ".":
        dir_rel = ""

    parent_folder_id = obtener_id_carpeta_drive(service, dir_rel)
    archivos_carpeta = obtener_archivos_en_carpeta(service, parent_folder_id)

    mime, _ = mimetypes.guess_type(str(path_obj))
    if not mime:
        if path_obj.suffix.lower() == ".md":
            mime = "text/markdown"
        else:
            mime = "text/plain"

    local_md5 = calcular_md5(path_obj)
    existente = archivos_carpeta.get(nombre_archivo)

    if existente:
        file_id = existente["id"]
        remote_md5 = existente.get("md5Checksum", "")
        if not force and remote_md5 and remote_md5 == local_md5:
            return {
                "status": "unchanged",
                "fileId": file_id,
                "name": nombre_archivo,
                "webViewLink": existente.get("webViewLink", f"https://drive.google.com/file/d/{file_id}/view?usp=drivesdk"),
                "folder": dir_rel or "Raíz"
            }

        media = MediaFileUpload(str(path_obj), mimetype=mime, resumable=True)
        updated = service.files().update(
            fileId=file_id,
            media_body=media,
            fields="id, name, webViewLink, md5Checksum, modifiedTime"
        ).execute()

        archivos_carpeta[nombre_archivo] = updated
        return {
            "status": "updated",
            "fileId": updated["id"],
            "name": updated.get("name", nombre_archivo),
            "webViewLink": updated.get("webViewLink", f"https://drive.google.com/file/d/{file_id}/view?usp=drivesdk"),
            "folder": dir_rel or "Raíz"
        }
    else:
        media = MediaFileUpload(str(path_obj), mimetype=mime, resumable=True)
        metadata = {
            "name": nombre_archivo,
            "parents": [parent_folder_id]
        }
        created = service.files().create(
            body=metadata,
            media_body=media,
            fields="id, name, webViewLink, md5Checksum, modifiedTime"
        ).execute()

        archivos_carpeta[nombre_archivo] = created
        return {
            "status": "created",
            "fileId": created["id"],
            "name": created.get("name", nombre_archivo),
            "webViewLink": created.get("webViewLink", f"https://drive.google.com/file/d/{created['id']}/view?usp=drivesdk"),
            "folder": dir_rel or "Raíz"
        }


def recolectar_archivos(origen: Path) -> List[Path]:
    """Recorre recursivamente un directorio recolectando archivos aptos para sincronización."""
    if origen.is_file():
        return [origen]

    encontrados = []
    extensiones_prohibidas = {".pdf", ".docx", ".doc", ".xlsx", ".xls", ".pptx", ".ppt", ".zip", ".tar.gz", ".png", ".jpg", ".jpeg", ".mp4", ".m4a"}
    for root, dirs, files in os.walk(origen, followlinks=False):
        dirs[:] = [d for d in sorted(dirs) if not d.startswith(".") and d not in [".git", ".obsidian", ".trash"] and not os.path.islink(os.path.join(root, d))]
        for f in sorted(files):
            if f.startswith("."):
                continue
            path_f = Path(root) / f
            if path_f.is_symlink():
                continue
            if path_f.suffix.lower() in extensiones_prohibidas:
                continue
            encontrados.append(path_f)
    return encontrados


def sincronizar_desde_git_diff(service, force: bool = False) -> List[Dict[str, Any]]:
    """Obtiene los archivos modificados en el último commit o staged y los sincroniza."""
    cmd = ["git", "-C", VAULT_DIR, "diff-tree", "-r", "--no-commit-id", "--name-only", "HEAD"]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=30)
        archivos = [line.strip() for line in proc.stdout.splitlines() if line.strip()]
    except Exception:
        cmd2 = ["git", "-C", VAULT_DIR, "status", "--porcelain"]
        proc2 = subprocess.run(cmd2, capture_output=True, text=True, timeout=30)
        archivos = [line[3:].strip() for line in proc2.stdout.splitlines() if line.strip()]

    resultados = []
    for rel in archivos:
        res = sincronizar_archivo(service, rel, force=force)
        if res:
            resultados.append(res)
    return resultados


def main():
    parser = argparse.ArgumentParser(description="Sincronizador Automático Obsidian <-> Google Drive")
    parser.add_argument("archivos", nargs="*", help="Archivos o directorios específicos para sincronizar a Drive")
    parser.add_argument("--all", "--vault", dest="sync_all", action="store_true", help="Sincronizar todo el Vault de Obsidian recursivamente")
    parser.add_argument("--git-diff", action="store_true", help="Sincronizar archivos del último commit de Git")
    parser.add_argument("--force", action="store_true", help="Forzar subida ignorando verificación MD5")
    parser.add_argument("--json", action="store_true", help="Salida en formato JSON estructurado")

    args = parser.parse_args()

    service = obtener_servicio_drive()
    if not service:
        print("❌ No se pudo inicializar Google Drive Service.", file=sys.stderr)
        sys.exit(1)

    archivos_a_procesar: List[Path] = []

    if args.sync_all:
        archivos_a_procesar.extend(recolectar_archivos(Path(VAULT_DIR)))

    for item in args.archivos:
        p = Path(item)
        if not p.is_absolute():
            p = Path(VAULT_DIR) / p
        if p.is_dir():
            archivos_a_procesar.extend(recolectar_archivos(p))
        elif p.is_file():
            archivos_a_procesar.append(p)

    vistos = set()
    archivos_unicos = []
    for p in archivos_a_procesar:
        if str(p) not in vistos:
            vistos.add(str(p))
            archivos_unicos.append(p)

    resultados: List[Dict[str, Any]] = []

    if args.git_diff:
        resultados.extend(sincronizar_desde_git_diff(service, force=args.force))

    for arch in archivos_unicos:
        res = sincronizar_archivo(service, str(arch), force=args.force)
        if res:
            resultados.append(res)

    if args.json:
        print(json.dumps(resultados, indent=2, ensure_ascii=False))
    else:
        if not resultados:
            print("ℹ️ No hubo archivos para sincronizar.")
            return

        creados = [r for r in resultados if r["status"] == "created"]
        actualizados = [r for r in resultados if r["status"] == "updated"]
        sin_cambios = [r for r in resultados if r["status"] == "unchanged"]

        print(f"\n📊 Sincronización Tri-Capa Vault Obsidian -> Google Drive ('hermes-notes-vault'):")
        print(f"   🟢 Archivos Nuevos Creados: {len(creados)}")
        print(f"   🔄 Archivos Actualizados: {len(actualizados)}")
        print(f"   ⚡ Archivos Verificados (Al Día / MD5 Idéntico): {len(sin_cambios)}")
        print(f"   📁 Total Procesados: {len(resultados)}\n")

        if creados:
            print("🟢 Creados:")
            for r in creados:
                print(f"   - {r['name']} ({r['folder']}) -> {r['webViewLink']}")
            print()

        if actualizados:
            print("🔄 Actualizados:")
            for r in actualizados:
                print(f"   - {r['name']} ({r['folder']}) -> {r['webViewLink']}")
            print()

        if len(resultados) <= 3 and not (creados or actualizados):
            for r in resultados:
                print(f"⚡ Al día: {r['name']} ({r['folder']}) -> {r['webViewLink']}")


if __name__ == "__main__":
    main()
