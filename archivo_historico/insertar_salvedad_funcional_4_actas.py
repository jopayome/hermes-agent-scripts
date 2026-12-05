#!/usr/bin/env python3
"""
Inserta de manera quirúrgica, limpia e idempotente la Sección de Salvedad de Estado Funcional
(Insumos No Funcionales con Falla Comprobada según Inventario Base elaborado por CCD)
en los 4 Google Docs oficiales de las Actas Consolidadas de Verificación en Campo (55 Cruces, Lote 2),
re-exporta los 4 PDFs oficiales y actualiza los archivos in-place en Google Drive.

NO modifica ninguna página previa de fotos, planillas ni tablas existentes.
Inserta un salto de página limpio justo antes de 'TAREAS Y COMPROMISOS ESTABLECIDOS EN ESTA REUNIÓN'.
"""
import json
import os
import sqlite3
import subprocess
import sys
import time
from collections import Counter, defaultdict

import requests
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

sys.path.insert(0, "/root/hermes-agent")
import generar_excel_no_funcionales_ccd as gen

TOKEN_PATH = "/root/.hermes/google_token.json"
DB_PATH = "/root/hermes-agent/inventario_ssi.db"
M55_PATH = "/root/hermes-agent/master_55_intersecciones.json"
BIN_DIR = "/root/hermes-agent/entregables_binarios"
EXCEL_REF = "CONSOLIDADO_INSUMOS_NO_FUNCIONALES_POR_INTERSECCION_CCD_SSI_2026.xlsx"
EXCEL_LINK = "https://docs.google.com/spreadsheets/d/1F2T5pNXqdRbGmtgDU6BaGA5FsjVol_66/edit"

ANCHOR_TEXT = "TAREAS Y COMPROMISOS ESTABLECIDOS EN ESTA REUNIÓN"
IDEMPOTENT_MARKER = "Salvedad de Estado Funcional — Inventario Base Elaborado por CCD"

# Colores corporativos idénticos a las 4 Actas
NAVY_RGB = {"red": 0.094, "green": 0.298, "blue": 0.471}       # #184C78
SUB_NAVY_RGB = {"red": 0.184, "green": 0.333, "blue": 0.592}   # #2F5597
WHITE_RGB = {"red": 1.0, "green": 1.0, "blue": 1.0}
BLACK_RGB = {"red": 0.0, "green": 0.0, "blue": 0.0}
RED_RGB = {"red": 0.72, "green": 0.0, "blue": 0.0}
GREEN_RGB = {"red": 0.18, "green": 0.38, "blue": 0.14}
AMBER_RGB = {"red": 0.55, "green": 0.38, "blue": 0.0}
TOT_BG_RGB = {"red": 0.90, "green": 0.90, "blue": 0.90}
ALT_BG_RGB = {"red": 0.96, "green": 0.97, "blue": 0.99}
RED_BG_RGB = {"red": 0.99, "green": 0.91, "blue": 0.88}
BORDER_RGB = {"red": 0.75, "green": 0.75, "blue": 0.75}

ACTAS_CFG = [
    {
        "acta_key": "Acta 1 (No. 086)",
        "label": "Acta Consolidada No. 4152.010.14.12.086 (Corredor 1 — Calle 16 y Calle 19)",
        "short_name": "Acta 1 (No. 086)",
        "sec_num": "4",
        "doc_id": "1n7HBHNU2lyDjdsDRtf_OYZy2nHEbmnjkC9kh5nQbLUY",
        "pdf_ids": ["1OeoraxqVHszxvTSxf9XD9bIkGgo7Fhs6"],
        "local_pdf": f"{BIN_DIR}/Acta_Consolidada_086_Corredor_1_10_Intersecciones.pdf",
        "extra_note": "Nota: Se incluyen los dos (2) cruces excluidos de la verificación individual por no funcionalidad (#06 C16XK85C con 3 fallas y #07 C16XK83 con 12 fallas) para mantener la trazabilidad integral de las doce (12) intersecciones del Corredor 1.",
        "include_global": False,
    },
    {
        "acta_key": "Acta 2 (No. 095)",
        "label": "Acta Consolidada No. 4152.010.14.12.095 (Corredor 2 — Calle 13 Pasoancho y Remanentes)",
        "short_name": "Acta 2 (No. 095)",
        "sec_num": "4",
        "doc_id": "1izcy7WPmCJdBAtzEmEmBOY9xTSaFT3PP9KDkHO-iEHs",
        "pdf_ids": ["15In-CDUMcGkD8DQMb70Gw0HSG9tuRLYL"],
        "local_pdf": f"{BIN_DIR}/ACTA_095_Corredor_2_Pasoancho.pdf",
        "extra_note": "",
        "include_global": False,
    },
    {
        "acta_key": "Acta 3 (Corredores 2, 5 y 6)",
        "label": "Tercera Acta Consolidada (Corredores 2 Oriente, 5 Autopista y 6 Transversal 25 / Carrera 23)",
        "short_name": "Acta 3 (Corredores 2, 5 y 6)",
        "sec_num": "4",
        "doc_id": "1Rqs_8MOEzFTOgbqoxxT_C8ErVcWu_hHmD9Ku4cYwOPg",
        "pdf_ids": ["1-ckHypJ6l_l8GaYwhZ6lk_J5kWBtoF8z", "1R8KpFxrft8tu1qXi8C89me624uTJ3OUS"],
        "local_pdf": f"{BIN_DIR}/ACTA_Tercera_Verificacion_Campo_SSI_Corredores_2_5_y_6.pdf",
        "extra_note": "Nota: La intersección #47 (C28XTV 25) comparte ubicación en la base CCD con #54 (C30XTV 25), contabilizándose sus 4 insumos en #54 para evitar doble conteo; los cruces #16 (C13XK102) y #55 (T29XTV25) no presentan equipos inventariados por CCD.",
        "include_global": False,
    },
    {
        "acta_key": "Acta 4 (Corredores 3 y 4)",
        "label": "Cuarta Acta Consolidada (Corredor 3 Calle 14, Corredor 4 Calle 10 y Cierre de las 55 Intersecciones)",
        "short_name": "Acta 4 (Corredores 3 y 4)",
        "sec_num": "5",
        "doc_id": "1MCHcChZxZMcIm85fFr93WO-JEsftmPIpxEN41qs7XoI",
        "pdf_ids": ["1v6MAUIPs_6EZxjnyU-Sl3qzBHARm_O3B"],
        "local_pdf": f"{BIN_DIR}/ACTA_Cuarta_Verificacion_Campo_SSI_Corredores_3_y_4.pdf",
        "extra_note": "",
        "include_global": True,
    },
]


