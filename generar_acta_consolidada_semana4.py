#!/usr/bin/env python3
import sys, os, io, json, time, re
import requests
from pathlib import Path
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google.auth.transport.requests import Request

sys.path.insert(0, '/root/.hermes/skills/productivity/google-workspace/scripts')
sys.path.insert(0, '/Users/jimmyopayome/.hermes/skills/productivity/google-workspace/scripts')
import google_api

creds = google_api.get_credentials()
if creds.expired and creds.refresh_token:
    creds.refresh(Request())

drive = build("drive", "v3", credentials=creds)
docs = build("docs", "v1", credentials=creds)

DOC_ID = "1MCHcChZxZMcIm85fFr93WO-JEsftmPIpxEN41qs7XoI"
PDF_ACTAS_ID = "1v6MAUIPs_6EZxjnyU-Sl3qzBHARm_O3B"
BASE_DIR = "/root/hermes-agent" if os.path.exists("/root/hermes-agent/data_acta_semana4.json") else "/Users/jimmyopayome/Documents/ia"
OUT_PDF_PATH = f"{BASE_DIR}/entregables_binarios/ACTA_Cuarta_Verificacion_Campo_SSI_Corredores_3_y_4.pdf"
os.makedirs(os.path.dirname(OUT_PDF_PATH), exist_ok=True)

with open(f"{BASE_DIR}/data_acta_semana4.json") as f:
    DATA_SEMANA4 = json.load(f)

with open(f"{BASE_DIR}/planillas_semana4.json") as f:
    PLANILLAS_MANIFEST = json.load(f)

with open(f"{BASE_DIR}/photos_semana4.json") as f:
    PHOTOS_MANIFEST = json.load(f)

with open(f"{BASE_DIR}/master_55_intersecciones.json") as f:
    MASTER_55 = json.load(f)

def safe_batch_update(doc_id, reqs):
    if not reqs:
        return
    for attempt in range(10):
        try:
            res = docs.documents().batchUpdate(documentId=doc_id, body={"requests": reqs}).execute()
            time.sleep(1.1)
            return res
        except Exception as e:
            err_str = str(e)
            if "429" in err_str or "RATE_LIMIT_EXCEEDED" in err_str or "Quota exceeded" in err_str:
                wait_time = 25 + (attempt * 5)
                print(f"  [429 Quota Rate Limit] Esperando {wait_time}s antes de reintentar (Intento {attempt+1}/10)...")
                time.sleep(wait_time)
            else:
                if attempt == 9:
                    raise
                print(f"  [Retry {attempt+1}] batchUpdate: {e}")
                time.sleep(3 * (attempt + 1))

def ptext(par):
    return "".join(e.get("textRun", {}).get("content", "") for e in par.get("elements", []))

def get_fresh_thumb(file_id):
    if not file_id:
        return ""
    for attempt in range(6):
        try:
            meta = drive.files().get(fileId=file_id, fields="thumbnailLink").execute()
            t = meta.get("thumbnailLink", "")
            if t:
                return t.replace("=s220", "=s1200")
            time.sleep(1.2)
        except Exception:
            time.sleep(1.5)
    return ""

