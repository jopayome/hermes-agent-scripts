#!/usr/bin/env python3
"""
Script de organización automática de la Carpeta 98 (98_PC_COORDINADOR) en Google Drive.
Mueve y clasifica archivos de Documents y Downloads hacia JimmyO_Archivos_Organizados_Movilidad.
"""
import sys
import os
import re
import time
from collections import defaultdict

sys.path.insert(0, '/root/.hermes/skills/productivity/google-workspace/scripts')
import google_api

TARGET_FOLDERS = {
    "trabajo_actual": "1P4aiM1JLMQZaDQzK-AXQFKjMY8UiN0Jc",
    "proyectos_activos": "1brv9faKE1-qvzOkrp42LXDtkklf5aJ0m",
    "reportes_informes": "1DezsonfE_jLGNyxLDtzETICU830hc0mA",
    "operaciones_diarias": "1vaZJ3fYXgxjwkZxJ-2lqqFQTp_E3c0yW",
    "doc_tecnica": "11ev1lb82GOLtb5GAfN_uHWf3xeHHADAA",
    "anexos_tecnicos": "1jfCXtbM1T5Avr_5fSFDRTYyBxrvBYZq0",
    "manuales_guias": "1jAG_iKk022D3q3kE7eN2vqMXB_qInOf5",
    "inventarios_equipos": "1wpXgZ9HB7-WyZ04z5O-_WO0dxguVSgLk",
    "admin_legal": "12Z0yRv7dLgsqOFFTvrEw7tdHsLpX5Jcy",
    "contratos_convenios": "1LhldxX-7rSzEuBQDzYRlIM722xtEWEK0",
    "oficios_comunicaciones": "1k1MmR3r3Dtnqhx1-H8jvcvQz73ESk_cW",
    "personal_actividades": "13KCMXuRqROQ3ic_kqnBC_EXv-kbLDABH",
    "legal_denuncias": "1s8qcTolj9Aqbw3MKhkX-b-E3thi8MDth",
    "evidencias_foto": "1G8qU0mPF_0nDYc50aLpE6IMWbrmTrF5L",
    "cruces_semaforicos": "1jfgnJ9Pa_VvhjclvhS8v5P3gkngTZud7",
    "foto_general": "1DTYLAANHkJh6ahc32POAkqR8rslBuUN-",
    "historico_referencia": "1f8dSCD0aURGR7N3M0cEvcVK1UULWiWLA",
    "descartar_temporal": "10CFJbAiaufeB-KexObX7oVWJwawGF4rw",
}

DOCUMENTS_ID = "14tnTamwekJ-BY-hGs5bzgQYxTnuNB6rH"
DOWNLOADS_ID = "1ub6RHRi8TXQAYIDXXejDdDuHxnRgUIRv"

# Carpetas en Documents que deben permanecer intactas según instrucciones del usuario
DOCUMENTS_KEEP = {
    "Archivos de Outlook",
    "GitHub",
    "Mis archivos de origen de datos",
    "Plantillas personalizadas de Office",
}

def get_drive():
    return google_api.build_service('drive', 'v3')

def move_item(drive, item_id, item_name, current_parent_id, target_parent_id, retries=3):
    for attempt in range(retries):
        try:
            drive.files().update(
                fileId=item_id,
                addParents=target_parent_id,
                removeParents=current_parent_id,
                fields='id, parents'
            ).execute()
            return True, None
        except Exception as e:
            if "rateLimitExceeded" in str(e) or "userRateLimitExceeded" in str(e):
                time.sleep(1.5 * (attempt + 1))
            else:
                if attempt == retries - 1:
                    return False, str(e)
                time.sleep(1)
    return False, "Max retries exceeded"

def classify_downloads_folder(name):
    n = name.strip()
    if n in ["C13 K23", "C13 K20", "C25 K5"]:
        return "cruces_semaforicos"
    if any(k in n for k in ["Cuota 4", "Cuota 04", "Cotizaciones"]):
        return "contratos_convenios"
    if any(k in n for k in ["2.1.1", "2.1.2", "2.1.3", "2.2"]):
        return "operaciones_diarias"
    if "2.3" in n:
        return "reportes_informes"
    if "Arbey" in n:
        return "personal_actividades"
    if "drive-download" in n:
        return "descartar_temporal"
    return "historico_referencia"