def safe_batch(docs_svc, doc_id, reqs):
    if not reqs:
        return
    for i in range(0, len(reqs), 80):
        chunk = reqs[i : i + 80]
        for attempt in range(4):
            try:
                docs_svc.documents().batchUpdate(documentId=doc_id, body={"requests": chunk}).execute()
                break
            except Exception as e:
                if attempt == 3:
                    raise
                print(f"    [retry {attempt+1}] {e}")
                time.sleep(2 * (attempt + 1))


def get_pdf_pages(path):
    try:
        out = subprocess.check_output(["pdfinfo", path], text=True, stderr=subprocess.DEVNULL)
        for line in out.splitlines():
            if line.startswith("Pages:"):
                return int(line.split(":")[1].strip())
    except Exception:
        pass
    return -1


def load_acta_metrics():
    """Calcula las métricas exactas por Acta, por Intersección y por (Intersección, Ítem) con Falla Comprobada."""
    with open(M55_PATH, "r", encoding="utf-8") as f:
        m55 = json.load(f)

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    data = {}
    for cfg in ACTAS_CFG:
        data[cfg["acta_key"]] = {
            "inter_rows": [],
            "fault_groups": [],
            "tot": 0,
            "val_func": 0,
            "func": 0,
            "falla": 0,
            "sin_ver": 0,
            "cruces_total": 0,
            "cruces_falla": 0,
        }

    for loc in m55:
        akey = loc.get("acta")
        if akey not in data:
            continue
        bucket = data[akey]
        bucket["cruces_total"] += 1

        item_54 = loc["item"]
        inter_clean = loc["interseccion"].replace("  ", " ").strip()
        ubic = loc.get("ubicacion_db") or ""

        if item_54 == 47:
            bucket["inter_rows"].append({
                "item": item_54,
                "inter": inter_clean + " *",
                "tot": 0, "val_func": 0, "func": 0, "falla": 0, "sin_ver": 0,
                "nota_corta": "Agrupada en #54",
            })
            continue

        cur.execute("SELECT * FROM inventario_ssi WHERE ubicación = ? ORDER BY item, rowid", (ubic,))
        rows = [r for r in cur.fetchall() if str(r["item"] or "").strip() not in gen.EXCL_ITEMS]

        if not rows:
            bucket["inter_rows"].append({
                "item": item_54,
                "inter": inter_clean,
                "tot": 0, "val_func": 0, "func": 0, "falla": 0, "sin_ver": 0,
                "nota_corta": "Sin inventario CCD",
            })
            continue

        by_it = defaultdict(list)
        for r in rows:
            by_it[str(r["item"] or "").strip()].append(r)

        c_tot = c_fn = c_fl = c_sv = 0
        for it_code in sorted(by_it.keys()):
            rlist = by_it[it_code]
            g_tot = len(rlist)
            g_fn = g_fl = g_sv = 0
            obs_c = Counter()
            for r in rlist:
                cls, eff_obs = gen.classify_row(r)
                if cls == "Funcional":
                    g_fn += 1
                elif cls == "No Funcional (Falla Comprobada)":
                    g_fl += 1
                    obs_c[eff_obs or r["estado_funcional_del_insumo"]] += 1
                else:
                    g_sv += 1
            c_tot += g_tot
            c_fn += g_fn
            c_fl += g_fl
            c_sv += g_sv

            if g_fl > 0:
                obs_str = "; ".join(f"({cnt}x) {txt}" for txt, cnt in obs_c.most_common())
                if len(obs_str) > 155:
                    obs_str = obs_str[:152] + "..."
                desc = str(rlist[0]["descripción"] or "").replace(" (UND)", "").strip()
                bucket["fault_groups"].append({
                    "item_54": item_54,
                    "inter": inter_clean,
                    "item_code": it_code,
                    "desc": desc,
                    "falla": g_fl,
                    "tot_it": g_tot,
                    "func_it": g_fn,
                    "obs": obs_str,
                })

        c_vf = c_fn + c_fl
        assert c_fn + c_fl + c_sv == c_tot
        if c_fl > 0:
            bucket["cruces_falla"] += 1

        nota_corta = ""
        if akey == "Acta 1 (No. 086)" and item_54 in (6, 7):
            inter_clean += " *"
            nota_corta = "Excluida indiv."

        bucket["inter_rows"].append({
            "item": item_54,
            "inter": inter_clean,
            "tot": c_tot,
            "val_func": c_vf,
            "func": c_fn,
            "falla": c_fl,
            "sin_ver": c_sv,
            "nota_corta": nota_corta,
        })
        bucket["tot"] += c_tot
        bucket["val_func"] += c_vf
        bucket["func"] += c_fn
        bucket["falla"] += c_fl
        bucket["sin_ver"] += c_sv

    return data


