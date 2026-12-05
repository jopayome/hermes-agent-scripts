#!/usr/bin/env python3
import sys, os, io, json, time, re
import requests
from pathlib import Path
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google.auth.transport.requests import Request

TOKEN_PATH = Path("/root/.hermes/google_token.json")
creds = Credentials.from_authorized_user_file(str(TOKEN_PATH))
if creds.expired and creds.refresh_token:
    creds.refresh(Request())

drive = build("drive", "v3", credentials=creds)
docs = build("docs", "v1", credentials=creds)

# Copy from Jimmy's refined & approved Acta 086 template
TEMPLATE_ACTA_086_ID = "1n7HBHNU2lyDjdsDRtf_OYZy2nHEbmnjkC9kh5nQbLUY"
DEST_FOLDER_ID = "1FHgNwNYF0B-hGRWN-hDyJ7ssefPNhM3B"

with open("/root/hermes-agent/data_acta_semana3.json") as f:
    DATA_SEMANA3 = json.load(f)

with open("/root/hermes-agent/planillas_semana3.json") as f:
    PLANILLAS_MANIFEST = json.load(f)

def safe_batch_update(doc_id, reqs):
    if not reqs:
        return
    for attempt in range(10):
        try:
            res = docs.documents().batchUpdate(documentId=doc_id, body={"requests": reqs}).execute()
            time.sleep(1.15)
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
    for attempt in range(5):
        try:
            meta = drive.files().get(fileId=file_id, fields="thumbnailLink").execute()
            t = meta.get("thumbnailLink", "")
            if t:
                return t.replace("=s220", "=s1200")
            time.sleep(1)
        except Exception as e:
            time.sleep(1.5)
    return ""