def classify_file(name):
    n = name.lower().strip()
    ext = os.path.splitext(n)[1]

    # 1. Descarte temporal (instaladores, temporales, comprobantes bancarios PSE/facturación)
    if ext in [".exe", ".msi", ".rdp", ".ini"]:
        return "descartar_temporal"
    if any(k in n for k in [
        "desktop.ini", "default.rdp", "tailscale", "setup", "comprobante_transferencia_pse",
        "comprobantepago", "mi cuenta de facturación", "grupos 3.html"
    ]):
        return "descartar_temporal"

    # 2. Cruces semafóricos y fotos de intersecciones
    # Patrones como C13 K23, C70 K5N, C2 K4, C54N A3N, etc.
    if re.search(r'\bc\d+([a-z])?\s+k\d+', n) or re.search(r'\bc\d+([a-z])?\s+a\d+', n):
        return "cruces_semaforicos"
    if "semáforo" in n or "semaforo" in n and ("evidencia" in n or "intersecc" in n):
        return "cruces_semaforicos"
    if ext in [".jpe", ".jpg", ".jpeg", ".png"]:
        if any(k in n for k in ["c15", "c2n", "c36", "c5", "c2", "c54", "c47", "c70", "c72"]):
            return "cruces_semaforicos"
        return "foto_general"

    # 3. Contratos, Cuentas de cobro, Supervisión, Certificaciones ARL/Seguridad Social
    if any(k in n for k in [
        "secop", "contrato", "cuota", "supervision", "supervisión", "arl", "cdp", "rpc",
        "afiliación", "afiliacion", "seguridad social", "cuentas de cobro", "ds-4152",
        "ds 1ra", "complemento al contrato"
    ]):
        return "contratos_convenios"

    # 4. Oficios, Comunicaciones oficiales, Concejales, ORFEO
    if any(k in n for k in [
        "concejal", "orfeo", "memorando", "respuesta enruta", "proposiciones"
    ]):
        return "oficios_comunicaciones"

    # 5. Legal y Denuncias
    if any(k in n for k in [
        "denuncia", "tutela", "fiscal", "accidente de trabajo"
    ]):
        return "legal_denuncias"

    # 6. Personal, Actividades de equipo, Turnos
    if any(k in n for k in [
        "actividades operadores", "actividades coordinadores", "actividades programadores",
        "actividades tecnicos", "tecnicos actual", "operadores actual", "operadores pasado",
        "base de datos operador", "listado tecnicos", "orden de servicio tecnico",
        "ordenes de servicio", "turnos"
    ]):
        return "personal_actividades"

    # 7. Inventarios, Equipos controladores, SSI, Nodos
    if any(k in n for k in [
        "inventario", "equipos en central", "nodelist", "tipo intersecci", "stock de bodega",
        "insumos de interconexión", "ferreteria", "tecnologia de equipos", "recorrido emcali",
        "carro cmg732", "intersecciones_semaforizadas", "relacion intersecciones", "intersecciones ssi"
    ]):
        return "inventarios_equipos"

    # 8. Reportes, Informes de mantenimiento, Planes e Indicadores
    if any(k in n for k in [
        "vandalismo", "indicadores", "plan de trabajo", "plan de acci", "informe", "informes",
        "grafica instalacion", "proyectos se 2024", "anexo tecnico"
    ]):
        return "reportes_informes"

    # 9. Organigramas históricos
    if "organigrama" in n:
        return "historico_referencia"

    # 10. Por defecto para documentos de trabajo
    if ext in [".pdf", ".xlsx", ".xls", ".docx", ".doc", ".odt", ".csv", ".pptx", ".xlsm"]:
        return "historico_referencia"
    
    return "descartar_temporal"