def find_text_start(doc, needle):
    """Retorna el startIndex exacto del primer carácter donde aparece `needle` en un párrafo."""
    for el in doc["body"]["content"]:
        if "paragraph" in el:
            full = ""
            runs = []
            for r in el["paragraph"].get("elements", []):
                tr = r.get("textRun")
                if tr:
                    txt = tr.get("content", "")
                    runs.append((len(full), r["startIndex"], txt))
                    full += txt
            pos = full.find(needle)
            if pos != -1:
                for offset, r_start, txt in runs:
                    if offset <= pos < offset + len(txt):
                        return r_start + (pos - offset)
    return None


def find_paragraph_start(doc, needle):
    for el in doc["body"]["content"]:
        if "paragraph" in el:
            txt = "".join(r.get("textRun", {}).get("content", "") for r in el["paragraph"].get("elements", []))
            if needle in txt:
                return el["startIndex"], el["endIndex"]
    return None, None


def insert_styled_paragraph(docs_svc, doc_id, idx, text, font_size=9.5, bold=False, italic=False, color=BLACK_RGB, align="JUSTIFIED", space_before=3, space_after=4):
    """Inserta un párrafo en idx y retorna el nuevo cursor (idx + len(text))."""
    if not text.endswith("\n"):
        text += "\n"
    reqs = [
        {"insertText": {"location": {"index": idx}, "text": text}},
        {
            "updateTextStyle": {
                "range": {"startIndex": idx, "endIndex": idx + len(text) - 1},
                "textStyle": {
                    "weightedFontFamily": {"fontFamily": "Arial"},
                    "fontSize": {"magnitude": font_size, "unit": "PT"},
                    "bold": bold,
                    "italic": italic,
                    "foregroundColor": {"color": {"rgbColor": color}},
                },
                "fields": "weightedFontFamily,fontSize,bold,italic,foregroundColor",
            }
        },
        {
            "updateParagraphStyle": {
                "range": {"startIndex": idx, "endIndex": idx + len(text)},
                "paragraphStyle": {
                    "alignment": align,
                    "spaceAbove": {"magnitude": space_before, "unit": "PT"},
                    "spaceBelow": {"magnitude": space_after, "unit": "PT"},
                    "lineSpacing": 108,
                },
                "fields": "alignment,spaceAbove,spaceBelow,lineSpacing",
            }
        },
    ]
    safe_batch(docs_svc, doc_id, reqs)
    return idx + len(text)