def main():
    print("🚀 Iniciando generación de Tercera Acta Consolidada de Verificación en Campo SSI (16 Fichas)...")

    doc_name = "ACTA DE REUNIÓN - Verificación en Campo Inventario SSI Corredores 2, 5 y 6 (16 Fichas Técnicas de Inspección en Sitio)"
    pdf_name = "ACTA - Verificación en Campo Inventario SSI Corredores 2, 5 y 6 (16 Fichas Técnicas).pdf"

    # Remove previous copies in DEST_FOLDER_ID
    rem_files = drive.files().list(
        q=f"'{DEST_FOLDER_ID}' in parents and trashed=false",
        fields="files(id, name)"
    ).execute().get("files", [])
    for f in rem_files:
        if f["name"] in (doc_name, pdf_name) or "Corredores 2, 5 y 6" in f["name"]:
            print(f"🗑️ Reemplazando versión previa: {f['name']} ({f['id']})")
            drive.files().delete(fileId=f["id"]).execute()

    # Copy from Acta 086 template
    copied = drive.files().copy(
        fileId=TEMPLATE_ACTA_086_ID,
        body={"name": doc_name, "parents": [DEST_FOLDER_ID]},
        fields="id, webViewLink"
    ).execute()
    doc_id = copied["id"]
    doc_link = copied["webViewLink"]
    print(f"📄 Documento Google Docs Creado: {doc_id}")
    print(f"🔗 Enlace: {doc_link}")

    # Header and General info updates
    header_reqs = [
        {
            "replaceAllText": {
                "containsText": {"text": "ACTA No. 4152.010.14.12.086.", "matchCase": False},
                "replaceText": "ACTA No. 4152.010.14.12._____."
            }
        },
        {
            "replaceAllText": {
                "containsText": {"text": "26/10/2026", "matchCase": True},
                "replaceText": "03/11/2026"
            }
        },
        {
            "replaceAllText": {
                "containsText": {"text": "Verificación técnica de presencia física de insumos en campo (Cierre del Contrato No. 4152.010.26.1.003.2023 en su componente de suministro - Lote 2 / Oficio No. 202641520200032371).", "matchCase": False},
                "replaceText": "Verificación técnica de presencia física de insumos en campo y consolidación de estado operativo (Cierre del Contrato No. 4152.010.26.1.003.2023 en su componente de suministro - Lote 2 / Oficio No. 202641520200032371)."
            }
        },
        {
            "replaceAllText": {
                "containsText": {"text": "en doce (12) intersecciones del Corredor 1 – Calle 16 y Calle 19 (Ítems 01, 02, 03, 04, 05, 08, 09, 10, 11 y 12; excluyendo los cruces en falla/apagados C16 K85C y C16 K83), tomando como referencia el inventario base elaborado por el tercero independiente Corporación Colombia Digital (CCD), lectura de seriales en placa y consolidación de respaldo fotográfico de presencia.", "matchCase": False},
                "replaceText": "en dieciséis (16) intersecciones correspondientes al cierre del Corredor 2 (Calle 13 Oriente), Corredor 5 (Autopista Calles 25 y 26) y Corredor 6 (Transversal 25 y Carrera 23), soportadas en dieciséis (16) Fichas de Inspección Técnica suscritas en sitio durante el 29 de octubre y 03 de noviembre de 2026, tomando como referencia el inventario base de la Corporación Colombia Digital (CCD), lectura de seriales en placa y consolidación de respaldo documental y fotográfico de presencia."
            }
        }
    ]
    safe_batch_update(doc_id, header_reqs)

    # Delete content after DESARROLLO:
    doc = docs.documents().get(documentId=doc_id).execute()
    body = doc.get("body", {}).get("content", [])
    idx_desarrollo = None
    doc_end = body[-1].get("endIndex") - 1
    for el in body:
        if "paragraph" in el and ptext(el["paragraph"]).strip() == "DESARROLLO:":
            idx_desarrollo = el.get("endIndex")
            break

    safe_batch_update(doc_id, [{"deleteContentRange": {"range": {"startIndex": idx_desarrollo, "endIndex": doc_end}}}])

    doc = docs.documents().get(documentId=doc_id).execute()
    for el in doc.get("body", {}).get("content", []):
        if "paragraph" in el and ptext(el["paragraph"]).strip() == "DESARROLLO:":
            idx_desarrollo = el.get("endIndex")
            break

    total_insumos_ccd = sum(d["total_ccd"] for d in DATA_SEMANA3)
    total_insumos_campo = sum(d["total_campo"] for d in DATA_SEMANA3)
    pct_presencia = (total_insumos_campo / total_insumos_ccd) * 100.0

    sec1_2_text = (
        "1. Marco Jurídico y Alcance de la Diligencia\n"
        "En desarrollo de las gestiones de cierre del Contrato No. 4152.010.26.1.003.2023 en su componente de suministro "
        "(Lote 2 – Componente 2: Despliegue de la infraestructura física y lógica SSI e ITS), suscrito entre la "
        "Secretaría de Movilidad Distrital y la Unión Temporal SCC-SITS 2023 (NIT 901.703.671-8, integrada por Cross Zlin S.A.S. 50%, "
        "SKG Tecnología S.A.S. 40% e Inv. Construcciones e Ingeniería CDJ Group S.A.S. 10%), cuyo plazo de ejecución "
        "finalizó el 22 de abril de 2025 sin recibo a satisfacción, y en cumplimiento de las directrices impartidas en el "
        "Oficio No. 202641520200032371 del 28 de septiembre de 2026 (Secretario Sergio Moncayo), se adelantaron las jornadas de "
        "verificación técnica en campo los días 29 de octubre y 03 de noviembre de 2026 bajo la coordinación técnica de Eduardo José Londoño Rengifo "
        "(Líder de Semaforización Electrónica), el apoyo a la supervisión del Ing. Jimmy Ricardo Opayome Alvarado, el delegado operativo de Movilidad "
        "Alexander Castillo y el delegado técnico de la UT-SCC-SITS 2023 Luis Eduardo Mendoza, tomando como insumo de contraste el inventario "
        "base levantado por el tercero independiente Corporación Colombia Digital (CCD).\n"
        "Constancia y Reserva Legal Expresa\n"
        "Se deja constancia expresa de que la presente verificación técnica y recepción provisional de inventario sobre bienes que hacen parte de "
        "la Alcaldía Distrital de Santiago de Cali – Secretaría de Movilidad Distrital tiene como propósito consolidar la base cuantitativa, "
        "técnica y de diagnóstico de estado operativa previa para las mesas de liquidación bilateral del contrato (reactivadas mediante "
        "Oficio No. 202641520200018301 del 01/06/2026 y Oficio No. 202641520200032371 del 28/09/2026). En consecuencia, la suscripción "
        "de la presente acta no constituye recibo a satisfacción parcial ni definitivo del objeto contractual, no convalida la operatividad "
        "de tráfico adaptativo ni la integración lógica con la central SCALA, y no implica desistimiento, renuncia ni allanamiento respecto de "
        "las pretensiones que cursan en la demanda de controversias contractuales ante el Tribunal Administrativo del Valle del Cauca bajo el "
        "Radicado No. 76001-23-33-000-2025-00858-00.\n"
        "2. Balance Consolidado de Presencia Física y Condición Operativa en Terreno\n"
        "Durante las jornadas técnicas del 29 de octubre y 03 de noviembre de 2026 se inspeccionaron dieciséis (16) intersecciones "
        "correspondientes a tres corredores estratégicos: Corredor 2 cierre oriental (Calle 13 con Calle 14, Diagonal 23, Carrera 23 y Carrera 20), "
        "Corredor 5 (Autopista Calles 25 y 26 con Carreras 8, 10 y 5) y Corredor 6 (Transversal 25 y Carrera 23: Calles 23/25, 28/30, 33C, 34, 44, 52 y Transversales 25 y 29), "
        "consignadas en dieciséis (16) Fichas de Inspección Técnica firmadas en sitio (#31, #32, #33, #34, #43, #44, #45, #46, #47, #48, #49, #50, #51, #52, #53 y #54). "
        "El balance técnico y cuantitativo consolidado arroja las siguientes conclusiones:\n"
        f"• Total de insumos registrados en línea base CCD (16 intersecciones): {total_insumos_ccd} unidades.\n"
        f"• Total de insumos verificados físicamente en terreno: {total_insumos_campo} de {total_insumos_ccd} unidades ({pct_presencia:.2f}% de presencia física constatada en sitio).\n"
        "• Intersección no recibible en esta diligencia: Ficha Técnica #34 (Calle 13 con Carrera 20, 36 insumos en inventario base), excluida de recepción provisional por encontrarse el cruce completamente apagado y con pedestal demolido.\n"
        "• Nodo sin instalación física de activos: Ficha Técnica #47 (Transversal 25 con Calle 28 y 30 - Nodo Calle 28, 4 insumos en inventario base), constatándose que el contratista no instaló mobiliario ni controlador en la Calle 28, habiendo concentrado el gabinete y equipos del par vial en el nodo de la Calle 30 (Ficha #54).\n"
        "• Elementos faltantes reportados en planillas de campo (7 unidades): un (1) poste T1 siniestrado por accidente vehicular del 27/06/2026 en C13 K23; dos (2) semáforos vehiculares S1 (uno en C13 K23 y uno en C34 K23); dos (2) semáforos peatonales S3 (uno en C25/26 K10 y uno en C25/26 K8); un (1) semáforo vehicular S1 en C25/26 K8; y un (1) módulo de soporte en C13 K23.\n"
        "• Elemento adicional encontrado en campo: se identificó una (1) ménsula de 3.50 m en la intersección Calle 25 y 26 con Carrera 10 no registrada en el inventario base CCD.\n"
        "• Panorama de operación semafórica en terreno:\n"
        "  - Operativas con sistema SSI: dos (2) intersecciones (Calle 13 con Calle 14 y Calle 34 con Carrera 23) operan activamente con controlador Cross Rs4s y luminarias SSI.\n"
        "  - Operativas con equipos de Secretaría de Movilidad (equipos SSI instalados sin operar): nueve (9) intersecciones (Calle 13 con Diag. 23, Calle 13 con Cra 23 en modalidad dual, Calle 23/25 con Cra 23, Transv. 25 con Cra 23, Calle 33C con Cra 23, Transv. 29 con Cra 23, Calle 44 con Cra 23, Calle 52 con Cra 23 y Transv. 25 con Calle 30).\n"
        "  - Cruces satélites de Autopista: tres (3) intersecciones operativas sin controlador propio (Calles 25 y 26 con Carrera 8, Calle 25 con Carrera 5 y Calles 25 y 26 con Carrera 10).\n"
        "  - Intersección excluida por daño estructural: una (1) intersección apagada con pedestal demolido (Calle 13 con Carrera 20).\n"
        "  - Nodo sin activos instalados: un (1) nodo vial sin despliegue de infraestructura (Transv. 25 con Calle 28).\n"
        "Tabla 1. Resumen Ejecutivo de Verificación Física en Terreno y Estado Operativo por Intersección\n"
    )
    safe_batch_update(doc_id, [{"insertText": {"location": {"index": idx_desarrollo}, "text": sec1_2_text}}])

    # Summary Table (Header + 16 rows + Total)
    sum_rows = [
        ["Ficha", "Intersección / Dirección", "Código", "Fecha / Hora", "Controlador (SN)", "Cant. (Campo / CCD)", "Firmas en Sitio", "Condición Operativa en Terreno"]
    ]
    for sp in DATA_SEMANA3:
        sum_rows.append([
            f"#{sp['ficha']:02d}",
            sp["direccion"],
            sp["codigo_cron"],
            f"{sp['fecha']} ({sp['hora_ini']})",
            sp["controlador_sn"],
            f"{sp['total_campo']} / {sp['total_ccd']}",
            sp["firmas"],
            sp["condicion_general"]
        ])
    sum_rows.append([
        "TOTAL",
        "16 Intersecciones (16 Fichas Firmadas en Sitio)",
        "Cali SSI",
        "29-Oct y 03-Nov-26",
        "10 Controladores",
        f"{total_insumos_campo} / {total_insumos_ccd} ({pct_presencia:.2f}%)",
        "Comisión Técnica",
        "Verificación física y técnica de activos"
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
            col_widths = [26, 92, 46, 56, 56, 50, 68, 80]
            st_reqs = [
                {
                    "updateTextStyle": {
                        "range": {"startIndex": t_start, "endIndex": t_end},
                        "textStyle": {
                            "weightedFontFamily": {"fontFamily": "Arial"},
                            "fontSize": {"magnitude": 9, "unit": "PT"},
                            "bold": False
                        },
                        "fields": "weightedFontFamily,fontSize,bold"
                    }
                },
                {
                    "updateTableCellStyle": {
                        "tableCellStyle": {
                            "backgroundColor": {"color": {"rgbColor": {"red": 0.094, "green": 0.298, "blue": 0.471}}}
                        },
                        "fields": "backgroundColor",
                        "tableRange": {
                            "tableCellLocation": {"tableStartLocation": {"index": t_start}, "rowIndex": 0, "columnIndex": 0},
                            "rowSpan": 1, "columnSpan": 8
                        }
                    }
                },
                {
                    "updateTextStyle": {
                        "range": {"startIndex": row0.get("startIndex"), "endIndex": row0.get("endIndex")},
                        "textStyle": {
                            "bold": True,
                            "foregroundColor": {"color": {"rgbColor": {"red": 1.0, "green": 1.0, "blue": 1.0}}},
                            "fontSize": {"magnitude": 9, "unit": "PT"}
                        },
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
    safe_batch_update(doc_id, [{"insertText": {"location": {"index": end_pos}, "text": "3. Detalle de Verificación Técnica en Campo y Fichas de Inspección por Intersección\n"}}])

    for idx_sub, sp in enumerate(DATA_SEMANA3, 1):
        ficha_no = sp["ficha"]
        cruce = sp["cruce"]
        print(f"  -> Insertando Subsección 3.{idx_sub}: Ficha #{ficha_no:02d} ({cruce})...")

        planilla_info = PLANILLAS_MANIFEST.get(cruce, {})
        planilla_thumb = get_fresh_thumb(planilla_info.get("id", ""))

        doc = docs.documents().get(documentId=doc_id).execute()
        end_pos = doc.get("body", {}).get("content", [])[-1].get("endIndex") - 1

        pct_cruce = (sp["total_campo"] / sp["total_ccd"]) * 100.0 if sp["total_ccd"] > 0 else 0.0

        sub_intro = (
            f"3.{idx_sub}. Intersección Ficha Técnica #{ficha_no:02d}: {sp['direccion']} ({cruce} / {sp['codigo_cron']})\n"
            f"• Fecha y horario de inspección: {sp['fecha']} ({sp['hora_ini']} a {sp['hora_fin']}).\n"
            f"• Condición operativa consignada en campo: {sp['condicion_general']}.\n"
            f"• Observación técnica de campo: {sp['obs_campo']}\n"
            f"• Balance cuantitativo de presencia física: {sp['total_campo']} de {sp['total_ccd']} insumos verificados en terreno ({pct_cruce:.2f}%).\n"
            f"Tabla 3.{idx_sub}. Matriz de Verificación Técnica de Insumos CCD vs. Campo ({cruce})\n"
        )
        safe_batch_update(doc_id, [{"insertText": {"location": {"index": end_pos}, "text": sub_intro}}])

        tabla_datos = [["Ítem", "Componente / Insumo", "Marca", "Serial CCD", "Cant. (Campo/CCD)", "Serial Placa", "Condición Operativa / Novedad"]]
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
                col_widths = [24, 100, 56, 66, 48, 54, 126]
                st_reqs = [
                    {
                        "updateTextStyle": {
                            "range": {"startIndex": tbl_start, "endIndex": tbl_end},
                            "textStyle": {
                                "weightedFontFamily": {"fontFamily": "Arial"},
                                "fontSize": {"magnitude": 9, "unit": "PT"},
                                "bold": False
                            },
                            "fields": "weightedFontFamily,fontSize,bold"
                        }
                    },
                    {
                        "updateTableCellStyle": {
                            "tableCellStyle": {
                                "backgroundColor": {"color": {"rgbColor": {"red": 0.094, "green": 0.298, "blue": 0.471}}}
                            },
                            "fields": "backgroundColor",
                            "tableRange": {
                                "tableCellLocation": {"tableStartLocation": {"index": tbl_start}, "rowIndex": 0, "columnIndex": 0},
                                "rowSpan": 1, "columnSpan": 7
                            }
                        }
                    },
                    {
                        "updateTextStyle": {
                            "range": {"startIndex": row0.get("startIndex"), "endIndex": row0.get("endIndex")},
                            "textStyle": {
                                "bold": True,
                                "foregroundColor": {"color": {"rgbColor": {"red": 1.0, "green": 1.0, "blue": 1.0}}},
                                "fontSize": {"magnitude": 9, "unit": "PT"}
                            },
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

        # Insert Ficha Scan & Synthesis Grid
        doc = docs.documents().get(documentId=doc_id).execute()
        end_pos = doc.get("body", {}).get("content", [])[-1].get("endIndex") - 1

        obs_and_photo_hdr = (
            f"Diagnóstico Operativo y Soporte Documental ({cruce})\n"
            f"• Ficha de Inspección Técnica firmada en terreno: Archivo oficial en Google Drive ('{planilla_info.get('name', 'Planilla')}', Enlace: {planilla_info.get('webViewLink', '')}).\n"
            f"• Suscrita por: {sp['firmas']}.\n"
            f"Soporte Documental de Campo y Ficha de Inspección Técnica ({cruce})\n"
        )
        safe_batch_update(doc_id, [{"insertText": {"location": {"index": end_pos}, "text": obs_and_photo_hdr}}])

        resumen_txt = (
            f"Síntesis de Inspección Técnica en Terreno ({cruce})\n"
            f"• Ficha Técnica: #{ficha_no:02d} ({sp['codigo_cron']})\n"
            f"• Ubicación: {sp['direccion']}\n"
            f"• Fecha y hora: {sp['fecha']} ({sp['hora_ini']})\n"
            f"• Insumos base CCD: {sp['total_ccd']} unidades\n"
            f"• Insumos constatados en campo: {sp['total_campo']} unidades ({pct_cruce:.2f}%)\n"
            f"• Controlador verificado: {sp['controlador_sn']}\n"
            f"• Condición técnica: {sp['condicion_general']}\n"
            f"• Comisión que suscribe: {sp['firmas']}."
        )

        grid_rows = 1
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
        if planilla_thumb:
            photo_cells.append((0, 0, f"\nFigura 3.{idx_sub}.1. Ficha de Inspección Técnica #{ficha_no:02d} suscrita en sitio ({cruce}).", planilla_thumb, 210, 270))
        else:
            photo_cells.append((0, 0, f"Ficha Técnica #{ficha_no:02d} disponible en repositorio digital de Google Drive.", None, 0, 0))
        photo_cells.append((0, 1, resumen_txt, None, 0, 0))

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

        # Style Ficha Grid
        doc = docs.documents().get(documentId=doc_id).execute()
        for el in reversed(doc.get("body", {}).get("content", [])):
            if "table" in el and len(el["table"].get("tableRows", [])) == grid_rows and el["table"].get("columns") == 2:
                p_start = el.get("startIndex")
                p_end = el.get("endIndex")
                p_reqs = [{
                    "updateTextStyle": {
                        "range": {"startIndex": p_start, "endIndex": p_end},
                        "textStyle": {
                            "weightedFontFamily": {"fontFamily": "Arial"},
                            "fontSize": {"magnitude": 9, "unit": "PT"},
                            "bold": False
                        },
                        "fields": "weightedFontFamily,fontSize,bold"
                    }
                }]
                for r_i, row in enumerate(el["table"]["tableRows"]):
                    for c_i, cell in enumerate(row["tableCells"]):
                        align_mode = "START" if (r_i == 0 and c_i == 1) else "CENTER"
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
            f"Custodiar en el archivo contractual oficial las dieciséis (16) Fichas de Inspección Técnica suscritas en sitio (#31, #32, #33, #34, #43, #44, #45, #46, #47, #48, #49, #50, #51, #52, #53 y #54) y consolidar el soporte fotográfico y documental de los {total_insumos_campo} insumos constatados en terreno.",
            "Jimmy Ricardo Opayome Alvarado",
            "11/11/2026"
        ],
        [
            "Remitir a la mesa técnica y financiera de liquidación bilateral el informe consolidado de novedades: siete (7) elementos faltantes en terreno, un (1) poste T1 siniestrado en C13 K23, una (1) ménsula adicional de 3.50 m en C25/26 K10, y el requerimiento de intervención civil en C13 K20.",
            "Eduardo José Londoño Rengifo / Jimmy Ricardo Opayome Alvarado",
            "13/11/2026"
        ],
        [
            "Definir en mesa técnica con la Secretaría de Movilidad el plan de migración funcional para las nueve (9) intersecciones que cuentan con controladores Cross Rs4s instalados en gabinete pero continúan operadas por equipos legados de la Secretaría.",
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
                        "textStyle": {
                            "weightedFontFamily": {"fontFamily": "Arial"},
                            "fontSize": {"magnitude": 9, "unit": "PT"},
                            "bold": False
                        },
                        "fields": "weightedFontFamily,fontSize,bold"
                    }
                },
                {
                    "updateTableCellStyle": {
                        "tableCellStyle": {"backgroundColor": {"color": {"rgbColor": {"red": 0.094, "green": 0.298, "blue": 0.471}}}},
                        "fields": "backgroundColor",
                        "tableRange": {
                            "tableCellLocation": {"tableStartLocation": {"index": t_start}, "rowIndex": 0, "columnIndex": 0},
                            "rowSpan": 1, "columnSpan": 3
                        }
                    }
                },
                {
                    "updateTextStyle": {
                        "range": {"startIndex": row0.get("startIndex"), "endIndex": row0.get("endIndex")},
                        "textStyle": {
                            "bold": True,
                            "foregroundColor": {"color": {"rgbColor": {"red": 1.0, "green": 1.0, "blue": 1.0}}},
                            "fontSize": {"magnitude": 9, "unit": "PT"}
                        },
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

    # Section 5: Firmas (responsables)
    doc = docs.documents().get(documentId=doc_id).execute()
    end_pos = doc.get("body", {}).get("content", [])[-1].get("endIndex") - 1
    safe_batch_update(doc_id, [{"insertText": {"location": {"index": end_pos}, "text": "Firmas (responsables)\n"}}])

    doc = docs.documents().get(documentId=doc_id).execute()
    end_pos = doc.get("body", {}).get("content", [])[-1].get("endIndex") - 1
    safe_batch_update(doc_id, [{"insertTable": {"rows": 3, "columns": 2, "location": {"index": end_pos}}}])

    firmas_data = [
        [
            "\n\n_________________________________________\nEduardo José Londoño Rengifo\nSecretaría de Movilidad Distrital\nC.C.: ___________________________________",
            "\n\n_________________________________________\nJuan José Moreno\nUnión Temporal SCC-SITS 2023\nC.C.: ___________________________________"
        ],
        [
            "\n\n_________________________________________\nMilton García\nSecretaría de Movilidad Distrital\nC.C.: ___________________________________",
            "\n\n_________________________________________\nLuis Eduardo Mendoza\nUnión Temporal SCC-SITS 2023\nC.C.: ___________________________________"
        ],
        [
            "\n\n_________________________________________\nAlexander Castillo\nSecretaría de Movilidad Distrital\nC.C.: ___________________________________",
            "\n\n_________________________________________\nJimmy Ricardo Opayome Alvarado\nContratista – Secretaría de Movilidad Distrital\nC.C.: ___________________________________"
        ]
    ]

    doc = docs.documents().get(documentId=doc_id).execute()
    f_tbl = None
    for el in reversed(doc.get("body", {}).get("content", [])):
        if "table" in el and len(el["table"].get("tableRows", [])) == 3 and el["table"].get("columns") == 2:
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
        if "table" in el and len(el["table"].get("tableRows", [])) == 3 and el["table"].get("columns") == 2:
            f_start = el.get("startIndex")
            f_end = el.get("endIndex")
            st_reqs = [
                {
                    "updateTextStyle": {
                        "range": {"startIndex": f_start, "endIndex": f_end},
                        "textStyle": {
                            "weightedFontFamily": {"fontFamily": "Arial"},
                            "fontSize": {"magnitude": 9, "unit": "PT"},
                            "bold": False
                        },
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
        "\nNOTA: Se anexan dieciséis (16) Fichas de Inspección Técnica suscritas en sitio (#31, #32, #33, #34, #43, #44, #45, #46, #47, #48, #49, #50, #51, #52, #53 y #54) "
        "compuestas por dieciséis (16) folios escaneados y alojadas en el repositorio digital de Google Drive dentro de la carpeta 'Fichas de inspección Técnica'.\n"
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
        "2. Balance Consolidado de Presencia Física y Condición Operativa en Terreno",
        "3. Detalle de Verificación Técnica en Campo y Fichas de Inspección por Intersección",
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
                        "textStyle": {
                            "weightedFontFamily": {"fontFamily": "Arial"},
                            "fontSize": {"magnitude": 9, "unit": "PT"}
                        },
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
                or raw_txt.startswith("Soporte Documental de Campo y Ficha")
            )

            if is_l1:
                apa_reqs.append({
                    "updateTextStyle": {
                        "range": {"startIndex": p_start, "endIndex": p_end - 1},
                        "textStyle": {
                            "weightedFontFamily": {"fontFamily": "Arial"},
                            "fontSize": {"magnitude": 11, "unit": "PT"},
                            "bold": True,
                            "italic": False
                        },
                        "fields": "weightedFontFamily,fontSize,bold,italic"
                    }
                })
                apa_reqs.append({
                    "updateParagraphStyle": {
                        "range": {"startIndex": p_start, "endIndex": p_end},
                        "paragraphStyle": {
                            "alignment": "START",
                            "lineSpacing": 115.0,
                            "spaceAbove": {"magnitude": 10, "unit": "PT"},
                            "spaceBelow": {"magnitude": 4, "unit": "PT"}
                        },
                        "fields": "alignment,lineSpacing,spaceAbove,spaceBelow"
                    }
                })
            elif is_l2:
                apa_reqs.append({
                    "updateTextStyle": {
                        "range": {"startIndex": p_start, "endIndex": p_end - 1},
                        "textStyle": {
                            "weightedFontFamily": {"fontFamily": "Arial"},
                            "fontSize": {"magnitude": 11, "unit": "PT"},
                            "bold": True,
                            "italic": False
                        },
                        "fields": "weightedFontFamily,fontSize,bold,italic"
                    }
                })
                apa_reqs.append({
                    "updateParagraphStyle": {
                        "range": {"startIndex": p_start, "endIndex": p_end},
                        "paragraphStyle": {
                            "alignment": "START",
                            "lineSpacing": 115.0,
                            "spaceAbove": {"magnitude": 8, "unit": "PT"},
                            "spaceBelow": {"magnitude": 3, "unit": "PT"}
                        },
                        "fields": "alignment,lineSpacing,spaceAbove,spaceBelow"
                    }
                })
            elif is_l3:
                apa_reqs.append({
                    "updateTextStyle": {
                        "range": {"startIndex": p_start, "endIndex": p_end - 1},
                        "textStyle": {
                            "weightedFontFamily": {"fontFamily": "Arial"},
                            "fontSize": {"magnitude": 11, "unit": "PT"},
                            "bold": True,
                            "italic": True
                        },
                        "fields": "weightedFontFamily,fontSize,bold,italic"
                    }
                })
                apa_reqs.append({
                    "updateParagraphStyle": {
                        "range": {"startIndex": p_start, "endIndex": p_end},
                        "paragraphStyle": {
                            "alignment": "START",
                            "lineSpacing": 115.0,
                            "spaceAbove": {"magnitude": 6, "unit": "PT"},
                            "spaceBelow": {"magnitude": 2, "unit": "PT"}
                        },
                        "fields": "alignment,lineSpacing,spaceAbove,spaceBelow"
                    }
                })
            else:
                # Regular body paragraph: Arial 11 pt, Normal, Justified
                apa_reqs.append({
                    "updateTextStyle": {
                        "range": {"startIndex": p_start, "endIndex": p_end - 1},
                        "textStyle": {
                            "weightedFontFamily": {"fontFamily": "Arial"},
                            "fontSize": {"magnitude": 11, "unit": "PT"},
                            "bold": False,
                            "italic": False
                        },
                        "fields": "weightedFontFamily,fontSize,bold,italic"
                    }
                })
                apa_reqs.append({
                    "updateParagraphStyle": {
                        "range": {"startIndex": p_start, "endIndex": p_end},
                        "paragraphStyle": {
                            "alignment": "JUSTIFIED",
                            "lineSpacing": 115.0,
                            "spaceAbove": {"magnitude": 0, "unit": "PT"},
                            "spaceBelow": {"magnitude": 4, "unit": "PT"}
                        },
                        "fields": "alignment,lineSpacing,spaceAbove,spaceBelow"
                    }
                })

    for k in range(0, len(apa_reqs), 100):
        safe_batch_update(doc_id, apa_reqs[k:k+100])

    print(f"\n✅ Documento Google Docs compilado y estandarizado:")
    print(f"  • ID: {doc_id}")
    print(f"  • Link: {doc_link}")

    # Export PDF via direct stream endpoint
    print("\n📄 Exportando documento a PDF oficial vía stream HTTP...")
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
    export_url = f"https://docs.google.com/document/d/{doc_id}/export?format=pdf"
    r = requests.get(export_url, headers={"Authorization": f"Bearer {creds.token}"}, stream=True)
    r.raise_for_status()
    local_pdf = f"/tmp/{pdf_name}"
    with open(local_pdf, "wb") as fh:
        for chunk in r.iter_content(chunk_size=65536):
            if chunk:
                fh.write(chunk)
    pdf_size_mb = os.path.getsize(local_pdf) / (1024 * 1024)
    print(f"  ✓ PDF generado: {local_pdf} ({pdf_size_mb:.2f} MB)")

    print(f"⬆️ Subiendo PDF oficial a Google Drive en carpeta 'Actas' ({DEST_FOLDER_ID})...")
    media = MediaFileUpload(local_pdf, mimetype="application/pdf", resumable=True)
    pdf_file = drive.files().create(
        body={"name": pdf_name, "parents": [DEST_FOLDER_ID]},
        media_body=media,
        fields="id, name, webViewLink"
    ).execute()

    try:
        drive.permissions().create(fileId=pdf_file["id"], body={"type": "anyone", "role": "reader"}).execute()
    except Exception:
        pass

    print(f"✅ PDF Oficial Subido: {pdf_file['name']}")
    print(f"  • ID: {pdf_file['id']}")
    print(f"  • Link: {pdf_file['webViewLink']}")

    # Save summary manifest
    result_manifest = {
        "doc_id": doc_id,
        "doc_link": doc_link,
        "pdf_id": pdf_file["id"],
        "pdf_link": pdf_file["webViewLink"],
        "total_ccd": total_insumos_ccd,
        "total_campo": total_insumos_campo,
        "pct_presencia": pct_presencia,
        "total_fichas": len(DATA_SEMANA3)
    }
    with open("/root/hermes-agent/manifest_acta_semana3.json", "w") as f:
        json.dump(result_manifest, f, indent=2)

if __name__ == "__main__":
    main()
