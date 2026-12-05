#!/usr/bin/env python3
"""
🧹 Barrido Final y Reclasificación Definitiva de Google Drive
Mueve los archivos de la raíz y de 06_POR_REVISAR_TEMPORAL a sus carpetas maestras permanentes.
"""

import sys
import os
import json
sys.path.append('/root/.hermes/skills/productivity/google-workspace/scripts')
from google_api import build_service

def resolver_carpetas_destino(service):
    """Resuelve los IDs de todas las carpetas destino en Mi Unidad."""
    destinos = {}

    # Carpetas fijas de Movilidad
    destinos["movilidad_supervision"] = "1QNgUKv59wsAj9RJisptASw7yZV_7uMRE"  # 04_Supervision_y_Contratacion
    destinos["movilidad_semaforizacion"] = "1aZRKDIH3cfir0Zi2xJ3Zqb6jxNgcUpRl"  # 02_SEMAFORIZACION
    destinos["movilidad_centrales"] = "1xiaoXm-3VhJKd_k4WHWHoPzz569iK4VP"  # 03_CENTRALES

    # Buscar otras carpetas maestras
    carpetas_buscar = [
        ("02_PROYECTOS_IA_Y_TECNOLOGIA", "proyectos_ia"),
        ("04_PERSONAL_Y_FINANZAS", "personal_finanzas"),
        ("99_HISTORICO_Y_ARCHIVADO", "historico_archivado"),
        ("06_POR_REVISAR_TEMPORAL", "por_revisar_temporal"),
        ("01_Documentos_Identidad_y_Personales", "personal_documentos"),
        ("03_Salud_y_Familia", "personal_familia")
    ]

    for cname, key in carpetas_buscar:
        try:
            res = service.files().list(
                q=f"name = '{cname}' and mimeType = 'application/vnd.google-apps.folder' and trashed = false",
                fields="files(id, name)"
            ).execute()
            files = res.get("files", [])
            if files:
                destinos[key] = files[0]["id"]
                print(f"📁 Encontrada '{cname}': ID = {files[0]['id']}")
            else:
                print(f"⚠️ No encontrada: '{cname}'")
        except Exception as e:
            print(f"Error buscando '{cname}': {e}")

    # Si falta la subcarpeta de descartes en histórico, crearla
    if "historico_archivado" in destinos:
        try:
            check_desc = service.files().list(
                q=f"'{destinos['historico_archivado']}' in parents and name = '_descartes_temporales' and trashed = false",
                fields="files(id)"
            ).execute()
            if check_desc.get("files"):
                destinos["descartes"] = check_desc["files"][0]["id"]
            else:
                res_desc = service.files().create(
                    body={
                        "name": "_descartes_temporales",
                        "mimeType": "application/vnd.google-apps.folder",
                        "parents": [destinos["historico_archivado"]]
                    },
                    supportsAllDrives=True,
                    fields="id"
                ).execute()
                destinos["descartes"] = res_desc.get("id")
                print(f"📁 Creada subcarpeta '_descartes_temporales': ID = {destinos['descartes']}")
        except Exception as e:
            print(f"Error en subcarpeta descartes: {e}")

    return destinos


def mover_archivo(service, file_id, file_name, old_parent_id, new_parent_id, destino_label):
    """Mueve un archivo cambiando su parent en Drive."""
    try:
        service.files().update(
            fileId=file_id,
            addParents=new_parent_id,
            removeParents=old_parent_id,
            supportsAllDrives=True
        ).execute()
        print(f"   ✅ Movido: '{file_name}' ➔ [{destino_label}]")
        return True
    except Exception as e:
        print(f"   ❌ Error moviendo '{file_name}': {e}")
        return False