def insert_compact_table(docs_svc, doc_id, idx, rows_data, col_widths, center_cols=(), red_col=None, green_col=None, amber_col=None, bold_last_row=True, font_size=7.5):
    """
    Inserta una tabla compacta en `idx`, la rellena en orden inverso y aplica estilos
    corporativos exactos (Arial, cabecera Navy #184C78, padding compacto 2pt).
    Retorna el índice inmediatamente posterior a la tabla (endIndex).
    """
    n_rows = len(rows_data)
    n_cols = len(rows_data[0])

    # 1. Insertar tabla vacía
    safe_batch(docs_svc, doc_id, [{"insertTable": {"rows": n_rows, "columns": n_cols, "location": {"index": idx}}}])

    # 2. Re-leer documento y localizar la tabla recién insertada justo en `idx..idx+3`
    doc = docs_svc.documents().get(documentId=doc_id).execute()
    target_tbl = None
    for el in doc["body"]["content"]:
        if "table" in el and idx <= el["startIndex"] <= idx + 3:
            target_tbl = el
            break
    if target_tbl is None:
        raise RuntimeError(f"No se encontró la tabla insertada en idx={idx}")

    # 3. Insertar texto en celdas EN ORDEN INVERSO para no desplazar índices anteriores
    fill_reqs = []
    t_rows = target_tbl["table"]["tableRows"]
    for r_i in range(n_rows - 1, -1, -1):
        cells = t_rows[r_i]["tableCells"]
        for c_i in range(n_cols - 1, -1, -1):
            val = str(rows_data[r_i][c_i])
            if not val:
                continue
            c_start = cells[c_i]["content"][0]["startIndex"]
            fill_reqs.append({"insertText": {"location": {"index": c_start}, "text": val}})
    safe_batch(docs_svc, doc_id, fill_reqs)

    # 4. Re-leer documento para obtener rangos exactos y aplicar estilos limpios
    doc = docs_svc.documents().get(documentId=doc_id).execute()
    target_tbl = None
    for el in doc["body"]["content"]:
        if "table" in el and idx <= el["startIndex"] <= idx + 3:
            target_tbl = el
            break

    t_start = target_tbl["startIndex"]
    t_end = target_tbl["endIndex"]
    t_rows = target_tbl["table"]["tableRows"]

    border_obj = {
        "color": {"color": {"rgbColor": BORDER_RGB}},
        "width": {"magnitude": 0.5, "unit": "PT"},
        "dashStyle": "SOLID",
    }

    style_reqs = [
        # Fuente base de toda la tabla
        {
            "updateTextStyle": {
                "range": {"startIndex": t_start, "endIndex": t_end},
                "textStyle": {
                    "weightedFontFamily": {"fontFamily": "Arial"},
                    "fontSize": {"magnitude": font_size, "unit": "PT"},
                    "bold": False,
                    "foregroundColor": {"color": {"rgbColor": BLACK_RGB}},
                },
                "fields": "weightedFontFamily,fontSize,bold,foregroundColor",
            }
        },
        # Espaciado compacto de párrafos dentro de la tabla
        {
            "updateParagraphStyle": {
                "range": {"startIndex": t_start, "endIndex": t_end},
                "paragraphStyle": {
                    "spaceAbove": {"magnitude": 0, "unit": "PT"},
                    "spaceBelow": {"magnitude": 0, "unit": "PT"},
                    "lineSpacing": 102,
                },
                "fields": "spaceAbove,spaceBelow,lineSpacing",
            }
        },
        # Padding compacto y bordes sutiles en toda la tabla
        {
            "updateTableCellStyle": {
                "tableCellStyle": {
                    "paddingTop": {"magnitude": 2, "unit": "PT"},
                    "paddingBottom": {"magnitude": 2, "unit": "PT"},
                    "paddingLeft": {"magnitude": 3, "unit": "PT"},
                    "paddingRight": {"magnitude": 3, "unit": "PT"},
                    "contentAlignment": "MIDDLE",
                    "borderTop": border_obj,
                    "borderBottom": border_obj,
                    "borderLeft": border_obj,
                    "borderRight": border_obj,
                },
                "fields": "paddingTop,paddingBottom,paddingLeft,paddingRight,contentAlignment,borderTop,borderBottom,borderLeft,borderRight",
                "tableRange": {
                    "tableCellLocation": {"tableStartLocation": {"index": t_start}, "rowIndex": 0, "columnIndex": 0},
                    "rowSpan": n_rows,
                    "columnSpan": n_cols,
                },
            }
        },
        # Fila 0: Cabecera Navy + texto blanco negrilla centrado
        {
            "updateTableCellStyle": {
                "tableCellStyle": {"backgroundColor": {"color": {"rgbColor": NAVY_RGB}}},
                "fields": "backgroundColor",
                "tableRange": {
                    "tableCellLocation": {"tableStartLocation": {"index": t_start}, "rowIndex": 0, "columnIndex": 0},
                    "rowSpan": 1,
                    "columnSpan": n_cols,
                },
            }
        },
        {
            "updateTextStyle": {
                "range": {"startIndex": t_rows[0]["startIndex"], "endIndex": t_rows[0]["endIndex"]},
                "textStyle": {
                    "bold": True,
                    "foregroundColor": {"color": {"rgbColor": WHITE_RGB}},
                    "fontSize": {"magnitude": font_size, "unit": "PT"},
                },
                "fields": "bold,foregroundColor,fontSize",
            }
        },
        {
            "updateParagraphStyle": {
                "range": {"startIndex": t_rows[0]["startIndex"], "endIndex": t_rows[0]["endIndex"]},
                "paragraphStyle": {"alignment": "CENTER"},
                "fields": "alignment",
            }
        },
    ]

    # Anchos fijos de columnas
    for c_i, w_pt in enumerate(col_widths):
        style_reqs.append({
            "updateTableColumnProperties": {
                "tableStartLocation": {"index": t_start},
                "columnIndices": [c_i],
                "tableColumnProperties": {"widthType": "FIXED_WIDTH", "width": {"magnitude": w_pt, "unit": "PT"}},
                "fields": "widthType,width",
            }
        })

    # Zebra + alineaciones + colores semánticos por celda
    last_body_row = n_rows - 2 if bold_last_row else n_rows - 1
    for r_i in range(1, n_rows):
        cells = t_rows[r_i]["tableCells"]
        is_tot = bold_last_row and (r_i == n_rows - 1)
        if is_tot:
            style_reqs.append({
                "updateTableCellStyle": {
                    "tableCellStyle": {"backgroundColor": {"color": {"rgbColor": TOT_BG_RGB}}},
                    "fields": "backgroundColor",
                    "tableRange": {
                        "tableCellLocation": {"tableStartLocation": {"index": t_start}, "rowIndex": r_i, "columnIndex": 0},
                        "rowSpan": 1,
                        "columnSpan": n_cols,
                    },
                }
            })
            style_reqs.append({
                "updateTextStyle": {
                    "range": {"startIndex": t_rows[r_i]["startIndex"], "endIndex": t_rows[r_i]["endIndex"]},
                    "textStyle": {"bold": True},
                    "fields": "bold",
                }
            })
        elif r_i % 2 == 0:
            style_reqs.append({
                "updateTableCellStyle": {
                    "tableCellStyle": {"backgroundColor": {"color": {"rgbColor": ALT_BG_RGB}}},
                    "fields": "backgroundColor",
                    "tableRange": {
                        "tableCellLocation": {"tableStartLocation": {"index": t_start}, "rowIndex": r_i, "columnIndex": 0},
                        "rowSpan": 1,
                        "columnSpan": n_cols,
                    },
                }
            })

        for c_i in range(n_cols):
            cell = cells[c_i]
            cs, ce = cell["startIndex"], cell["endIndex"]
            val_txt = str(rows_data[r_i][c_i])
            if c_i in center_cols:
                style_reqs.append({
                    "updateParagraphStyle": {
                        "range": {"startIndex": cs, "endIndex": ce},
                        "paragraphStyle": {"alignment": "CENTER"},
                        "fields": "alignment",
                    }
                })
            # Colores semánticos solo cuando el valor es > 0
            has_pos = not (val_txt.startswith("0 /") or val_txt in ("0", "-", ""))
            if red_col is not None and c_i == red_col and has_pos:
                style_reqs.append({
                    "updateTextStyle": {
                        "range": {"startIndex": cs, "endIndex": ce},
                        "textStyle": {"bold": True, "foregroundColor": {"color": {"rgbColor": RED_RGB}}},
                        "fields": "bold,foregroundColor",
                    }
                })
                if not is_tot:
                    style_reqs.append({
                        "updateTableCellStyle": {
                            "tableCellStyle": {"backgroundColor": {"color": {"rgbColor": RED_BG_RGB}}},
                            "fields": "backgroundColor",
                            "tableRange": {
                                "tableCellLocation": {"tableStartLocation": {"index": t_start}, "rowIndex": r_i, "columnIndex": c_i},
                                "rowSpan": 1,
                                "columnSpan": 1,
                            },
                        }
                    })
            elif green_col is not None and c_i == green_col and has_pos:
                style_reqs.append({
                    "updateTextStyle": {
                        "range": {"startIndex": cs, "endIndex": ce},
                        "textStyle": {"bold": True, "foregroundColor": {"color": {"rgbColor": GREEN_RGB}}},
                        "fields": "bold,foregroundColor",
                    }
                })
            elif amber_col is not None and c_i == amber_col and has_pos:
                style_reqs.append({
                    "updateTextStyle": {
                        "range": {"startIndex": cs, "endIndex": ce},
                        "textStyle": {"bold": True, "foregroundColor": {"color": {"rgbColor": AMBER_RGB}}},
                        "fields": "bold,foregroundColor",
                    }
                })

    safe_batch(docs_svc, doc_id, style_reqs)
    doc_after = docs_svc.documents().get(documentId=doc_id).execute()
    return find_text_start(doc_after, ANCHOR_TEXT)