def process_documents(drive):
    print("\n" + "="*50)
    print("PROCESANDO CARPETA: Documents")
    print("="*50)
    res = drive.files().list(
        q=f"trashed = false and '{DOCUMENTS_ID}' in parents",
        pageSize=200,
        fields='files(id, name, mimeType)'
    ).execute()
    items = res.get('files', [])
    print(f"Total elementos encontrados en Documents: {len(items)}")

    moved = 0
    skipped = 0
    errors = 0

    for item in items:
        name = item['name']
        iid = item['id']
        is_folder = item['mimeType'] == 'application/vnd.google-apps.folder'

        if is_folder:
            if name in DOCUMENTS_KEEP:
                print(f"  [CONSERVAR] Carpeta de sistema/usuario: {name}")
                skipped += 1
                continue
            else:
                target_key = "historico_referencia"
        else:
            target_key = classify_file(name)

        target_id = TARGET_FOLDERS[target_key]
        ok, err = move_item(drive, iid, name, DOCUMENTS_ID, target_id)
        if ok:
            print(f"  [MOVIDO] {name} -> {target_key}")
            moved += 1
        else:
            print(f"  [ERROR] {name}: {err}")
            errors += 1
        time.sleep(0.1)

    print(f"\nResumen Documents: {moved} movidos, {skipped} conservados, {errors} errores.")

def process_downloads(drive):
    print("\n" + "="*50)
    print("PROCESANDO CARPETA: Downloads")
    print("="*50)

    # 1. Procesar subcarpetas primero
    res_dirs = drive.files().list(
        q=f"trashed = false and '{DOWNLOADS_ID}' in parents and mimeType = 'application/vnd.google-apps.folder'",
        pageSize=100,
        fields='files(id, name)'
    ).execute()
    folders = res_dirs.get('files', [])
    print(f"Subcarpetas encontradas en Downloads: {len(folders)}")

    for f in folders:
        name = f['name']
        fid = f['id']
        target_key = classify_downloads_folder(name)
        target_id = TARGET_FOLDERS[target_key]
        ok, err = move_item(drive, fid, name, DOWNLOADS_ID, target_id)
        if ok:
            print(f"  [DIR MOVIDO] {name} -> {target_key}")
        else:
            print(f"  [DIR ERROR] {name}: {err}")
        time.sleep(0.1)

    # 2. Procesar archivos sueltos
    page_token = None
    file_batch = 0
    total_moved = 0
    total_errors = 0
    stats = defaultdict(int)

    while True:
        res_files = drive.files().list(
            q=f"trashed = false and '{DOWNLOADS_ID}' in parents and mimeType != 'application/vnd.google-apps.folder'",
            pageSize=250,
            pageToken=page_token,
            fields='nextPageToken, files(id, name)'
        ).execute()
        files = res_files.get('files', [])
        if not files:
            break

        file_batch += 1
        print(f"\nProcesando lote {file_batch} ({len(files)} archivos)...")

        for f in files:
            name = f['name']
            fid = f['id']
            target_key = classify_file(name)
            target_id = TARGET_FOLDERS[target_key]

            ok, err = move_item(drive, fid, name, DOWNLOADS_ID, target_id)
            if ok:
                total_moved += 1
                stats[target_key] += 1
                if total_moved % 50 == 0:
                    print(f"  ... {total_moved} archivos clasificados y movidos")
            else:
                total_errors += 1
                print(f"  [FILE ERROR] {name}: {err}")
            time.sleep(0.08)

        page_token = res_files.get('nextPageToken')
        if not page_token:
            break

    print("\n" + "="*50)
    print("RESUMEN GENERAL DE CLASIFICACIÓN EN DOWNLOADS")
    print("="*50)
    print(f"Total archivos procesados: {total_moved}")
    print(f"Total errores: {total_errors}")
    print("Distribución por carpeta:")
    for k, v in sorted(stats.items(), key=lambda x: -x[1]):
        print(f"  - {k}: {v} archivos")

def main():
    print("Iniciando conexión con Google Drive API...")
    drive = get_drive()
    print("Conexión establecida exitosamente.")
    process_documents(drive)
    process_downloads(drive)
    print("\n¡Organización y depuración completada al 100%!")

if __name__ == '__main__':
    main()
