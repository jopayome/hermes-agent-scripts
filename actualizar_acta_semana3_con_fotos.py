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

DOC_ID = "1Rqs_8MOEzFTOgbqoxxT_C8ErVcWu_hHmD9Ku4cYwOPg"
PDF_ACTAS_ID = "1-ckHypJ6l_l8GaYwhZ6lk_J5kWBtoF8z"
PDF_OB02_ID = "1R8KpFxrft8tu1qXi8C89me624uTJ3OUS"
BASE_DIR = "/root/hermes-agent" if os.path.exists("/root/hermes-agent/data_acta_semana3.json") else "/Users/jimmyopayome/Documents/ia"
OUT_PDF_PATH = f"{BASE_DIR}/entregables_binarios/ACTA_Tercera_Verificacion_Campo_SSI_Corredores_2_5_y_6.pdf"
os.makedirs(os.path.dirname(OUT_PDF_PATH), exist_ok=True)

with open(f"{BASE_DIR}/data_acta_semana3.json") as f:
    DATA_SEMANA3 = json.load(f)

with open(f"{BASE_DIR}/planillas_semana3.json") as f:
    PLANILLAS_MANIFEST = json.load(f)

with open(f"{BASE_DIR}/photos_semana3.json") as f:
    PHOTOS_MANIFEST = json.load(f)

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
    print(f"🚀 Actualizando Tercera Acta Consolidada SSI ({len(DATA_SEMANA3)} Intersecciones) incorporando {tot_all_photos} fotos de campo y alineación 100% CCD + Tabla 5.4...")
    doc_id = DOC_ID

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

    total_insumos_ccd = sum(d["total_ccd"] for d in DATA_SEMANA3)
    total_insumos_campo = sum(d["total_campo"] for d in DATA_SEMANA3)
    total_ccd_func = sum(d["ccd_func"] for d in DATA_SEMANA3)
    total_ccd_nofunc = sum(d["ccd_nofunc"] for d in DATA_SEMANA3)
    pct_presencia = (total_insumos_campo / total_insumos_ccd) * 100.0

    sec1_2_text = (
        "1. Marco Jurídico y Alcance de la Diligencia\n"
        "En desarrollo de las gestiones de cierre del Contrato No. 4152.010.26.1.003.2023 en su componente de suministro "
        "(Lote 2 – Componente 2: Despliegue de la infraestructura física y lógica SSI e ITS), suscrito entre la "
        "Secretaría de Movilidad Distrital y la Unión Temporal SCC-SITS 2023 (NIT 901.703.671-8, integrada por Cross Zlin S.A.S. 50%, "
        "SKG Tecnología S.A.S. 40% e Inv. Construcciones e Ingeniería CDJ Group S.A.S. 10%), cuyo plazo de ejecución "
        "finalizó el 22 de abril de 2025 sin recibo a satisfacción, y en cumplimiento de las directrices impartidas en el "
        "Oficio No. 202641520200032371 del 28 de septiembre de 2026 (Secretario Sergio Moncayo), se adelantaron las jornadas de "
        "verificación técnica en campo los días 27 y 29 de octubre y 03 de noviembre de 2026 bajo la coordinación técnica de Eduardo José Londoño Rengifo "
        "(Líder de Semaforización Electrónica), el apoyo a la supervisión del Ing. Jimmy Ricardo Opayome Alvarado, el delegado operativo de Movilidad "
        "Alexander Castillo y el delegado técnico de la UT-SCC-SITS 2023 Luis Eduardo Mendoza, tomando como insumo de contraste el inventario "
        "base y las observaciones de estado funcional levantadas por el tercero independiente Corporación Colombia Digital (CCD).\n"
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
        f"En la presente acta se consolidan dieciocho (18) intersecciones correspondientes a tres corredores estratégicos del proyecto SSI: "
        "Corredor 2 (Calle 13 con Carrera 102 [Ficha #16], Calle 13 con Calle 14 [Ficha #31], Calle 13 con Diagonal 23 [Ficha #32], "
        "Calle 13 con Carrera 23 [Ficha #33] y Calle 13 con Carrera 20 [Ficha #34]), Corredor 5 (Autopista Calles 25 y 26 con Carreras 8 [Ficha #43], "
        "5 [Ficha #44] y 10 [Ficha #45]) y Corredor 6 (Transversal 25 y Carrera 23: Calles 23/25 [Ficha #46], 28 [Ficha #47], Transv. 25 [Ficha #48], "
        "Calle 33C [Ficha #49], Transv. 29 [Ficha #50], Calle 34 [Ficha #51], Calle 44 [Ficha #52], Calle 52 [Ficha #53], Calle 30 [Ficha #54] "
        f"y Transversal 29 con Transversal 25 [Ítem #55]), soportadas en diecisiete (17) Fichas de Inspección Técnica firmadas en sitio y "
        f"noventa y cinco ({tot_all_photos}) fotografías georreferenciadas en sitio con sello Timemark alojadas en las dieciocho (18) carpetas del repositorio oficial '8. SSI - 2026'.\n"
        "El balance técnico y cuantitativo consolidado arroja las siguientes conclusiones:\n"
        f"• Total de insumos registrados en línea base CCD (18 intersecciones): {total_insumos_ccd} unidades ({total_ccd_func} catalogadas por CCD como 'Instalado Funcional' y {total_ccd_nofunc} como 'Instalado no funcional').\n"
        f"• Total de insumos verificados físicamente en terreno: {total_insumos_campo} de {total_insumos_ccd} unidades ({pct_presencia:.2f}% de presencia física constatada en sitio).\n"
        "• Intersecciones sin desglose de activos en base CCD (0 unidades en inventario CCD): Ficha #16 (Calle 13 con Carrera 102) e Ítem #55 (Transversal 29 con Transversal 25 / Diagonal 18 con Transversal 25), verificadas en campo operando con equipamiento de la Secretaría de Movilidad.\n"
        "• Intersecciones calificadas como NO FUNCIONALES / NO ACEPTADAS para recepción en Tabla 5.4 (2 intersecciones): Ficha #34 (Calle 13 con Carrera 20, 36 insumos en base CCD, apagada en modalidad Dual* con pedestal demolido y sin gabinete/controlador en sitio) y Ficha #51 (Calle 34 con Carrera 23, operando con equipos SSI y módulos tenues, pero con falta de 1 semáforo S1 por accidente de tránsito [10/11 verificados]).\n"
        "• Nodo sin instalación física de activos en vía: Ficha #47 (Transversal 25 con Calle 28 y 30 - Nodo Calle 28, 4 insumos en base CCD), constatándose que no existe controlador ni gabinete de SSI en la Calle 28, habiéndose concentrado en el nodo Calle 30 (Ficha #54).\n"
        "• Elementos faltantes reportados en planillas de campo (6 unidades en cruces contabilizados): un (1) poste T1 siniestrado por accidente del 27/06/2026 en C13 K23 (0/1); tres (3) semáforos vehiculares S1 (uno en C13 K23 [7/8], uno en C25/26 K8 [26/27] y uno en C34 K23 [10/11]); y dos (2) semáforos peatonales S3 (uno en C25/26 K8 [16/17] y uno en C25/26 K10 [6/7]). Adicionalmente, se identificó una (1) ménsula de 3.50 m adicional en C25/26 K10.\n"
        "• Alineación con Tabla 5.4 del Informe Técnico Oficial (18 intersecciones):\n"
        "  - FUNCIONAL — Validado y aceptado para recepción (SSI): una (1) intersección (Ficha #31 Calle 13 con Calle 14).\n"
        "  - FUNCIONAL — Validado en campo (Dual*): cuatro (4) intersecciones (Ficha #33 C13 K23, Ficha #43 C25/26 K8, Ficha #44 C25 K5 y Ficha #45 C25/26 K10).\n"
        "  - FUNCIONAL — Validado en campo (SECRETARIA DE MOVILIDAD): once (11) intersecciones (Ficha #16 C13 K102, Ficha #32 C13 D23, Ficha #46 C23/25 K23, Ficha #47 C28 TV25, Ficha #48 T25 K23, Ficha #49 C33C K23, Ficha #50 T29 K23, Ficha #52 C44 K23, Ficha #53 C52 K23, Ficha #54 C30 TV25 e Ítem #55 T29 TV25).\n"
        "  - NO FUNCIONAL — Validado y NO aceptado para recepción: dos (2) intersecciones (Ficha #34 C13 K20 [Dual*] y Ficha #51 C34 K23 [SSI]).\n"
        "Tabla 1. Resumen Ejecutivo de Verificación Física en Terreno, Línea Base CCD y Clasificación Tabla 5.4 por Intersección\n"
    )
    safe_batch_update(doc_id, [{"insertText": {"location": {"index": idx_desarrollo}, "text": sec1_2_text}}])

    # Summary Table
    sum_rows = [
        ["Ficha", "Intersección / Dirección", "Código", "Fecha / Hora", "Controlador (SN)", "Cant. (Campo / CCD)", "Línea Base CCD (Func./No Func.)", "Clasificación Tabla 5.4"]
    ]
    for sp in DATA_SEMANA3:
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
        f"18 Intersecciones (17 Planillas y {tot_all_photos} Fotos)",
        "Corredores 2, 5 y 6",
        "27-Oct al 03-Nov-26",
        "10 Controladores SSI",
        f"{total_insumos_campo} / {total_insumos_ccd} ({pct_presencia:.2f}%)",
        f"{total_ccd_func} F / {total_ccd_nofunc} NF",
        "16 Funcionales / 2 No Funcionales"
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

    # Section 3
    doc = docs.documents().get(documentId=doc_id).execute()
    end_pos = doc.get("body", {}).get("content", [])[-1].get("endIndex") - 1
    safe_batch_update(doc_id, [{"insertText": {"location": {"index": end_pos}, "text": "3. Detalle de Verificación Técnica en Campo, Observaciones CCD y Fichas de Inspección por Intersección\n"}}])

    for idx_sub, sp in enumerate(DATA_SEMANA3, 1):
        ficha_no = sp["ficha"]
        cruce = sp["cruce"]
        p_info = PHOTOS_MANIFEST.get(cruce, {})
        photo_list = p_info.get("photos", [])
        tot_photos = p_info.get("total_photos", 0)
        folder_name = p_info.get("folder_name", cruce)
        folder_link = p_info.get("folder_link", "")

        print(f"  -> Insertando Subsección 3.{idx_sub}: Ficha #{ficha_no:02d} ({cruce}) [{tot_photos} fotos]...")

        planilla_info = PLANILLAS_MANIFEST.get(cruce, {})
        planilla_thumb = get_fresh_thumb(planilla_info.get("id", ""))

        doc = docs.documents().get(documentId=doc_id).execute()
        end_pos = doc.get("body", {}).get("content", [])[-1].get("endIndex") - 1

        pct_cruce = (sp["total_campo"] / sp["total_ccd"]) * 100.0 if sp["total_ccd"] > 0 else 100.0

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

        doc = docs.documents().get(documentId=doc_id).execute()
        end_pos = doc.get("body", {}).get("content", [])[-1].get("endIndex") - 1

        maint_pdf_bullet = (
            f"• Ficha individual de requerimiento de mantenimiento S1-S3-S4 (diagnóstico CCD): {sp['pdf_maint']}.\n"
            if sp.get("pdf_maint") else ""
        )
        planilla_bullet = (
            f"• Ficha de Inspección Técnica firmada en terreno: Archivo oficial en Google Drive ('{planilla_info.get('name', 'Planilla')}', Enlace: {planilla_info.get('webViewLink', '')}).\n"
            if planilla_info.get("id") else
            "• Soporte de verificación en terreno: Inspeccionada por comisión técnica el 03/11/2026 con siete (7) fotografías georreferenciadas Timemark en sitio.\n"
        )
        photo_repo_bullet = (
            f"• Repositorio digital de soporte ({tot_photos} fotografías de campo con sello Timemark en alta resolución): Carpeta '{folder_name}' en Google Drive ({folder_link}).\n"
            if tot_photos > 0 else ""
        )

        obs_and_photo_hdr = (
            f"Diagnóstico Operativo y Soporte Documental ({cruce})\n"
            f"{planilla_bullet}"
            f"{maint_pdf_bullet}"
            f"{photo_repo_bullet}"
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
            f"• Fotografías Timemark en sitio: {tot_photos} evidencias\n"
            f"• Controlador verificado: {sp['controlador_sn']}\n"
            f"• Clasificación Tabla 5.4: {sp['condicion_general']}\n"
            f"• Comisión que suscribe: {sp['firmas']}."
        )

        # Select photos: 4 if >=4, 2 if in (2,3), 1 if ==1
        if len(photo_list) >= 4:
            p_candidates = [photo_list[0], photo_list[len(photo_list)//3], photo_list[(2*len(photo_list))//3], photo_list[-1]]
            photo_rows = 2
        elif len(photo_list) >= 2:
            p_candidates = [photo_list[0], photo_list[-1]]
            photo_rows = 1
        elif len(photo_list) == 1:
            p_candidates = [photo_list[0]]
            photo_rows = 1
        else:
            p_candidates = []
            photo_rows = 0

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

        if len(p_candidates) == 1:
            photo_cells.append((0, 1, f"Evidencia fotográfica georreferenciada con sello Timemark ({cruce}) disponible en alta resolución en la carpeta '{folder_name}' de Google Drive.", None, 0, 0))

        ficha_fig_num = len(p_candidates) + 1
        last_row_idx = grid_rows - 1
        if planilla_thumb:
            photo_cells.append((last_row_idx, 0, f"\nFigura 3.{idx_sub}.{ficha_fig_num}. Ficha de Inspección Técnica #{ficha_no:02d} suscrita en sitio ({cruce}).", planilla_thumb, 185, 240))
        else:
            photo_cells.append((last_row_idx, 0, f"Constancia Técnica #{ficha_no:02d} ({cruce}): Intersección sin ítems en base CCD, respaldada con {tot_photos} fotografías Timemark en la carpeta '{folder_name}'.", None, 0, 0))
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

    # Section 4: Compromisos
    doc = docs.documents().get(documentId=doc_id).execute()
    end_pos = doc.get("body", {}).get("content", [])[-1].get("endIndex") - 1
    safe_batch_update(doc_id, [{"insertText": {"location": {"index": end_pos}, "text": "TAREAS Y COMPROMISOS ESTABLECIDOS EN ESTA REUNIÓN\n"}}])

    doc = docs.documents().get(documentId=doc_id).execute()
    end_pos = doc.get("body", {}).get("content", [])[-1].get("endIndex") - 1
    safe_batch_update(doc_id, [{"insertTable": {"rows": 4, "columns": 3, "location": {"index": end_pos}}}])

    tareas_data = [
        ["QUÉ HACER", "RESPONSABLE", "FECHA COMPROMISO"],
        [
            f"Custodiar en el archivo contractual oficial las diecisiete (17) Fichas de Inspección Técnica suscritas en sitio (#16, #31, #32, #33, #34, #43, #44, #45, #46, #47, #48, #49, #50, #51, #52, #53 y #54), la constancia de verificación de T29 TV25 (#55) y el respaldo de noventa y cinco ({tot_all_photos}) fotografías georreferenciadas de los {total_insumos_campo} insumos constatados en terreno.",
            "Jimmy Ricardo Opayome Alvarado",
            "11/11/2026"
        ],
        [
            "Remitir a la mesa técnica y financiera de liquidación bilateral el informe consolidado de novedades: seis (6) elementos faltantes en terreno, un (1) poste T1 siniestrado en C13 K23, una (1) ménsula adicional de 3.50 m en C25/26 K10, y las dos (2) intersecciones calificadas como No Funcionales / No Aceptadas para recepción (C13 K20 y C34 K23).",
            "Eduardo José Londoño Rengifo / Jimmy Ricardo Opayome Alvarado",
            "13/11/2026"
        ],
        [
            "Definir en mesa técnica con la Secretaría de Movilidad el plan de migración funcional para las intersecciones que cuentan con controladores Cross Rs4s instalados en gabinete pero continúan operadas por equipos de la Secretaría de Movilidad o en modalidad Dual*.",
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

    # Section 5: Firmas (Strict compliance with AGENTS.md: Eduardo Londoño, Jimmy Opayome, Juan José Moreno, Luis Eduardo Mendoza)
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

    doc = docs.documents().get(documentId=doc_id).execute()
    end_pos = doc.get("body", {}).get("content", [])[-1].get("endIndex") - 1
    nota_final = (
        f"\nNOTA: Se anexan diecisiete (17) Fichas de Inspección Técnica suscritas en sitio (#16, #31, #32, #33, #34, #43, #44, #45, #46, #47, #48, #49, #50, #51, #52, #53 y #54), "
        f"la constancia de campo de T29 TV25 (#55) y noventa y cinco ({tot_all_photos}) fotografías georreferenciadas de presencia en campo alojadas en las dieciocho (18) carpetas del repositorio digital oficial de Google Drive ('8. SSI - 2026').\n"
    )
    safe_batch_update(doc_id, [{"insertText": {"location": {"index": end_pos}, "text": nota_final}}])

    print("🎨 Aplicando estandarización tipográfica global bajo Normas APA 7.ª Edición...")
    doc = docs.documents().get(documentId=doc_id).execute()
    apa_reqs = []

    level1_exact = {
        "ASISTENTES:", "AUSENTES:", "INVITADO:", "ORDEN DEL DÍA:", "DESARROLLO:",
        "1. Marco Jurídico y Alcance de la Diligencia",
        "2. Balance Consolidado de Presencia Física, Línea Base CCD y Condición Operativa en Terreno",
        "3. Detalle de Verificación Técnica en Campo, Observaciones CCD y Fichas de Inspección por Intersección",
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

    print(f"\n✅ Documento Google Docs actualizado in-place: {doc_id}")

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
    print(f"  ✓ PDF guardado: {OUT_PDF_PATH} ({pdf_size_mb:.2f} MB)")

    for target_pdf_id, label in [(PDF_ACTAS_ID, "Carpeta Actas SSI"), (PDF_OB02_ID, "CUOTA 2 / OBLIGACION 02")]:
        media = MediaFileUpload(OUT_PDF_PATH, mimetype="application/pdf", resumable=True)
        drive.files().update(fileId=target_pdf_id, media_body=media, fields="id, name, modifiedTime").execute()
        print(f"  ✓ PDF actualizado in-place en {label} ({target_pdf_id})")

if __name__ == "__main__":
    main()