def process_acta(docs_svc, drive_svc, creds, cfg, all_metrics):
    doc_id = cfg["doc_id"]
    akey = cfg["acta_key"]
    sec = cfg["sec_num"]
    m = all_metrics[akey]

    print(f"\n{'='*76}")
    print(f"PROCESANDO: {cfg['label']}")
    print(f"Doc ID: {doc_id}")
    print(f"{'='*76}")

    pages_before = get_pdf_pages(cfg["local_pdf"])
    print(f"  Páginas PDF actuales (antes): {pages_before}")

    doc = docs_svc.documents().get(documentId=doc_id).execute()

    # Check idempotency: si ya existiera una inserción previa del marcador, eliminarla antes de reinsertar
    existing_start, _ = find_paragraph_start(doc, IDEMPOTENT_MARKER)
    if existing_start is not None:
        print(f"  ⚠️ Sección ya presente en idx={existing_start}. Eliminando versión previa antes de reinsertar...")
        anchor_s = find_text_start(doc, ANCHOR_TEXT)
        if anchor_s and anchor_s > existing_start:
            del_start = existing_start
            for el in doc["body"]["content"]:
                if el.get("endIndex") == existing_start and "paragraph" in el:
                    if any("pageBreak" in pe for pe in el["paragraph"].get("elements", [])):
                        del_start = el["startIndex"]
            # También absorber cualquier pageBreak justo antes de ANCHOR_TEXT dentro del rango
            safe_batch(docs_svc, doc_id, [{"deleteContentRange": {"range": {"startIndex": del_start, "endIndex": anchor_s}}}])
            doc = docs_svc.documents().get(documentId=doc_id).execute()

    anchor_idx = find_text_start(doc, ANCHOR_TEXT)
    if anchor_idx is None:
        raise RuntimeError(f"No se encontró el ancla '{ANCHOR_TEXT}' en {doc_id}")
    print(f"  Ancla encontrada en idx={anchor_idx}")

    # 1. Insertar salto de página limpio justo antes del ancla para NO mover fotos/planillas previas
    safe_batch(docs_svc, doc_id, [{"insertPageBreak": {"location": {"index": anchor_idx}}}])
    doc = docs_svc.documents().get(documentId=doc_id).execute()
    cursor = find_text_start(doc, ANCHOR_TEXT)
    print(f"  Cursor post-pageBreak exacto: idx={cursor}")

    # 2. Título de la nueva sección
    sec_title = (
        f"{sec}. {IDEMPOTENT_MARKER} (Insumos No Funcionales con Falla Comprobada y Consolidado Global 55 Intersecciones)"
        if cfg["include_global"]
        else f"{sec}. {IDEMPOTENT_MARKER} (Insumos No Funcionales con Falla Comprobada)"
    )
    cursor = insert_styled_paragraph(docs_svc, doc_id, cursor, sec_title, font_size=10.5, bold=True, color=NAVY_RGB, align="START", space_before=2, space_after=4)

    # 3. Párrafo introductorio sobrio y preciso
    pct_val = m["val_func"] / m["tot"] * 100
    pct_fn = m["func"] / m["tot"] * 100
    pct_fl = m["falla"] / m["tot"] * 100
    pct_sv = m["sin_ver"] / m["tot"] * 100
    intro_txt = (
        f"En complemento a la verificación física de presencia consignada en las secciones anteriores, se deja constancia "
        f"técnica del balance funcional registrado en el inventario base elaborado por la Corporación Colombia Digital (CCD — "
        f"tercero encargado del levantamiento de línea base, no interventoría) para los {m['tot']} insumos del Lote 2 instalados "
        f"en vía pública en las {m['cruces_total']} intersecciones de la presente acta (excluyendo cableado, bodega, datacenter "
        f"y Lote 1). De los {m['tot']} insumos verificados físicamente por CCD, {m['val_func']} ({pct_val:.1f}%) contaron con "
        f"validación funcional efectiva —{m['func']} ({pct_fn:.1f}%) clasificados como Funcionales y {m['falla']} ({pct_fl:.1f}%) "
        f"como No Funcionales con Falla Comprobada en {m['cruces_falla']} intersecciones—, mientras que {m['sin_ver']} ({pct_sv:.1f}%) "
        f"quedaron Sin Verificar Funcionalidad (equipos apagados al momento de la inspección, interfaz bloqueada o sin observación CCD)."
    )
    cursor = insert_styled_paragraph(docs_svc, doc_id, cursor, intro_txt, font_size=9.0, bold=False, color=BLACK_RGB, align="JUSTIFIED", space_before=1, space_after=4)

    # 4. Tabla X.1: Balance de Validación Funcional CCD por Intersección del Corredor
    cap1 = f"Tabla {sec}.1. Balance de Validación Funcional según Línea Base CCD por Intersección ({cfg['short_name']})"
    cursor = insert_styled_paragraph(docs_svc, doc_id, cursor, cap1, font_size=8.5, bold=True, color=NAVY_RGB, align="START", space_before=3, space_after=2)

    t1_rows = [[
        "Ítem\n5.4",
        "Intersección\n(Tabla 5.4)",
        "Total\nInsumos",
        "Validados\nFunc. / Total",
        "Funcional /\nTotal",
        "No Func. (Falla\nComprob.) / Total",
        "Sin Verificar\nFunc. / Total",
    ]]
    for ir in m["inter_rows"]:
        t = ir["tot"]
        if t == 0:
            t1_rows.append([str(ir["item"]), ir["inter"], "0", "0 / 0", "0 / 0", "0 / 0", ir["nota_corta"] or "0 / 0"])
        else:
            t1_rows.append([
                str(ir["item"]),
                ir["inter"],
                str(t),
                f"{ir['val_func']} / {t}",
                f"{ir['func']} / {t}",
                f"{ir['falla']} / {t}",
                f"{ir['sin_ver']} / {t}",
            ])
    t1_rows.append([
        "TOT",
        f"TOTAL {cfg['short_name'].upper()} ({m['cruces_total']} cruces)",
        str(m["tot"]),
        f"{m['val_func']} / {m['tot']}",
        f"{m['func']} / {m['tot']}",
        f"{m['falla']} / {m['tot']}",
        f"{m['sin_ver']} / {m['tot']}",
    ])
    # Suma exacta = 474 pt
    t1_widths = [30, 146, 44, 64, 60, 68, 62]
    cursor = insert_compact_table(
        docs_svc, doc_id, cursor, t1_rows, t1_widths,
        center_cols=(0, 2, 3, 4, 5, 6), red_col=5, green_col=4, amber_col=6,
        bold_last_row=True, font_size=7.5
    )

    if cfg["extra_note"]:
        cursor = insert_styled_paragraph(docs_svc, doc_id, cursor, cfg["extra_note"], font_size=7.5, italic=True, color=BLACK_RGB, align="JUSTIFIED", space_before=2, space_after=4)

    # 5. Tabla X.2: Desglose de Insumos No Funcionales con Falla Comprobada
    cap2 = f"Tabla {sec}.2. Desglose de los {m['falla']} Insumos No Funcionales con Falla Comprobada (Línea Base CCD — {m['cruces_falla']} Intersecciones)"
    cursor = insert_styled_paragraph(docs_svc, doc_id, cursor, cap2, font_size=8.5, bold=True, color=NAVY_RGB, align="START", space_before=5, space_after=2)

    t2_rows = [[
        "Ítem\n5.4",
        "Intersección",
        "Ítem\nContr.",
        "Descripción del Insumo",
        "Falla /\nTotal Ítem",
        "Hallazgo Comprobado en Campo (Línea Base CCD)",
    ]]
    for fg in m["fault_groups"]:
        t2_rows.append([
            str(fg["item_54"]),
            fg["inter"],
            fg["item_code"],
            fg["desc"],
            f"{fg['falla']} / {fg['tot_it']}",
            fg["obs"],
        ])
    t2_rows.append([
        "TOT",
        f"{m['cruces_falla']} intersecciones con falla comprobada",
        f"{len(m['fault_groups'])} ítems",
        "TOTAL INSUMOS CON FALLA COMPROBADA CCD",
        f"{m['falla']} und.",
        "Detalle unitario por serial en Anexo Excel oficial",
    ])
    # Suma exacta = 474 pt
    t2_widths = [28, 88, 42, 108, 48, 160]
    cursor = insert_compact_table(
        docs_svc, doc_id, cursor, t2_rows, t2_widths,
        center_cols=(0, 2, 4), red_col=4,
        bold_last_row=True, font_size=7.2
    )

    # 6. Solo en Acta 4: Tabla 5.3 Consolidado Global de las 4 Actas (55 Intersecciones)
    if cfg["include_global"]:
        cap3 = "Tabla 5.3. Balance Global Consolidado de Validación Funcional CCD — 100% de las 55 Intersecciones Lote 2 en Vía (Actas 1 a 4)"
        cursor = insert_styled_paragraph(docs_svc, doc_id, cursor, cap3, font_size=8.5, bold=True, color=NAVY_RGB, align="START", space_before=6, space_after=2)

        g_tot = g_vf = g_fn = g_fl = g_sv = g_cf = 0
        t3_rows = [[
            "Acta Consolidada",
            "Cruces\n(c/ Falla)",
            "Total\nInsumos",
            "Validados\nFunc. / Total",
            "Funcional /\nTotal",
            "No Func. (Falla\nComprob.) / Total",
            "Sin Verificar\nFunc. / Total",
        ]]
        for c_sub in ACTAS_CFG:
            ms = all_metrics[c_sub["acta_key"]]
            t3_rows.append([
                c_sub["short_name"],
                f"{ms['cruces_total']} ({ms['cruces_falla']})",
                str(ms["tot"]),
                f"{ms['val_func']} / {ms['tot']}",
                f"{ms['func']} / {ms['tot']}",
                f"{ms['falla']} / {ms['tot']}",
                f"{ms['sin_ver']} / {ms['tot']}",
            ])
            g_tot += ms["tot"]
            g_vf += ms["val_func"]
            g_fn += ms["func"]
            g_fl += ms["falla"]
            g_sv += ms["sin_ver"]
            g_cf += ms["cruces_falla"]

        t3_rows.append([
            "TOTAL LOTE 2 EN VÍA (4 ACTAS)",
            f"55 ({g_cf})",
            str(g_tot),
            f"{g_vf} / {g_tot}",
            f"{g_fn} / {g_tot}",
            f"{g_fl} / {g_tot}",
            f"{g_sv} / {g_tot}",
        ])
        t3_widths = [126, 48, 44, 64, 62, 68, 62]  # = 474 pt
        cursor = insert_compact_table(
            docs_svc, doc_id, cursor, t3_rows, t3_widths,
            center_cols=(1, 2, 3, 4, 5, 6), red_col=5, green_col=4, amber_col=6,
            bold_last_row=True, font_size=7.5
        )

    # 7. Cláusula Expresa de Salvedad Funcional (antes de Tareas y Firmas)
    cl_title = "Constancia y Salvedad Expresa sobre Estado Funcional (Línea Base CCD):"
    cursor = insert_styled_paragraph(docs_svc, doc_id, cursor, cl_title, font_size=9.0, bold=True, color=NAVY_RGB, align="START", space_before=6, space_after=2)

    extra_global = (
        " En el consolidado global de las 55 intersecciones del Lote 2 en vía (Actas 1 a 4), esta salvedad cobija "
        "doscientos setenta y cuatro (274) insumos con falla comprobada y trescientos sesenta y ocho (368) insumos "
        "sin verificación funcional sobre un total de mil novecientos diecisiete (1.917) equipos inventariados por CCD."
        if cfg["include_global"] else ""
    )
    cl_body = (
        f"Se deja constancia expresa de que la verificación física de presencia realizada en campo durante las "
        f"jornadas de recepción provisional (Oficio No. 202641520200032371) acredita únicamente la existencia material "
        f"de los insumos en sitio y NO subsana, convalida ni acepta funcionalmente los defectos documentados en el "
        f"inventario base elaborado por la Corporación Colombia Digital (CCD). En consecuencia, los {m['falla']} insumos "
        f"clasificados como No Funcionales con Falla Comprobada y los {m['sin_ver']} insumos clasificados como Sin Verificar "
        f"Funcionalidad en la presente acta quedan expresamente excluidos de recibo a satisfacción y de reconocimiento "
        f"económico definitivo, quedando supeditados a subsanación técnica, pruebas funcionales integrales y evaluación "
        f"en las mesas financieras de liquidación del Contrato No. 4152.010.26.1.003.2023 y en el proceso judicial "
        f"Rad. 76001-23-33-000-2025-00858-00.{extra_global}"
    )
    cursor = insert_styled_paragraph(docs_svc, doc_id, cursor, cl_body, font_size=8.8, bold=False, color=BLACK_RGB, align="JUSTIFIED", space_before=1, space_after=3)

    ref_line = f"Anexo digital oficial (listado unitario 1 a 1 con seriales y coordenadas): {EXCEL_REF} — {EXCEL_LINK}"
    cursor = insert_styled_paragraph(docs_svc, doc_id, cursor, ref_line, font_size=8.0, italic=True, color=NAVY_RGB, align="START", space_before=0, space_after=4)

    # 7b. Insertar salto de página limpio antes de 'TAREAS Y COMPROMISOS' para que Tareas + Firmas queden juntas en la hoja final
    #     y restaurar estilo uniforme (Arial 10.5pt negrilla) en el título 'TAREAS Y COMPROMISOS ESTABLECIDOS EN ESTA REUNIÓN'
    doc = docs_svc.documents().get(documentId=doc_id).execute()
    anc_start = find_text_start(doc, ANCHOR_TEXT)
    if anc_start is not None:
        safe_batch(docs_svc, doc_id, [{"insertPageBreak": {"location": {"index": anc_start}}}])
        doc = docs_svc.documents().get(documentId=doc_id).execute()
        anc_s = find_text_start(doc, ANCHOR_TEXT)
        if anc_s is not None:
            safe_batch(docs_svc, doc_id, [{
                "updateTextStyle": {
                    "range": {"startIndex": anc_s, "endIndex": anc_s + len(ANCHOR_TEXT)},
                    "textStyle": {
                        "weightedFontFamily": {"fontFamily": "Arial"},
                        "fontSize": {"magnitude": 10.5, "unit": "PT"},
                        "bold": True,
                        "foregroundColor": {"color": {"rgbColor": BLACK_RGB}},
                    },
                    "fields": "weightedFontFamily,fontSize,bold,foregroundColor",
                }
            }])

    # 7c. Eliminar párrafos vacíos sobrantes al final del documento (evita página final en blanco)
    doc = docs_svc.documents().get(documentId=doc_id).execute()
    body_els = doc["body"]["content"]
    while len(body_els) >= 2 and "paragraph" in body_els[-1]:
        txt_last = "".join(r.get("textRun", {}).get("content", "") for r in body_els[-1]["paragraph"].get("elements", []))
        if txt_last.strip() == "" and not any("pageBreak" in r or "inlineObjectElement" in r for r in body_els[-1]["paragraph"].get("elements", [])):
            # Solo borrar si hay al menos otro párrafo vacío antes del endIndex final (el último \n del doc no se puede borrar)
            prev_el = body_els[-2]
            if "paragraph" in prev_el:
                txt_prev = "".join(r.get("textRun", {}).get("content", "") for r in prev_el["paragraph"].get("elements", []))
                if txt_prev.strip() == "":
                    safe_batch(docs_svc, doc_id, [{"deleteContentRange": {"range": {"startIndex": prev_el["startIndex"], "endIndex": prev_el["endIndex"]}}}])
                    doc = docs_svc.documents().get(documentId=doc_id).execute()
                    body_els = doc["body"]["content"]
                    continue
        break

    # 8. Exportar PDF oficial desde Google Docs y actualizar in-place en Drive
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
    exp_url = f"https://docs.google.com/document/d/{doc_id}/export?format=pdf"
    r = requests.get(exp_url, headers={"Authorization": f"Bearer {creds.token}"}, stream=True, timeout=180)
    r.raise_for_status()
    os.makedirs(os.path.dirname(cfg["local_pdf"]), exist_ok=True)
    with open(cfg["local_pdf"], "wb") as fh:
        for chunk in r.iter_content(chunk_size=65536):
            if chunk:
                fh.write(chunk)

    pages_after = get_pdf_pages(cfg["local_pdf"])
    size_mb = os.path.getsize(cfg["local_pdf"]) / (1024 * 1024)
    delta = pages_after - pages_before if (pages_before > 0 and pages_after > 0) else 0
    print(f"  ✓ PDF exportado: {os.path.basename(cfg['local_pdf'])} ({size_mb:.2f} MB) | Páginas: {pages_before} -> {pages_after} (delta: {delta:+d})")

    for pid in cfg["pdf_ids"]:
        try:
            media = MediaFileUpload(cfg["local_pdf"], mimetype="application/pdf", resumable=True)
            up = drive_svc.files().update(fileId=pid, media_body=media, fields="id, name, webViewLink").execute()
            print(f"  ✓ PDF Drive actualizado in-place: {up['id']} ({up['name']})")
        except Exception as e:
            print(f"  ⚠️ No se pudo actualizar PDF espejo {pid}: {e}")

    return {
        "short_name": cfg["short_name"],
        "doc_id": doc_id,
        "pdf_id": cfg["pdf_ids"][0],
        "pages_before": pages_before,
        "pages_after": pages_after,
        "delta": delta,
        "falla": m["falla"],
        "sin_ver": m["sin_ver"],
        "tot": m["tot"],
    }