def main():
    tot_all_photos = sum(v.get("total_photos", 0) for v in PHOTOS_MANIFEST.values())
    tot_all_videos = sum(v.get("total_videos", 0) for v in PHOTOS_MANIFEST.values())
    print(f"🚀 Actualizando Cuarta Acta Consolidada SSI (8 Fichas - Corredores 3 y 4) incorporando {tot_all_photos} fotos, {tot_all_videos} videos y Matriz General de 55 Intersecciones...")
    doc_id = DOC_ID

    # Delete content after DESARROLLO:
    doc = docs.documents().get(documentId=doc_id).execute()
    body = doc.get("body", {}).get("content", [])
    idx_desarrollo = None
    doc_end = body[-1].get("endIndex") - 1
    for el in body:
        if "paragraph" in el and ptext(el["paragraph"]).strip() == "DESARROLLO:":
            idx_desarrollo = el.get("endIndex")
            break

    if idx_desarrollo and doc_end > idx_desarrollo:
        safe_batch_update(doc_id, [{"deleteContentRange": {"range": {"startIndex": idx_desarrollo, "endIndex": doc_end}}}])

    doc = docs.documents().get(documentId=doc_id).execute()
    for el in doc.get("body", {}).get("content", []):
        if "paragraph" in el and ptext(el["paragraph"]).strip() == "DESARROLLO:":
            idx_desarrollo = el.get("endIndex")
            break

    total_insumos_ccd = sum(d["total_ccd"] for d in DATA_SEMANA4)
    total_insumos_campo = sum(d["total_campo"] for d in DATA_SEMANA4)
    total_ccd_func = sum(d["ccd_func"] for d in DATA_SEMANA4)
    total_ccd_nofunc = sum(d["ccd_nofunc"] for d in DATA_SEMANA4)
    pct_presencia = (total_insumos_campo / total_insumos_ccd) * 100.0

    sec1_2_text = (
        "1. Marco Jurídico y Alcance de la Diligencia\n"
        "En desarrollo de las gestiones de cierre del Contrato No. 4152.010.26.1.003.2023 en su componente de suministro "
        "(Lote 2 – Componente 2: Despliegue de la infraestructura física y lógica SSI e ITS), suscrito entre la "
        "Secretaría de Movilidad Distrital y la Unión Temporal SCC-SITS 2023 (NIT 901.703.671-8, integrada por Cross Zlin S.A.S. 50%, "
        "SKG Tecnología S.A.S. 40% e Inv. Construcciones e Ingeniería CDJ Group S.A.S. 10%), cuyo plazo de ejecución "
        "finalizó el 22 de abril de 2025 sin recibo a satisfacción, y en cumplimiento de las directrices impartidas en el "
        "Oficio No. 202641520200032371 del 28 de septiembre de 2026 (Secretario Sergio Moncayo), se adelantaron las jornadas de "
        "verificación técnica en campo los días 05, 06 y 09 de noviembre de 2026 bajo la coordinación técnica de Eduardo José Londoño Rengifo "
        "(Líder de Semaforización Electrónica), el apoyo a la supervisión del Ing. Jimmy Ricardo Opayome Alvarado (C.C. 94.381.543), "
        "el contratista operativo de la Secretaría de Movilidad Juan David Rivas Marquínez (C.C. 1.234.190.317) y el delegado técnico de la "
        "UT-SCC-SITS 2023 Luis Eduardo Mendoza (C.C. 1.022.391.045), tomando como insumo de contraste el inventario base y las observaciones "
        "técnicas levantadas por el tercero independiente Corporación Colombia Digital (CCD).\n"
        "Constancia y Reserva Legal Expresa\n"
        "Se deja constancia expresa de que la presente verificación técnica y recepción provisional de inventario sobre bienes que hacen parte de "
        "la Alcaldía Distrital de Santiago de Cali – Secretaría de Movilidad Distrital tiene como propósito consolidar la base cuantitativa, "
        "técnica y de diagnóstico de estado operativo previa para las mesas de liquidación bilateral del contrato (reactivadas mediante "
        "Oficio No. 202641520200018301 del 01/06/2026 y Oficio No. 202641520200032371 del 28/09/2026). En consecuencia, la suscripción "
        "de la presente acta no constituye recibo a satisfacción parcial ni definitivo del objeto contractual, no convalida la operatividad "
        "de tráfico adaptativo ni la integración lógica con la central SCALA, y no implica desistimiento, renuncia ni allanamiento respecto de "
        "las pretensiones que cursan en la demanda de controversias contractuales ante el Tribunal Administrativo del Valle del Cauca bajo el "
        "Radicado No. 76001-23-33-000-2025-00858-00.\n"
        "2. Balance Consolidado de Presencia Física, Línea Base CCD y Condición Operativa en Terreno\n"
        "Durante las jornadas técnicas de los días 05, 06 y 09 de noviembre de 2026 se inspeccionaron las ocho (8) intersecciones restantes del "
        "proyecto SSI, completando así el 100% de las cincuenta y cinco (55) intersecciones programadas en la ciudad de Cali. Estas ocho (8) "
        "intersecciones pertenecen a dos corredores viales: Corredor 3 (Calle 14 con Carreras 66, 56, 44 y 39) y Corredor 4 (Calle 10 con "
        "Carreras 66, 56, 39 y 32), consignadas en las ocho (8) Fichas de Inspección Técnica firmadas en sitio (#35, #36, #37, #38, #39, #40, #41 y #42) "
        f"y respaldadas con ciento cincuenta y seis ({tot_all_photos}) fotografías georreferenciadas Timemark y diecinueve ({tot_all_videos}) videos de verificación en las ocho (8) carpetas del repositorio oficial '8. SSI - 2026'. "
        "El balance técnico y cuantitativo consolidado arroja las siguientes conclusiones:\n"
        f"• Total de insumos registrados en línea base CCD (8 intersecciones): {total_insumos_ccd} unidades ({total_ccd_func} catalogadas por CCD como 'Instalado Funcional' y {total_ccd_nofunc} como 'Instalado no funcional').\n"
        f"• Total de insumos verificados físicamente en terreno: {total_insumos_campo} de {total_insumos_ccd} unidades ({pct_presencia:.2f}% de presencia física constatada en sitio).\n"
        "• Elementos faltantes reportados en planillas de campo (4 unidades físicas): un (1) semáforo especial S4 en C14 K39 (0/1 verificado); un (1) semáforo vehicular S1 en C10 K56 (10/11 en el segundo renglón; 21/22 total); y dos (2) semáforos peatonales S3 en C10 K56 (7/9 en el segundo renglón; 30/32 total), además de un módulo verde y su carcasa ausentes por hurto en un semáforo S4 de C10 K56.\n"
        "• Postes T1 siniestrados en vía (2 unidades): se dejó constancia de un (1) poste T1 de 3.80 m siniestrado en la intersección Calle 10 con Carrera 66 (Ficha #39) y un (1) poste T1 de 3.80 m siniestrado en la intersección Calle 10 con Carrera 56 (Ficha #40).\n"
        "• Alineación 100% con Tabla 5.4 del Informe Técnico Oficial (8 intersecciones):\n"
        "  - FUNCIONAL — Validado y aceptado para recepción (SSI): dos (2) intersecciones operan activamente con controlador Cross Rs4s y mobiliario completo: Calle 10 con Carrera 39 (Ficha #41, 70/70 insumos al 100%) y Calle 10 con Carrera 32 (Ficha #42, 27/27 insumos al 100%, recibida formalmente tras recuperar Transceiver y Pigtail por intento de hurto y asegurar el gabinete con cinta Band-It).\n"
        "  - FUNCIONAL — Validado en campo (Dual*): cuatro (4) intersecciones operan en modalidad Dual*: Calle 14 con Carrera 66 (Ficha #35, 51/51 insumos; 1 módulo rojo S1 apagado en prueba de lámparas), Calle 14 con Carrera 56 (Ficha #36, 49/49 insumos), Calle 10 con Carrera 66 (Ficha #39, 50/50 insumos; 1 poste T1 siniestrado) y Calle 10 con Carrera 56 (Ficha #40, 89/92 insumos; 3 verdes y 3 rojos peatonales apagados, 1 S4 con rojo apagado y el otro S4 sin módulo verde ni carcasa, falta 1 S1, faltan 2 S3 y 1 poste T1 siniestrado).\n"
        "  - NO FUNCIONAL — Validado y NO aceptado para recepción (SSI): dos (2) intersecciones operando con equipos SSI presentan fallas críticas de luminarias que impiden su aceptación para recepción: Calle 14 con Carrera 44 (Ficha #37, 46/46 insumos: 4 módulos ópticos rojos de semáforos vehiculares S1 fuera de servicio por falta de mantenimiento correctivo) y Calle 14 con Carrera 39 (Ficha #38, 61/62 insumos: 1 módulo rojo y 5 módulos verdes de semáforos peatonales S3 apagados y falta 1 semáforo especial S4 [0/1]).\n"
        "Tabla 1. Resumen Ejecutivo de Verificación Física en Terreno, Línea Base CCD y Clasificación Tabla 5.4 por Intersección\n"
    )
    safe_batch_update(doc_id, [{"insertText": {"location": {"index": idx_desarrollo}, "text": sec1_2_text}}])

    # Summary Table (Header + 8 rows + Total)
    sum_rows = [
        ["Ficha", "Intersección / Dirección", "Código", "Fecha / Hora", "Controlador (SN)", "Cant. (Campo / CCD)", "Línea Base CCD (Func./No Func.)", "Clasificación Tabla 5.4"]
    ]
    for sp in DATA_SEMANA4:
        sum_rows.append([
            f"#{sp['ficha']:02d}",
            sp["direccion"],
            sp["codigo_cron"],
            f"{sp['fecha']} ({sp['hora_ini']})",
            sp["controlador_sn"],
            f"{sp['total_campo']} / {sp['total_ccd']}",
            f"{sp['ccd_func']} F / {sp['ccd_nofunc']} NF",
            sp["condicion_general"]
        ])
    sum_rows.append([
        "TOTAL",
        f"8 Intersecciones (8 Fichas, {tot_all_photos} Fotos y {tot_all_videos} Videos)",
        "C14 y C10",
        "05 al 09-Nov-26",
        "8 Controladores SSI",
        f"{total_insumos_campo} / {total_insumos_ccd} ({pct_presencia:.2f}%)",
        f"{total_ccd_func} F / {total_ccd_nofunc} NF",
        "6 Funcionales / 2 No Funcionales"
    ])

    doc = docs.documents().get(documentId=doc_id).execute()
    end_pos = doc.get("body", {}).get("content", [])[-1].get("endIndex") - 1
    safe_batch_update(doc_id, [{"insertTable": {"rows": len(sum_rows), "columns": 8, "location": {"index": end_pos}}}])

    doc = docs.documents().get(documentId=doc_id).execute()
    s_tbl = None
    for el in reversed(doc.get("body", {}).get("content", [])):
        if "table" in el and len(el["table"].get("tableRows", [])) == len(sum_rows) and el["table"].get("columns") == 8:
            s_tbl = el
            break

    s_pts = []
    for r_i, row in enumerate(s_tbl["table"].get("tableRows", [])):
        for c_i, cell in enumerate(row.get("tableCells", [])):
            p_idx = cell.get("content", [])[0].get("startIndex")
            s_pts.append((p_idx, sum_rows[r_i][c_i]))
    s_pts.sort(key=lambda x: x[0], reverse=True)
    safe_batch_update(doc_id, [{"insertText": {"location": {"index": p[0]}, "text": p[1]}} for p in s_pts])

    # Style Summary Table (APA 9 pt uniform)
    doc = docs.documents().get(documentId=doc_id).execute()
    for el in reversed(doc.get("body", {}).get("content", [])):
        if "table" in el and len(el["table"].get("tableRows", [])) == len(sum_rows) and el["table"].get("columns") == 8:
            t_start = el.get("startIndex")
            t_end = el.get("endIndex")
            row0 = el["table"]["tableRows"][0]
            row_last = el["table"]["tableRows"][-1]
            col_widths = [26, 92, 46, 56, 56, 50, 58, 90]
            st_reqs = [
                {
                    "updateTextStyle": {
                        "range": {"startIndex": t_start, "endIndex": t_end},
                        "textStyle": {"weightedFontFamily": {"fontFamily": "Arial"}, "fontSize": {"magnitude": 9, "unit": "PT"}, "bold": False},
                        "fields": "weightedFontFamily,fontSize,bold"
                    }
                },
                {
                    "updateTableCellStyle": {
                        "tableCellStyle": {"backgroundColor": {"color": {"rgbColor": {"red": 0.094, "green": 0.298, "blue": 0.471}}}},
                        "fields": "backgroundColor",
                        "tableRange": {"tableCellLocation": {"tableStartLocation": {"index": t_start}, "rowIndex": 0, "columnIndex": 0}, "rowSpan": 1, "columnSpan": 8}
                    }
                },
                {
                    "updateTextStyle": {
                        "range": {"startIndex": row0.get("startIndex"), "endIndex": row0.get("endIndex")},
                        "textStyle": {"bold": True, "foregroundColor": {"color": {"rgbColor": {"red": 1.0, "green": 1.0, "blue": 1.0}}}, "fontSize": {"magnitude": 9, "unit": "PT"}},
                        "fields": "bold,foregroundColor,fontSize"
                    }
                },
                {
                    "updateTextStyle": {
                        "range": {"startIndex": row_last.get("startIndex"), "endIndex": row_last.get("endIndex")},
                        "textStyle": {"bold": True, "fontSize": {"magnitude": 9, "unit": "PT"}},
                        "fields": "bold,fontSize"
                    }
                }
            ]
            for c_i, w_pt in enumerate(col_widths):
                st_reqs.append({
                    "updateTableColumnProperties": {
                        "tableStartLocation": {"index": t_start},
                        "columnIndices": [c_i],
                        "tableColumnProperties": {"widthType": "FIXED_WIDTH", "width": {"magnitude": w_pt, "unit": "PT"}},
                        "fields": "widthType,width"
                    }
                })
            safe_batch_update(doc_id, st_reqs)
            break

    # Section 3: Loop over intersections
    doc = docs.documents().get(documentId=doc_id).execute()
    end_pos = doc.get("body", {}).get("content", [])[-1].get("endIndex") - 1
    safe_batch_update(doc_id, [{"insertText": {"location": {"index": end_pos}, "text": "3. Detalle de Verificación Técnica en Campo, Observaciones CCD y Fichas de Inspección por Intersección\n"}}])

    for idx_sub, sp in enumerate(DATA_SEMANA4, 1):
        ficha_no = sp["ficha"]
        cruce = sp["cruce"]
        p_info = PHOTOS_MANIFEST.get(cruce, {})
        photo_list = p_info.get("photos", [])
        tot_photos = p_info.get("total_photos", 0)
        tot_videos = p_info.get("total_videos", 0)
        folder_name = p_info.get("folder_name", cruce)
        folder_link = p_info.get("folder_link", "")

        print(f"  -> Insertando Subsección 3.{idx_sub}: Ficha #{ficha_no:02d} ({cruce}) [{tot_photos} fotos, {tot_videos} videos]...")

        planilla_info = PLANILLAS_MANIFEST.get(cruce, {})
        planilla_thumb = get_fresh_thumb(planilla_info.get("id", ""))

        doc = docs.documents().get(documentId=doc_id).execute()
        end_pos = doc.get("body", {}).get("content", [])[-1].get("endIndex") - 1

        pct_cruce = (sp["total_campo"] / sp["total_ccd"]) * 100.0 if sp["total_ccd"] > 0 else 0.0

        sub_intro = (
            f"3.{idx_sub}. Intersección Ficha Técnica #{ficha_no:02d}: {sp['direccion']} ({cruce} / {sp['codigo_cron']})\n"
            f"• Fecha y horario de inspección: {sp['fecha']} ({sp['hora_ini']} a {sp['hora_fin']}).\n"
            f"• Clasificación oficial Tabla 5.4: {sp['condicion_5_4']} | {sp['validacion_5_4']} | Equipos: {sp['equipos_5_4']}.\n"
            f"• Observación técnica consolidada en campo (Tabla 5.4 y Planilla): {sp['obs_campo']}\n"
            f"• Línea base y observaciones del inventario CCD (Corporación Colombia Digital): {sp['resumen_ccd']}\n"
            f"• Balance cuantitativo de presencia física: {sp['total_campo']} de {sp['total_ccd']} insumos verificados en terreno ({pct_cruce:.2f}%).\n"
            f"Tabla 3.{idx_sub}. Matriz de Verificación Técnica de Insumos CCD vs. Campo ({cruce})\n"
        )
        safe_batch_update(doc_id, [{"insertText": {"location": {"index": end_pos}, "text": sub_intro}}])

        tabla_datos = [["Ítem", "Componente / Insumo", "Marca", "Serial CCD", "Cant. (Campo/CCD)", "Serial Placa", "Estado Base CCD / Verificación en Campo"]]
        for idx_row, itm in enumerate(sp["table_items"], 1):
            tabla_datos.append([
                f"{idx_row:02d}",
                itm["desc"],
                itm["marca"],
                itm["serial_ccd"],
                f"{itm['cant_campo']} / {itm['cant_ccd']}",
                itm["serial_placa"],
                itm["estado"]
            ])

        n_rows = len(tabla_datos)
        doc = docs.documents().get(documentId=doc_id).execute()
        end_pos = doc.get("body", {}).get("content", [])[-1].get("endIndex") - 1
        safe_batch_update(doc_id, [{"insertTable": {"rows": n_rows, "columns": 7, "location": {"index": end_pos}}}])

        doc = docs.documents().get(documentId=doc_id).execute()
        v_tbl = None
        for el in reversed(doc.get("body", {}).get("content", [])):
            if "table" in el and len(el["table"].get("tableRows", [])) == n_rows and el["table"].get("columns") == 7:
                v_tbl = el
                break

        v_pts = []
        for r_i, row in enumerate(v_tbl["table"].get("tableRows", [])):
            for c_i, cell in enumerate(row.get("tableCells", [])):
                p_idx = cell.get("content", [])[0].get("startIndex")
                v_pts.append((p_idx, tabla_datos[r_i][c_i]))
        v_pts.sort(key=lambda x: x[0], reverse=True)
        safe_batch_update(doc_id, [{"insertText": {"location": {"index": p[0]}, "text": p[1]}} for p in v_pts])

        # Style Item Table (APA 9 pt uniform)
        doc = docs.documents().get(documentId=doc_id).execute()
        for el in reversed(doc.get("body", {}).get("content", [])):
            if "table" in el and len(el["table"].get("tableRows", [])) == n_rows and el["table"].get("columns") == 7:
                tbl_start = el.get("startIndex")
                tbl_end = el.get("endIndex")
                row0 = el["table"]["tableRows"][0]
                col_widths = [24, 98, 54, 64, 48, 52, 134]
                st_reqs = [
                    {
                        "updateTextStyle": {
                            "range": {"startIndex": tbl_start, "endIndex": tbl_end},
                            "textStyle": {"weightedFontFamily": {"fontFamily": "Arial"}, "fontSize": {"magnitude": 9, "unit": "PT"}, "bold": False},
                            "fields": "weightedFontFamily,fontSize,bold"
                        }
                    },
                    {
                        "updateTableCellStyle": {
                            "tableCellStyle": {"backgroundColor": {"color": {"rgbColor": {"red": 0.094, "green": 0.298, "blue": 0.471}}}},
                            "fields": "backgroundColor",
                            "tableRange": {"tableCellLocation": {"tableStartLocation": {"index": tbl_start}, "rowIndex": 0, "columnIndex": 0}, "rowSpan": 1, "columnSpan": 7}
                        }
                    },
                    {
                        "updateTextStyle": {
                            "range": {"startIndex": row0.get("startIndex"), "endIndex": row0.get("endIndex")},
                            "textStyle": {"bold": True, "foregroundColor": {"color": {"rgbColor": {"red": 1.0, "green": 1.0, "blue": 1.0}}}, "fontSize": {"magnitude": 9, "unit": "PT"}},
                            "fields": "bold,foregroundColor,fontSize"
                        }
                    }
                ]
                for c_i, w_pt in enumerate(col_widths):
                    st_reqs.append({
                        "updateTableColumnProperties": {
                            "tableStartLocation": {"index": tbl_start},
                            "columnIndices": [c_i],
                            "tableColumnProperties": {"widthType": "FIXED_WIDTH", "width": {"magnitude": w_pt, "unit": "PT"}},
                            "fields": "widthType,width"
                        }
                    })
                safe_batch_update(doc_id, st_reqs)
                break

        # Insert Ficha Scan & 3x2 Photo Grid
        doc = docs.documents().get(documentId=doc_id).execute()
        end_pos = doc.get("body", {}).get("content", [])[-1].get("endIndex") - 1

        vid_str = f" y {tot_videos} videos de soporte" if tot_videos > 0 else ""
        maint_pdf_bullet = (
            f"• Ficha individual de requerimiento de mantenimiento S1-S3-S4 (diagnóstico CCD): {sp['pdf_maint']}.\n"
            if sp.get("pdf_maint") else ""
        )
        obs_and_photo_hdr = (
            f"Diagnóstico Operativo y Soporte Documental ({cruce})\n"
            f"• Ficha de Inspección Técnica firmada en terreno: Archivo oficial en Google Drive ('{planilla_info.get('name', 'Planilla')}', Enlace: {planilla_info.get('webViewLink', '')}).\n"
            f"{maint_pdf_bullet}"
            f"• Repositorio digital de soporte ({tot_photos} fotografías de campo con sello Timemark{vid_str} en alta resolución): Carpeta '{folder_name}' en Google Drive ({folder_link}).\n"
            f"• Suscrita por: {sp['firmas']}.\n"
            f"Registro Fotográfico de Evidencias en Sitio y Ficha de Inspección Técnica ({cruce})\n"
        )
        safe_batch_update(doc_id, [{"insertText": {"location": {"index": end_pos}, "text": obs_and_photo_hdr}}])

        resumen_txt = (
            f"Síntesis de Inspección Técnica en Terreno ({cruce})\n"
            f"• Ficha Técnica: #{ficha_no:02d} ({sp['codigo_cron']})\n"
            f"• Ubicación: {sp['direccion']}\n"
            f"• Fecha y hora: {sp['fecha']} ({sp['hora_ini']} a {sp['hora_fin']})\n"
            f"• Insumos base CCD: {sp['total_ccd']} UND ({sp['ccd_func']} Func. / {sp['ccd_nofunc']} No Func.)\n"
            f"• Insumos constatados en campo: {sp['total_campo']} UND ({pct_cruce:.2f}%)\n"
            f"• Evidencias en sitio: {tot_photos} fotografías{vid_str}\n"
            f"• Controlador verificado: {sp['controlador_sn']}\n"
            f"• Clasificación Tabla 5.4: {sp['condicion_general']}\n"
            f"• Comisión que suscribe: {sp['firmas']}."
        )

        p_candidates = [photo_list[0], photo_list[len(photo_list)//3], photo_list[(2*len(photo_list))//3], photo_list[-1]] if len(photo_list) >= 4 else photo_list[:2]
        photo_rows = 2 if len(p_candidates) == 4 else (1 if len(p_candidates) >= 1 else 0)
        grid_rows = photo_rows + 1

        doc = docs.documents().get(documentId=doc_id).execute()
        end_pos = doc.get("body", {}).get("content", [])[-1].get("endIndex") - 1
        safe_batch_update(doc_id, [{"insertTable": {"rows": grid_rows, "columns": 2, "location": {"index": end_pos}}}])

        doc = docs.documents().get(documentId=doc_id).execute()
        p_tbl = None
        for el in reversed(doc.get("body", {}).get("content", [])):
            if "table" in el and len(el["table"].get("tableRows", [])) == grid_rows and el["table"].get("columns") == 2:
                p_tbl = el
                break

        photo_cells = []
        for idx_p, p_obj in enumerate(p_candidates):
            r_i, c_i = divmod(idx_p, 2)
            caption = f"\nFigura 3.{idx_sub}.{idx_p+1}. Registro fotográfico de verificación en campo ({cruce})."
            t_url = get_fresh_thumb(p_obj.get("id", ""))
            photo_cells.append((r_i, c_i, caption, t_url, 155, 115))

        ficha_fig_num = len(p_candidates) + 1
        last_row_idx = grid_rows - 1
        if planilla_thumb:
            photo_cells.append((last_row_idx, 0, f"\nFigura 3.{idx_sub}.{ficha_fig_num}. Ficha de Inspección Técnica #{ficha_no:02d} suscrita en sitio ({cruce}).", planilla_thumb, 185, 240))
        else:
            photo_cells.append((last_row_idx, 0, f"Ficha Técnica #{ficha_no:02d} disponible en repositorio digital de Google Drive.", None, 0, 0))
        photo_cells.append((last_row_idx, 1, resumen_txt, None, 0, 0))

        cell_ops = []
        for r_i, c_i, cap_txt, img_url, w_pt, h_pt in photo_cells:
            cell = p_tbl["table"]["tableRows"][r_i]["tableCells"][c_i]
            p_idx = cell.get("content", [])[0].get("startIndex")
            cell_ops.append((p_idx, cap_txt, img_url, w_pt, h_pt))

        cell_ops.sort(key=lambda x: x[0], reverse=True)
        batch_photo_reqs = []
        for p_idx, cap_txt, img_url, w_pt, h_pt in cell_ops:
            batch_photo_reqs.append({"insertText": {"location": {"index": p_idx}, "text": cap_txt}})
            if img_url:
                batch_photo_reqs.append({
                    "insertInlineImage": {
                        "location": {"index": p_idx},
                        "uri": img_url,
                        "objectSize": {
                            "width": {"magnitude": w_pt, "unit": "PT"},
                            "height": {"magnitude": h_pt, "unit": "PT"}
                        }
                    }
                })
        safe_batch_update(doc_id, batch_photo_reqs)

        # Style Ficha & Photo Grid
        doc = docs.documents().get(documentId=doc_id).execute()
        for el in reversed(doc.get("body", {}).get("content", [])):
            if "table" in el and len(el["table"].get("tableRows", [])) == grid_rows and el["table"].get("columns") == 2:
                p_start = el.get("startIndex")
                p_end = el.get("endIndex")
                p_reqs = [{
                    "updateTextStyle": {
                        "range": {"startIndex": p_start, "endIndex": p_end},
                        "textStyle": {"weightedFontFamily": {"fontFamily": "Arial"}, "fontSize": {"magnitude": 9, "unit": "PT"}, "bold": False},
                        "fields": "weightedFontFamily,fontSize,bold"
                    }
                }]
                for r_i, row in enumerate(el["table"]["tableRows"]):
                    for c_i, cell in enumerate(row["tableCells"]):
                        align_mode = "START" if (r_i == last_row_idx and c_i == 1) else "CENTER"
                        p_reqs.append({
                            "updateParagraphStyle": {
                                "range": {"startIndex": cell["startIndex"], "endIndex": cell["endIndex"]},
                                "paragraphStyle": {"alignment": align_mode},
                                "fields": "alignment"
                            }
                        })
                        p_reqs.append({
                            "updateTableCellStyle": {
                                "tableCellStyle": {"contentAlignment": "MIDDLE"},
                                "fields": "contentAlignment",
                                "tableRange": {
                                    "tableCellLocation": {"tableStartLocation": {"index": p_start}, "rowIndex": r_i, "columnIndex": c_i},
                                    "rowSpan": 1, "columnSpan": 1
                                }
                            }
                        })
                safe_batch_update(doc_id, p_reqs)
                break

    # =========================================================================
    # SECTION 4: MATRIZ GENERAL DE CIERRE DE LAS 55 INTERSECCIONES (ACTAS 1 A 4)
    # =========================================================================
    print("📋 Insertando Sección 4: Matriz General de Validación del 100% de las 55 Intersecciones (Actas 1 a 4 vs. CCD y Tabla 5.4)...")
    doc = docs.documents().get(documentId=doc_id).execute()
    end_pos = doc.get("body", {}).get("content", [])[-1].get("endIndex") - 1

    sec4_intro = (
        "4. Matriz General de Cierre y Trazabilidad del 100% de las 55 Intersecciones (Actas 1 a 4 vs. Línea Base CCD y Tabla 5.4)\n"
        "Con la suscripción de la presente Cuarta Acta Consolidada se completa el 100% de la verificación física, documental y fotográfica "
        "de las cincuenta y cinco (55) intersecciones de vía pública del proyecto SSI (Ítems 01 al 55 de la Tabla 5.4), distribuidas de manera "
        "integral y sin omisiones a lo largo de las cuatro (4) Actas Consolidadas de Verificación en Campo: Acta 1 (No. 4152.010.14.12.086: "
        "12 intersecciones del Corredor 1, Ítems 01 al 12), Acta 2 (No. 4152.010.14.12.095: 17 intersecciones del Corredor 2 Pasoancho y remanentes "
        "del Corredor 1, Ítems 13 al 15 y 17 al 30), Acta 3 (Tercera Acta Consolidada: 18 intersecciones de los Corredores 2, 5 y 6, Ítems 16, 31 al 34 "
        "y 43 al 55) y Acta 4 (Cuarta Acta Consolidada: 8 intersecciones de los Corredores 3 y 4, Ítems 35 al 42). "
        "El balance global consolidado de las 55 intersecciones arroja: 45 intersecciones FUNCIONALES (18 operando con equipos SSI aceptadas para recepción, "
        "12 en modalidad Dual* y 15 operando con equipos de la Secretaría de Movilidad) y 10 intersecciones NO FUNCIONALES (validadas y NO aceptadas para recepción: "
        "8 SSI y 2 Dual*).\n"
        "Tabla 4.1. Matriz General de Trazabilidad del 100% de las 55 Intersecciones en las 4 Actas Consolidadas, Línea Base CCD y Tabla 5.4\n"
    )
    safe_batch_update(doc_id, [{"insertText": {"location": {"index": end_pos}, "text": sec4_intro}}])

    m55_rows = [
        ["Ítem", "Intersección", "Acta Consolidada", "Base CCD (Total: Func./No Func.)", "Condición Tabla 5.4", "Validación en Campo (Tabla 5.4)", "Equipos", "Observación Técnica Homologada (Tabla 5.4)"]
    ]
    tot_all_ccd = sum(r["tot_ccd"] for r in MASTER_55)
    tot_all_f = sum(r["func_ccd"] for r in MASTER_55)
    tot_all_nf = sum(r["nofunc_ccd"] for r in MASTER_55)
    for r in MASTER_55:
        m55_rows.append([
            f"{r['item']:02d}",
            r["interseccion"],
            r["acta"],
            f"{r['tot_ccd']} ({r['func_ccd']}F/{r['nofunc_ccd']}NF)",
            r["condicion_5_4"],
            r["validacion_5_4"],
            r["equipos_5_4"],
            r["obs_5_4"]
        ])
    m55_rows.append([
        "TOTAL",
        "55 Intersecciones (100%)",
        "4 Actas (12+17+18+8 = 55)",
        f"{tot_all_ccd} ({tot_all_f}F/{tot_all_nf}NF)",
        "45 Func. / 10 No Func.",
        "18 Aceptadas / 27 Validadas / 10 No Aceptadas",
        "26 SSI / 14 Dual* / 15 SM",
        "Cierre integral 100% alineado con Línea Base CCD y Tabla 5.4"
    ])

    doc = docs.documents().get(documentId=doc_id).execute()
    end_pos = doc.get("body", {}).get("content", [])[-1].get("endIndex") - 1
    safe_batch_update(doc_id, [{"insertTable": {"rows": len(m55_rows), "columns": 8, "location": {"index": end_pos}}}])

    doc = docs.documents().get(documentId=doc_id).execute()
    m_tbl = None
    for el in reversed(doc.get("body", {}).get("content", [])):
        if "table" in el and len(el["table"].get("tableRows", [])) == len(m55_rows) and el["table"].get("columns") == 8:
            m_tbl = el
            break

    m_pts = []
    for r_i, row in enumerate(m_tbl["table"].get("tableRows", [])):
        for c_i, cell in enumerate(row.get("tableCells", [])):
            p_idx = cell.get("content", [])[0].get("startIndex")
            m_pts.append((p_idx, m55_rows[r_i][c_i]))
    m_pts.sort(key=lambda x: x[0], reverse=True)
    for k in range(0, len(m_pts), 80):
        chunk = m_pts[k:k+80]
        safe_batch_update(doc_id, [{"insertText": {"location": {"index": p[0]}, "text": p[1]}} for p in chunk])

    doc = docs.documents().get(documentId=doc_id).execute()
    for el in reversed(doc.get("body", {}).get("content", [])):
        if "table" in el and len(el["table"].get("tableRows", [])) == len(m55_rows) and el["table"].get("columns") == 8:
            t_start = el.get("startIndex")
            t_end = el.get("endIndex")
            row0 = el["table"]["tableRows"][0]
            row_last = el["table"]["tableRows"][-1]
            col_widths = [24, 62, 66, 56, 48, 66, 44, 108]
            st_reqs = [
                {
                    "updateTextStyle": {
                        "range": {"startIndex": t_start, "endIndex": t_end},
                        "textStyle": {"weightedFontFamily": {"fontFamily": "Arial"}, "fontSize": {"magnitude": 8, "unit": "PT"}, "bold": False},
                        "fields": "weightedFontFamily,fontSize,bold"
                    }
                },
                {
                    "updateTableCellStyle": {
                        "tableCellStyle": {"backgroundColor": {"color": {"rgbColor": {"red": 0.094, "green": 0.298, "blue": 0.471}}}},
                        "fields": "backgroundColor",
                        "tableRange": {"tableCellLocation": {"tableStartLocation": {"index": t_start}, "rowIndex": 0, "columnIndex": 0}, "rowSpan": 1, "columnSpan": 8}
                    }
                },
                {
                    "updateTextStyle": {
                        "range": {"startIndex": row0.get("startIndex"), "endIndex": row0.get("endIndex")},
                        "textStyle": {"bold": True, "foregroundColor": {"color": {"rgbColor": {"red": 1.0, "green": 1.0, "blue": 1.0}}}, "fontSize": {"magnitude": 8, "unit": "PT"}},
                        "fields": "bold,foregroundColor,fontSize"
                    }
                },
                {
                    "updateTextStyle": {
                        "range": {"startIndex": row_last.get("startIndex"), "endIndex": row_last.get("endIndex")},
                        "textStyle": {"bold": True, "fontSize": {"magnitude": 8, "unit": "PT"}},
                        "fields": "bold,fontSize"
                    }
                }
            ]
            for c_i, w_pt in enumerate(col_widths):
                st_reqs.append({
                    "updateTableColumnProperties": {
                        "tableStartLocation": {"index": t_start},
                        "columnIndices": [c_i],
                        "tableColumnProperties": {"widthType": "FIXED_WIDTH", "width": {"magnitude": w_pt, "unit": "PT"}},
                        "fields": "widthType,width"
                    }
                })
            safe_batch_update(doc_id, st_reqs)
            break

    # Section 5: Compromisos
    doc = docs.documents().get(documentId=doc_id).execute()
    end_pos = doc.get("body", {}).get("content", [])[-1].get("endIndex") - 1
    safe_batch_update(doc_id, [{"insertText": {"location": {"index": end_pos}, "text": "TAREAS Y COMPROMISOS ESTABLECIDOS EN ESTA REUNIÓN\n"}}])

    doc = docs.documents().get(documentId=doc_id).execute()
    end_pos = doc.get("body", {}).get("content", [])[-1].get("endIndex") - 1
    safe_batch_update(doc_id, [{"insertTable": {"rows": 4, "columns": 3, "location": {"index": end_pos}}}])

    tareas_data = [
        ["QUÉ HACER", "RESPONSABLE", "FECHA COMPROMISO"],
        [
            f"Custodiar en el archivo contractual oficial las ocho (8) Fichas de Inspección Técnica suscritas en sitio (#35 a #42) y el respaldo de ciento cincuenta y seis ({tot_all_photos}) fotografías georreferenciadas y diecinueve ({tot_all_videos}) videos de los {total_insumos_campo} insumos constatados en terreno, completando así el 100% de las 55 intersecciones del proyecto SSI.",
            "Jimmy Ricardo Opayome Alvarado",
            "11/11/2026"
        ],
        [
            "Remitir a la mesa técnica y financiera de liquidación bilateral el informe consolidado de novedades en los Corredores 3 y 4: cuatro (4) semáforos faltantes en terreno (1 S4 en C14 K39; 1 S1 y 2 S3 en C10 K56), dos (2) postes T1 siniestrados (C10 K66 y C10 K56), y las dos (2) intersecciones calificadas como No Funcionales / No Aceptadas para recepción (C14 K44 y C14 K39).",
            "Eduardo José Londoño Rengifo / Jimmy Ricardo Opayome Alvarado",
            "13/11/2026"
        ],
        [
            "Requerir a la Unión Temporal SCC-SITS 2023 la subsanación de los faltantes físicos y módulos apagados en las diez (10) intersecciones calificadas como No Funcionales en la Tabla 5.4 (8 SSI y 2 Dual*), así como el plan de migración para los cruces en modalidad Dual*.",
            "Secretaría de Movilidad Distrital / Unión Temporal SCC-SITS 2023",
            "Noviembre de 2026"
        ]
    ]

    doc = docs.documents().get(documentId=doc_id).execute()
    t_tbl = None
    for el in reversed(doc.get("body", {}).get("content", [])):
        if "table" in el and len(el["table"].get("tableRows", [])) == 4 and el["table"].get("columns") == 3:
            t_tbl = el
            break

    t_pts = []
    for r_i, row in enumerate(t_tbl["table"].get("tableRows", [])):
        for c_i, cell in enumerate(row.get("tableCells", [])):
            p_idx = cell.get("content", [])[0].get("startIndex")
            t_pts.append((p_idx, tareas_data[r_i][c_i]))
    t_pts.sort(key=lambda x: x[0], reverse=True)
    safe_batch_update(doc_id, [{"insertText": {"location": {"index": p[0]}, "text": p[1]}} for p in t_pts])

    # Style Tareas Table (APA 9 pt uniform)
    doc = docs.documents().get(documentId=doc_id).execute()
    for el in reversed(doc.get("body", {}).get("content", [])):
        if "table" in el and len(el["table"].get("tableRows", [])) == 4 and el["table"].get("columns") == 3:
            t_start = el.get("startIndex")
            t_end = el.get("endIndex")
            row0 = el["table"]["tableRows"][0]
            col_widths = [260, 140, 75]
            st_reqs = [
                {
                    "updateTextStyle": {
                        "range": {"startIndex": t_start, "endIndex": t_end},
                        "textStyle": {"weightedFontFamily": {"fontFamily": "Arial"}, "fontSize": {"magnitude": 9, "unit": "PT"}, "bold": False},
                        "fields": "weightedFontFamily,fontSize,bold"
                    }
                },
                {
                    "updateTableCellStyle": {
                        "tableCellStyle": {"backgroundColor": {"color": {"rgbColor": {"red": 0.094, "green": 0.298, "blue": 0.471}}}},
                        "fields": "backgroundColor",
                        "tableRange": {"tableCellLocation": {"tableStartLocation": {"index": t_start}, "rowIndex": 0, "columnIndex": 0}, "rowSpan": 1, "columnSpan": 3}
                    }
                },
                {
                    "updateTextStyle": {
                        "range": {"startIndex": row0.get("startIndex"), "endIndex": row0.get("endIndex")},
                        "textStyle": {"bold": True, "foregroundColor": {"color": {"rgbColor": {"red": 1.0, "green": 1.0, "blue": 1.0}}}, "fontSize": {"magnitude": 9, "unit": "PT"}},
                        "fields": "bold,foregroundColor,fontSize"
                    }
                }
            ]
            for c_i, w_pt in enumerate(col_widths):
                st_reqs.append({
                    "updateTableColumnProperties": {
                        "tableStartLocation": {"index": t_start},
                        "columnIndices": [c_i],
                        "tableColumnProperties": {"widthType": "FIXED_WIDTH", "width": {"magnitude": w_pt, "unit": "PT"}},
                        "fields": "widthType,width"
                    }
                })
            safe_batch_update(doc_id, st_reqs)
            break

    # Section 6: Firmas (responsables)
    doc = docs.documents().get(documentId=doc_id).execute()
    end_pos = doc.get("body", {}).get("content", [])[-1].get("endIndex") - 1
    safe_batch_update(doc_id, [{"insertText": {"location": {"index": end_pos}, "text": "Firmas (responsables)\n"}}])

    doc = docs.documents().get(documentId=doc_id).execute()
    end_pos = doc.get("body", {}).get("content", [])[-1].get("endIndex") - 1
    safe_batch_update(doc_id, [{"insertTable": {"rows": 2, "columns": 2, "location": {"index": end_pos}}}])

    firmas_data = [
        [
            "\n\n_________________________________________\nEduardo José Londoño Rengifo\nLíder de Semaforización Electrónica\nSecretaría de Movilidad Distrital\nC.C.: ___________________________________",
            "\n\n_________________________________________\nJuan José Moreno\nUnión Temporal SCC-SITS 2023\nC.C.: ___________________________________"
        ],
        [
            "\n\n_________________________________________\nJimmy Ricardo Opayome Alvarado\nContratista – Secretaría de Movilidad Distrital\nC.C.: 94.381.543",
            "\n\n_________________________________________\nLuis Eduardo Mendoza\nUnión Temporal SCC-SITS 2023\nC.C.: 1.022.391.045"
        ]
    ]

    doc = docs.documents().get(documentId=doc_id).execute()
    f_tbl = None
    for el in reversed(doc.get("body", {}).get("content", [])):
        if "table" in el and len(el["table"].get("tableRows", [])) == 2 and el["table"].get("columns") == 2:
            f_tbl = el
            break

    f_pts = []
    for r_i, row in enumerate(f_tbl["table"].get("tableRows", [])):
        for c_i, cell in enumerate(row.get("tableCells", [])):
            p_idx = cell.get("content", [])[0].get("startIndex")
            f_pts.append((p_idx, firmas_data[r_i][c_i]))
    f_pts.sort(key=lambda x: x[0], reverse=True)
    safe_batch_update(doc_id, [{"insertText": {"location": {"index": p[0]}, "text": p[1]}} for p in f_pts])

    # Style Firmas Table (APA 9 pt uniform)
    doc = docs.documents().get(documentId=doc_id).execute()
    for el in reversed(doc.get("body", {}).get("content", [])):
        if "table" in el and len(el["table"].get("tableRows", [])) == 2 and el["table"].get("columns") == 2:
            f_start = el.get("startIndex")
            f_end = el.get("endIndex")
            st_reqs = [
                {
                    "updateTextStyle": {
                        "range": {"startIndex": f_start, "endIndex": f_end},
                        "textStyle": {"weightedFontFamily": {"fontFamily": "Arial"}, "fontSize": {"magnitude": 9, "unit": "PT"}, "bold": False},
                        "fields": "weightedFontFamily,fontSize,bold"
                    }
                }
            ]
            for c_i in [0, 1]:
                st_reqs.append({
                    "updateTableColumnProperties": {
                        "tableStartLocation": {"index": f_start},
                        "columnIndices": [c_i],
                        "tableColumnProperties": {"widthType": "FIXED_WIDTH", "width": {"magnitude": 237, "unit": "PT"}},
                        "fields": "widthType,width"
                    }
                })
            safe_batch_update(doc_id, st_reqs)
            break

    # Final Closing Note
    doc = docs.documents().get(documentId=doc_id).execute()
    end_pos = doc.get("body", {}).get("content", [])[-1].get("endIndex") - 1
    nota_final = (
        f"\nNOTA: Se anexan ocho (8) Fichas de Inspección Técnica suscritas en sitio (#35, #36, #37, #38, #39, #40, #41 y #42), "
        f"ciento cincuenta y seis ({tot_all_photos}) fotografías georreferenciadas Timemark y diecinueve ({tot_all_videos}) videos de soporte alojados en el repositorio digital de Google Drive ('8. SSI - 2026').\n"
    )
    safe_batch_update(doc_id, [{"insertText": {"location": {"index": end_pos}, "text": nota_final}}])

    # =========================================================================
    # GLOBAL APA 7th EDITION TYPOGRAPHY STANDARDIZATION PASS
    # =========================================================================
    print("🎨 Aplicando estandarización tipográfica global bajo Normas APA 7.ª Edición...")
    doc = docs.documents().get(documentId=doc_id).execute()
    apa_reqs = []

    level1_exact = {
        "ASISTENTES:", "AUSENTES:", "INVITADO:", "ORDEN DEL DÍA:", "DESARROLLO:",
        "1. Marco Jurídico y Alcance de la Diligencia",
        "2. Balance Consolidado de Presencia Física, Línea Base CCD y Condición Operativa en Terreno",
        "3. Detalle de Verificación Técnica en Campo, Observaciones CCD y Fichas de Inspección por Intersección",
        "4. Matriz General de Cierre y Trazabilidad del 100% de las 55 Intersecciones (Actas 1 a 4 vs. Línea Base CCD y Tabla 5.4)",
        "TAREAS Y COMPROMISOS ESTABLECIDOS EN ESTA REUNIÓN",
        "Firmas (responsables)"
    }

    for i, el in enumerate(doc.get("body", {}).get("content", [])):
        if "table" in el:
            if i <= 3:
                t_start = el.get("startIndex")
                t_end = el.get("endIndex")
                apa_reqs.append({
                    "updateTextStyle": {
                        "range": {"startIndex": t_start, "endIndex": t_end},
                        "textStyle": {"weightedFontFamily": {"fontFamily": "Arial"}, "fontSize": {"magnitude": 9, "unit": "PT"}},
                        "fields": "weightedFontFamily,fontSize"
                    }
                })
        elif "paragraph" in el:
            p_start = el.get("startIndex")
            p_end = el.get("endIndex")
            raw_txt = ptext(el["paragraph"]).strip()
            if not raw_txt or p_end - p_start <= 1:
                continue

            is_l1 = raw_txt in level1_exact
            is_l2 = (
                raw_txt == "Constancia y Reserva Legal Expresa"
                or raw_txt.startswith("Tabla 1.")
                or raw_txt.startswith("Tabla 3.")
                or raw_txt.startswith("Tabla 4.")
                or re.match(r"^3\.\d+\.\s+Intersección Ficha Técnica", raw_txt) is not None
                or raw_txt.startswith("Por Secretaría de Movilidad Distrital:")
                or raw_txt.startswith("Por Unión Temporal SCC-SITS 2023")
            )
            is_l3 = (
                raw_txt.startswith("Diagnóstico Operativo y Soporte Documental")
                or raw_txt.startswith("Registro Fotográfico de Evidencias en Sitio")
            )

            if is_l1:
                apa_reqs.append({
                    "updateTextStyle": {
                        "range": {"startIndex": p_start, "endIndex": p_end - 1},
                        "textStyle": {"weightedFontFamily": {"fontFamily": "Arial"}, "fontSize": {"magnitude": 11, "unit": "PT"}, "bold": True, "italic": False},
                        "fields": "weightedFontFamily,fontSize,bold,italic"
                    }
                })
                apa_reqs.append({
                    "updateParagraphStyle": {
                        "range": {"startIndex": p_start, "endIndex": p_end},
                        "paragraphStyle": {"alignment": "START", "lineSpacing": 115.0, "spaceAbove": {"magnitude": 10, "unit": "PT"}, "spaceBelow": {"magnitude": 4, "unit": "PT"}},
                        "fields": "alignment,lineSpacing,spaceAbove,spaceBelow"
                    }
                })
            elif is_l2:
                apa_reqs.append({
                    "updateTextStyle": {
                        "range": {"startIndex": p_start, "endIndex": p_end - 1},
                        "textStyle": {"weightedFontFamily": {"fontFamily": "Arial"}, "fontSize": {"magnitude": 11, "unit": "PT"}, "bold": True, "italic": False},
                        "fields": "weightedFontFamily,fontSize,bold,italic"
                    }
                })
                apa_reqs.append({
                    "updateParagraphStyle": {
                        "range": {"startIndex": p_start, "endIndex": p_end},
                        "paragraphStyle": {"alignment": "START", "lineSpacing": 115.0, "spaceAbove": {"magnitude": 8, "unit": "PT"}, "spaceBelow": {"magnitude": 3, "unit": "PT"}},
                        "fields": "alignment,lineSpacing,spaceAbove,spaceBelow"
                    }
                })
            elif is_l3:
                apa_reqs.append({
                    "updateTextStyle": {
                        "range": {"startIndex": p_start, "endIndex": p_end - 1},
                        "textStyle": {"weightedFontFamily": {"fontFamily": "Arial"}, "fontSize": {"magnitude": 11, "unit": "PT"}, "bold": True, "italic": True},
                        "fields": "weightedFontFamily,fontSize,bold,italic"
                    }
                })
                apa_reqs.append({
                    "updateParagraphStyle": {
                        "range": {"startIndex": p_start, "endIndex": p_end},
                        "paragraphStyle": {"alignment": "START", "lineSpacing": 115.0, "spaceAbove": {"magnitude": 6, "unit": "PT"}, "spaceBelow": {"magnitude": 2, "unit": "PT"}},
                        "fields": "alignment,lineSpacing,spaceAbove,spaceBelow"
                    }
                })
            else:
                apa_reqs.append({
                    "updateTextStyle": {
                        "range": {"startIndex": p_start, "endIndex": p_end - 1},
                        "textStyle": {"weightedFontFamily": {"fontFamily": "Arial"}, "fontSize": {"magnitude": 11, "unit": "PT"}, "bold": False, "italic": False},
                        "fields": "weightedFontFamily,fontSize,bold,italic"
                    }
                })
                apa_reqs.append({
                    "updateParagraphStyle": {
                        "range": {"startIndex": p_start, "endIndex": p_end},
                        "paragraphStyle": {"alignment": "JUSTIFIED", "lineSpacing": 115.0, "spaceAbove": {"magnitude": 0, "unit": "PT"}, "spaceBelow": {"magnitude": 4, "unit": "PT"}},
                        "fields": "alignment,lineSpacing,spaceAbove,spaceBelow"
                    }
                })

    for k in range(0, len(apa_reqs), 100):
        safe_batch_update(doc_id, apa_reqs[k:k+100])

    print(f"\n✅ Documento Google Docs Cuarta Acta actualizado in-place: {doc_id}")

    print("\n📄 Exportando documento a PDF oficial vía stream HTTP...")
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
    export_url = f"https://docs.google.com/document/d/{doc_id}/export?format=pdf"
    r = requests.get(export_url, headers={"Authorization": f"Bearer {creds.token}"}, stream=True)
    r.raise_for_status()
    with open(OUT_PDF_PATH, "wb") as fh:
        for chunk in r.iter_content(chunk_size=65536):
            if chunk:
                fh.write(chunk)
    pdf_size_mb = os.path.getsize(OUT_PDF_PATH) / (1024 * 1024)
    print(f"  ✓ PDF generado: {OUT_PDF_PATH} ({pdf_size_mb:.2f} MB)")

    media = MediaFileUpload(OUT_PDF_PATH, mimetype="application/pdf", resumable=True)
    drive.files().update(fileId=PDF_ACTAS_ID, media_body=media, fields="id, name, modifiedTime").execute()
    print(f"  ✓ PDF actualizado in-place en Carpeta Actas SSI ({PDF_ACTAS_ID})")

if __name__ == "__main__":
    main()