def ejecutar_barrido():
    service = build_service('drive', 'v3')
    destinos = resolver_carpetas_destino(service)

    print("\n=== 1. LIMPIEZA DE ARCHIVOS SUELTOS EN LA RAIZ ===")
    res_root = service.files().list(
        q="'root' in parents and mimeType != 'application/vnd.google-apps.folder' and trashed = false",
        fields="files(id, name, mimeType)"
    ).execute()
    root_files = res_root.get("files", [])
    print(f"Archivos sueltos en raíz: {len(root_files)}")
    for rf in root_files:
        rname = rf["name"]
        rid = rf["id"]
        if "acta de reunión" in rname.lower() or "inventario" in rname.lower():
            mover_archivo(service, rid, rname, "root", destinos["movilidad_semaforizacion"], "02_SEMAFORIZACION")
        else:
            mover_archivo(service, rid, rname, "root", destinos["descartes"], "_descartes_temporales")

    print("\n=== 2. RECLASIFICACIÓN DE 06_POR_REVISAR_TEMPORAL ===")
    if "por_revisar_temporal" not in destinos:
        print("Error: No se encontró 06_POR_REVISAR_TEMPORAL")
        return

    temp_id = destinos["por_revisar_temporal"]
    res_temp = service.files().list(
        q=f"'{temp_id}' in parents and trashed = false",
        pageSize=100,
        fields="files(id, name, mimeType)"
    ).execute()
    temp_files = res_temp.get("files", [])
    print(f"Total elementos a reclasificar en 06_POR_REVISAR_TEMPORAL: {len(temp_files)}")

    for f in temp_files:
        fid = f["id"]
        name = f["name"]
        n_lower = name.lower()

        # A. Movilidad - Supervisión y Contratación de Jimmy
        if any(k in n_lower for k in ["contrato de prestación", "contrato de prestación", "designación de supervis", "designacion de supervis"]):
            mover_archivo(service, fid, name, temp_id, destinos["movilidad_supervision"], "04_Supervision_y_Contratacion")

        # B. Movilidad - Centrales de Tráfico SCALA / RTS
        elif any(k in n_lower for k in ["equipos conectados scala", "equipos scala"]):
            mover_archivo(service, fid, name, temp_id, destinos["movilidad_centrales"], "03_CENTRALES_TRAFICO")

        # C. Movilidad - Semaforización, Daños e Inventario
        elif any(k in n_lower for k in ["vandalizada", "spoa", "ordenestrabajo", "potenciaestimada", "reportes de daños", "diagnóstico.docx", "diagnóstico.docx"]):
            mover_archivo(service, fid, name, temp_id, destinos["movilidad_semaforizacion"], "02_SEMAFORIZACION_E_INVENTARIO")

        # D. Proyectos IA & Tecnología
        elif any(k in n_lower for k in ["benchmarking diplomados ia", "plan de trabajo con ia", "plan_medios_adultos_mayores"]):
            if "proyectos_ia" in destinos:
                mover_archivo(service, fid, name, temp_id, destinos["proyectos_ia"], "02_PROYECTOS_IA")

        # E. Personal - Salud y Familia (Tareas de los niños)
        elif any(k in n_lower for k in ["operraciones matematicas", "drácula", "dracula", "corte militar"]):
            if "personal_familia" in destinos:
                mover_archivo(service, fid, name, temp_id, destinos["personal_familia"], "03_Salud_y_Familia")

        # F. Personal - Documentos Personales y Legal
        elif any(k in n_lower for k in ["tutela", "formularios e-1"]):
            if "personal_documentos" in destinos:
                mover_archivo(service, fid, name, temp_id, destinos["personal_documentos"], "01_Documentos_Personales")

        # G. Descarte / Temporales / Sin título
        elif any(k in n_lower for k in ["sin título", "sin titulo", "título", "titulo", "recover", "wovtj3ok", "oplbr7vy"]):
            mover_archivo(service, fid, name, temp_id, destinos["descartes"], "_descartes_temporales")

        else:
            # Archivos que no coinciden explícitamente van a descartes históricos
            mover_archivo(service, fid, name, temp_id, destinos["descartes"], "_descartes_temporales")

    print("\n✅ ¡BARRIDO Y RECLASIFICACIÓN FINAL COMPLETADA CON ÉXITO!")

if __name__ == '__main__':
    ejecutar_barrido()