def main():
    creds = Credentials.from_authorized_user_file(TOKEN_PATH)
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
    docs_svc = build("docs", "v1", credentials=creds)
    drive_svc = build("drive", "v3", credentials=creds)

    all_metrics = load_acta_metrics()
    results = []
    for cfg in ACTAS_CFG:
        res = process_acta(docs_svc, drive_svc, creds, cfg, all_metrics)
        results.append(res)

    print("\n" + "=" * 76)
    print("RESUMEN FINAL DE ACTUALIZACIÓN DE LAS 4 ACTAS CONSOLIDADAS")
    print("=" * 76)
    tot_b = tot_a = tot_fl = tot_sv = tot_u = 0
    for r in results:
        print(
            f"  {r['short_name']:30s} | Págs: {r['pages_before']:2d} -> {r['pages_after']:2d} ({r['delta']:+d}) "
            f"| Fallas CCD: {r['falla']:3d} | Sin Verif: {r['sin_ver']:3d} | Total: {r['tot']:3d}"
        )
        tot_b += r["pages_before"]
        tot_a += r["pages_after"]
        tot_fl += r["falla"]
        tot_sv += r["sin_ver"]
        tot_u += r["tot"]
    print("-" * 76)
    print(f"  {'TOTAL (4 ACTAS)':30s} | Págs: {tot_b:3d} -> {tot_a:3d} ({tot_a - tot_b:+d}) | Fallas CCD: {tot_fl:3d} | Sin Verif: {tot_sv:3d} | Total: {tot_u:4d}")
    print("=" * 76)


if __name__ == "__main__":
    main()
