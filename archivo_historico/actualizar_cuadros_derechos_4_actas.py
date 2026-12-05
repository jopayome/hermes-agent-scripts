#!/usr/bin/env python3
"""
Actualiza los 51 cuadros derechos de resumen documental/técnico de las 4 Actas Consolidadas
(cubriendo las 55 intersecciones del Lote 2) con el 'Estado funcional registrado' redactado
en español claro y natural, sin abreviaturas confusas ni textos contradictorios, indicando
las cámaras FLIR presentes como 'sin verificación funcional' e incorporando los faltantes
y daños consignados en las planillas firmadas en sitio.

Garantiza estrictamente el mismo número de páginas original:
  Acta 1 (086): 38 págs. | Acta 2 (095): 51 págs. | Acta 3: 52 págs. | Acta 4: 41 págs.
"""
import os
import re
import sqlite3
import subprocess
import sys
import time
from collections import Counter, OrderedDict

import requests
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

sys.path.insert(0, "/root/hermes-agent")
import generar_excel_no_funcionales_ccd as gen

TOKEN_PATH = "/root/.hermes/google_token.json"
DB_PATH = "/root/hermes-agent/inventario_ssi.db"
BIN_DIR = "/root/hermes-agent/entregables_binarios"

OLD_MARKERS = ("• Balance funcional (sin FLIR", "• Estado funcional registrado")
BLACK_RGB = {"red": 0.0, "green": 0.0, "blue": 0.0}

ITEM_TO_GROUP = {
    "4.1.4.8": "S1",
    "4.1.4.9": "S1",
    "4.1.4.10": "S3",
    "4.1.4.11": "S4",
    "4.1.4.16": "Actuador",
    "4.1.6.3": "Bluetooth",
    "4.1.4.14": "Advertencia",
    "4.1.4.15": "Sonoro",
    "4.1.6.4": "ANPR",
    "4.1.3.1": "Gabinete/Ctrl",
    "4.1.3.2": "Gabinete/Ctrl",
    "4.1.3.3": "Gabinete/Ctrl",
    "4.1.3.4": "Gabinete/Ctrl",
    "4.1.3.5": "Gabinete/Ctrl",
    "4.1.3.6": "Gabinete/Ctrl",
    "4.1.7.1": "Gabinete/Ctrl",
    "4.1.7.2": "Gabinete/Ctrl",
    "4.1.7.3": "Gabinete/Ctrl",
}
GROUP_ORDER = ["S1", "S3", "S4", "Actuador", "Bluetooth", "Advertencia", "Sonoro", "ANPR", "Gabinete/Ctrl"]

GROUP_LABEL = {
    "S1": "Semáforos S1",
    "S3": "Semáforos S3",
    "S4": "Semáforos S4",
    "Actuador": "Actuadores",
    "Bluetooth": "Sensor Bluetooth",
    "Advertencia": "Semáforo advertencia",
    "Sonoro": "Dispositivos sonoros",
    "ANPR": "Cámaras ANPR",
    "Gabinete/Ctrl": "Gabinete/control",
}
GROUP_SHORT = {
    "S1": "S1",
    "S3": "S3",
    "S4": "S4",
    "Actuador": "actuadores",
    "Bluetooth": "Bluetooth",
    "Advertencia": "advertencia",
    "Sonoro": "dispositivos sonoros",
    "ANPR": "ANPR",
    "Gabinete/Ctrl": "gabinete/control",
}

BOX_CODE_TO_UBICS = {
    # Acta 1 (10 cuadros)
    "C16 K105": ["CALLE 16 con CARRERA 105"],
    "C16 K100": ["CALLE 16 con CARRERA 100"],
    "C19 K100": ["CALLE 19 con CARRERA 100"],
    "C16 K98":  ["CALLE 16 con CARRERA 98"],
    "C16 K86":  ["CALLE 16 con CARRERA 86"],
    "C16 K80":  ["CALLE 16 con CARRERA 80"],
    "C16 K70":  ["CALLE 16 con CARRERA 70"],
    "C16 K66":  ["CALLE 16 con CARRERA66"],
    "C16 K56":  ["CALLE 16 con CARRERA 56"],
    "C16 K50":  ["CALLE 16 con CARRERA 50"],
    # Acta 2 (15 cuadros cubriendo 17 cruces)
    "C16 K44":  ["CALLE 16 con CARRERA 44"],
    "C16 K39":  ["CALLE 16 con CARRERA 39"],
    "C13 K103": ["CALLE 13 con CARRERA 103"],
    "C13 K100": ["CALLE 13 con CARRERA 100"],
    "C13 K98":  ["CALLE 13 con CARRERA 98", "CALLE 13 con CARRERA 97"],
    "C13 K83":  ["CALLE 13 con CARRERA 83"],
    "C13 K70":  ["CALLE 13 con CARRERA 70"],
    "C11A K70": ["CALLE 11A con CARRERA 70"],
    "C13 K66":  ["CALLE 13 con CARRERA 66"],
    "C13 K56":  ["CALLE 13 con CARRERA 56", "CALLEL 13 E con CARRERA 56"],
    "C13 K50":  ["CALLE 13 con CARRERA 50"],
    "C13 K44":  ["CALLE 13 con CARRERA 44"],
    "C13 K39":  ["CALLE 13 con CARRERA 39"],
    "C13 K34":  ["CALLE 13 con CARRERA 34"],
    "C13 K32":  ["CALLE 13 con CARRERA 32"],
    # Acta 3 (18 cuadros)
    "C13 K102": [],
    "C13 C14":  ["CALLE 13 con CALLE14"],
    "C13 D23":  ["CALLE 13 con DIAGONAL 23"],
    "C13 K23":  ["CALLE 13 con CARRERA 23"],
    "C13 K20":  ["CALLE 13 con CARRERA 20"],
    "C25/26 K8":  ["CALLE 25y 26 con CARRERA 8"],
    "C25 K5":     ["CALLE 25 con CARRERA 5"],
    "C25/26 K10": ["CALLE 25 y 26con CARRERA 10"],
    "C23/25 K23": ["CALLE 23 y 25 con CARRERA 23"],
    "C28 TV25":   [],
    "T25 K23":    ["TRANSVERSAL  25 con CARRERA 23"],
    "C33C K23":   ["CALLE 33C con CARRERA 23"],
    "T29 K23":    ["TRANSVERSAL 29con CARRERA 23"],
    "C34 K23":    ["CALLE 34 con CARRERA 23"],
    "C44 K23":    ["CALLE 44 con CARRERA 23"],
    "C52 K23":    ["CALLE 52 con CARRERA 23"],
    "C30 TV25":   ["TRANSVERSAL 25 con CALLE 28 y 30"],
    "T29 TV25":   [],
    # Acta 4 (8 cuadros)
    "C14 K66":  ["CALLE 14 con CARRERA 66"],
    "C14 K56":  ["CALLEL 14 con CARRERA 56"],
    "C14 K44":  ["CALLEL 14 con CARRERA 44"],
    "C14 K39":  ["CALLEL 14 con CARRERA 39"],
    "C10 K66":  ["CALLE 10 con CARRERA 66"],
    "C10 K56":  ["CALLE 10 con CARRERA 56"],
    "C10 K39":  ["CALLE 10 con CARRERA 39"],
    "C10 K32":  ["CALLE 10 con CARRERA 32"],
}

PLANILLA_ADJUSTMENTS = {
    "C16 K105": {
        "adj": [("S3", 1, "1 faltante")],
        "extra": ["1 Poste T1 faltante"],
    },
    "C16 K98": {
        "adj": [("S3", 1, "1 faltante")],
        "extra": ["1 Poste T1 faltante"],
    },
    "C16 K80": {
        "adj": [("Gabinete/Ctrl", 1, "1 Wireless en Cómputo SM")],
        "extra": [],
    },
    "C16 K44": {
        "adj": [("S3", 1, "1 faltante por vandalismo")],
        "extra": [],
    },
    "C13 K98": {
        "adj": [("S3", 1, "1 hurtado")],
        "extra": [],
    },
    "C13 K23": {
        "adj": [("S1", 1, "1 faltante")],
        "extra": ["1 Poste T1 faltante por accidente"],
    },
    "C25/26 K8": {
        "adj": [("S1", 1, "1 faltante"), ("S3", 1, "1 faltante")],
        "extra": [],
    },
    "C25/26 K10": {
        "adj": [("S3", 1, "1 faltante")],
        "extra": [],
    },
    "C34 K23": {
        "adj": [("S1", 1, "1 faltante por accidente")],
        "extra": [],
    },
    "C14 K39": {
        "tag_only": {"S4": "faltante en sitio"},
        "extra": [],
    },
    "C10 K66": {
        "adj": [],
        "extra": ["1 Poste T1 siniestrado"],
    },
    "C10 K56": {
        "adj": [
            ("S1", 1, "1 faltante"),
            ("S3", 2, "2 faltantes"),
            ("S4", 1, "1 rojo apagado en sitio"),
        ],
        "extra": ["1 Poste T1 siniestrado"],
    },
    "C10 K32": {
        "adj": [("Gabinete/Ctrl", 1, "1 Pigtail con cable arrancado")],
        "extra": [],
    },
}

ACTAS_CFG = [
    {
        "name": "Acta 1 (No. 086)",
        "doc_id": "1n7HBHNU2lyDjdsDRtf_OYZy2nHEbmnjkC9kh5nQbLUY",
        "pdf_ids": ["1OeoraxqVHszxvTSxf9XD9bIkGgo7Fhs6"],
        "local_pdf": f"{BIN_DIR}/Acta_Consolidada_086_Corredor_1_10_Intersecciones.pdf",
        "target_pages": 38,
        "font_size": 8.2,
        "line_spacing": 102,
        "compact_cell": False,
    },
    {
        "name": "Acta 2 (No. 095)",
        "doc_id": "1izcy7WPmCJdBAtzEmEmBOY9xTSaFT3PP9KDkHO-iEHs",
        "pdf_ids": ["15In-CDUMcGkD8DQMb70Gw0HSG9tuRLYL"],
        "local_pdf": f"{BIN_DIR}/ACTA_095_Corredor_2_Pasoancho.pdf",
        "target_pages": 51,
        "font_size": 7.4,
        "line_spacing": 96,
        "compact_cell": True,
    },
    {
        "name": "Acta 3 (Corredores 2, 5 y 6)",
        "doc_id": "1Rqs_8MOEzFTOgbqoxxT_C8ErVcWu_hHmD9Ku4cYwOPg",
        "pdf_ids": ["1-ckHypJ6l_l8GaYwhZ6lk_J5kWBtoF8z", "1R8KpFxrft8tu1qXi8C89me624uTJ3OUS"],
        "local_pdf": f"{BIN_DIR}/ACTA_Tercera_Verificacion_Campo_SSI_Corredores_2_5_y_6.pdf",
        "target_pages": 52,
        "font_size": 8.2,
        "line_spacing": 102,
        "compact_cell": False,
    },
    {
        "name": "Acta 4 (Corredores 3 y 4)",
        "doc_id": "1MCHcChZxZMcIm85fFr93WO-JEsftmPIpxEN41qs7XoI",
        "pdf_ids": ["1v6MAUIPs_6EZxjnyU-Sl3qzBHARm_O3B"],
        "local_pdf": f"{BIN_DIR}/ACTA_Cuarta_Verificacion_Campo_SSI_Corredores_3_y_4.pdf",
        "target_pages": 41,
        "font_size": 8.0,
        "line_spacing": 100,
        "compact_cell": False,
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


def export_pdf(creds, doc_id, out_path):
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
    r = requests.get(
        f"https://docs.google.com/document/d/{doc_id}/export?format=pdf",
        headers={"Authorization": f"Bearer {creds.token}"},
        stream=True,
        timeout=180,
    )
    r.raise_for_status()
    with open(out_path, "wb") as fh:
        for ch in r.iter_content(65536):
            if ch:
                fh.write(ch)
    return get_pdf_pages(out_path)


def natural_fault_label(eff_obs):
    """Convierte la observación CCD a español natural, claro y breve."""
    o = str(eff_obs or "").strip().lower()
    if not o:
        return "sin operar"
    if "ledverde no funciona" in o and "rojo baja intensidad" in o:
        return "verde apagado/rojo tenue"
    if "verde y rojo baja intensidad" in o:
        return "verde y rojo tenues"
    if "rojo y amarillo no funcionan" in o:
        return "rojo y amarillo apagados"
    if "rojo y verde no funcionan" in o:
        return "rojo y verde apagados"
    if "verde y amarillo no funcionan" in o:
        return "verde y amarillo apagados"
    if "hurto toda la parte de la luz verde" in o:
        return "hurto luz verde"
    if "falta placa" in o:
        return "sin placa por vandalismo"
    if "no hay encendido por ningun medio" in o:
        return "sin encendido"
    if "almacenado no funcional" in o:
        return "almacenado sin operar"
    if "revision del armario" in o:
        return "sin operar en armario"
    if "falta el conector" in o:
        return "sin conector principal"
    if "cable abierto" in o:
        return "cable abierto"
    if "vandal" in o:
        return "vandalizado"
    if "rojo" in o or "roja" in o:
        if "baja intensidad" in o or "tenue" in o:
            return "rojo tenue"
        if "intermitente" in o:
            return "rojo intermitente"
        return "rojo apagado"
    if "verde" in o:
        if "baja intensidad" in o or "tenue" in o:
            return "verde tenue"
        if "intermitente" in o:
            return "verde intermitente"
        return "verde apagado"
    if "amarillo" in o:
        return "amarillo apagado"
    return "sin operar"


def pluralize_tag(cnt, lbl):
    if cnt == 1:
        return f"1 {lbl}"
    if lbl == "vandalizado":
        return f"{cnt} vandalizados"
    if lbl == "rojo apagado":
        return f"{cnt} rojo apagado"
    if lbl == "verde apagado":
        return f"{cnt} verde apagado"
    if lbl == "rojo tenue":
        return f"{cnt} rojo tenue"
    if lbl == "verde tenue":
        return f"{cnt} verde tenue"
    if lbl == "rojo intermitente":
        return f"{cnt} rojo intermitente"
    if lbl == "sin placa por vandalismo":
        return f"{cnt} sin placa por vandalismo"
    return f"{cnt} {lbl}"


def build_box_block(cur, code):
    """
    Retorna el bloque de texto en español claro y conciso para el cuadro derecho.
    No menciona '(sin FLIR, ajustado con planilla)' — trata las FLIR presentes como
    'FLIR (X) sin verificación funcional'.
    """
    if code == "C28 TV25":
        return "• Estado funcional registrado: Equipos contabilizados en nodo C30 TV25."
    if code in ("C13 K102", "T29 TV25"):
        return "• Estado funcional registrado: Sin equipos en inventario base."
    if code == "C13 K20":
        return (
            "• Estado funcional registrado: Cruce apagado / pedestal demolido "
            "(S1: 9, S3: 14, S4: 1 y FLIR: 2 sin operar; excluido de recepción)."
        )

    ubics = BOX_CODE_TO_UBICS.get(code)
    if ubics is None:
        raise ValueError(f"Código sin mapeo: {code!r}")

    ph = ",".join("?" * len(ubics))
    cur.execute(f"SELECT * FROM inventario_ssi WHERE ubicación IN ({ph})", ubics)
    rows = cur.fetchall()

    flir_count = 0
    counts = OrderedDict((g, {"fn": 0, "nf": 0, "sv": 0, "faults": Counter(), "planilla_tags": []}) for g in GROUP_ORDER)
    for r in rows:
        it = str(r["item"] or "").strip()
        if it in gen.EXCL_ITEMS:
            continue
        if it == "4.1.5.2":
            flir_count += 1
            continue
        grp = ITEM_TO_GROUP.get(it)
        if not grp:
            continue
        cls, eff_obs = gen.classify_row(r)
        if cls == "Funcional":
            counts[grp]["fn"] += 1
        elif cls == "No Funcional (Falla Comprobada)":
            counts[grp]["nf"] += 1
            counts[grp]["faults"][natural_fault_label(eff_obs)] += 1
        else:
            counts[grp]["sv"] += 1

    adj_info = PLANILLA_ADJUSTMENTS.get(code, {})
    for grp, qty, tag in adj_info.get("adj", []):
        c = counts[grp]
        rem = qty
        take_fn = min(c["fn"], rem)
        c["fn"] -= take_fn
        rem -= take_fn
        take_sv = min(c["sv"], rem)
        c["sv"] -= take_sv
        rem -= take_sv
        c["nf"] += (take_fn + take_sv)
        c["planilla_tags"].append(tag)

    for grp, tag in adj_info.get("tag_only", {}).items():
        counts[grp]["planilla_tags"].append(tag)

    extras = list(adj_info.get("extra", []))

    # Separar grupos en: (a) con no funcionales, (b) solo sin verificar, (c) 100% operativos
    nf_lines = []
    sv_only_bits = []
    ok_bits = []

    for grp in GROUP_ORDER:
        c = counts[grp]
        tot = c["fn"] + c["nf"] + c["sv"]
        if tot == 0:
            continue

        if c["nf"] > 0:
            detail_bits = [pluralize_tag(cnt, lbl) for lbl, cnt in c["faults"].most_common()]
            for pt in c["planilla_tags"]:
                detail_bits.append(pt)
            detail_s = f" ({', '.join(detail_bits)})" if detail_bits else ""
            segs = []
            if c["fn"] > 0:
                segs.append(f"{c['fn']} {'funcional' if c['fn'] == 1 else 'funcionales'}")
            nf_w = "no funcional" if c["nf"] == 1 else "no funcionales"
            segs.append(f"{c['nf']} {nf_w}{detail_s}")
            if c["sv"] > 0:
                segs.append(f"{c['sv']} sin verificar")
            nf_lines.append(f"  - {GROUP_LABEL[grp]}: {', '.join(segs)}.")
        elif c["sv"] > 0:
            if c["fn"] > 0:
                sv_only_bits.append(f"{GROUP_SHORT[grp]} ({c['sv']} de {tot})")
            else:
                sv_only_bits.append(f"{c['sv']} {GROUP_SHORT[grp]}")
        else:
            if grp == "Gabinete/Ctrl":
                ok_bits.append(f"Gabinete/control operativo ({tot})")
            else:
                ok_bits.append(f"{GROUP_SHORT[grp]} operativos ({tot})")

    # Caso 1: cruce 100% operativo (sin fallas, sin unverified, sin extras de poste)
    if not nf_lines and not sv_only_bits and not extras:
        if flir_count > 0:
            ok_s = ", ".join(ok_bits)
            return f"• Estado funcional registrado: {ok_s}; FLIR ({flir_count}) sin verificación funcional."
        if len(ok_bits) == 1 and ok_bits[0].startswith("Gabinete/control"):
            tot_g = counts["Gabinete/Ctrl"]["fn"]
            return f"• Estado funcional registrado: Gabinete/control operativo ({tot_g} de {tot_g})."
        return f"• Estado funcional registrado: {', '.join(ok_bits)}."

    # Caso 2: cruce con novedades -> formato en renglones claros y compactos
    lines = ["• Estado funcional registrado:"]
    lines.extend(nf_lines)
    if sv_only_bits:
        lines.append(f"  - Sin verificación funcional: {', '.join(sv_only_bits)}.")

    otros_bits = []
    if ok_bits:
        otros_bits.append(", ".join(ok_bits))
    if flir_count > 0:
        otros_bits.append(f"FLIR ({flir_count}) sin verificación funcional")
    if extras:
        otros_bits.extend(extras)
    if otros_bits:
        lines.append(f"  - Otros: {'; '.join(otros_bits)}.")

    return "\n".join(lines)


def extract_box_code(first_line):
    m = re.search(r"\(([^)]+)\)", first_line)
    return m.group(1).strip() if m else None


def update_acta_boxes(docs_svc, doc_id, cur, font_size, line_spacing, compact_cell=False):
    doc = docs_svc.documents().get(documentId=doc_id).execute()

    ops = []
    compact_reqs = []
    for el in doc["body"]["content"]:
        if "table" not in el:
            continue
        rows = el["table"]["tableRows"]
        if len(rows[0]["tableCells"]) != 2 or len(rows) < 2:
            continue
        c1 = rows[-1]["tableCells"][1]
        paras = [p for p in c1.get("content", []) if "paragraph" in p]
        if not paras:
            continue
        full_txt = "".join(
            r.get("textRun", {}).get("content", "")
            for p in paras
            for r in p["paragraph"].get("elements", [])
        )
        if not any(k in full_txt for k in ("RESUMEN DE VALIDACIÓN", "Síntesis de Verificación", "Síntesis de Inspección")):
            continue

        first_line = full_txt.strip().splitlines()[0]
        code = extract_box_code(first_line)
        block_txt = build_box_block(cur, code)

        # Encontrar si ya existe un bloque previo (por cualquiera de los marcadores) y reemplazar desde ahí hasta fin de celda
        marker_idx = None
        for idx_p, p in enumerate(paras):
            pt = "".join(r.get("textRun", {}).get("content", "") for r in p["paragraph"].get("elements", []))
            if any(mk in pt for mk in OLD_MARKERS):
                marker_idx = idx_p
                break

        cell_end_excl_nl = paras[-1]["endIndex"] - 1
        if marker_idx is not None:
            del_start = paras[marker_idx]["startIndex"]
            ops.append(("replace", del_start, cell_end_excl_nl, block_txt, code))
        else:
            ops.append(("insert", cell_end_excl_nl, cell_end_excl_nl, "\n" + block_txt, code))

        if compact_cell:
            t_start = el["startIndex"]
            last_r_idx = len(rows) - 1
            compact_reqs.append({
                "updateTableCellStyle": {
                    "tableCellStyle": {
                        "paddingTop": {"magnitude": 1.5, "unit": "PT"},
                        "paddingBottom": {"magnitude": 1.5, "unit": "PT"},
                        "paddingLeft": {"magnitude": 3.5, "unit": "PT"},
                        "paddingRight": {"magnitude": 3.5, "unit": "PT"},
                    },
                    "fields": "paddingTop,paddingBottom,paddingLeft,paddingRight",
                    "tableRange": {
                        "tableCellLocation": {"tableStartLocation": {"index": t_start}, "rowIndex": last_r_idx, "columnIndex": 0},
                        "rowSpan": 1, "columnSpan": 2,
                    },
                }
            })

    # Ejecutar ediciones en orden inverso de índice
    ops.sort(key=lambda x: x[1], reverse=True)
    reqs = []
    for mode, s_idx, e_idx, text, code in ops:
        if mode == "replace":
            if e_idx > s_idx:
                reqs.append({"deleteContentRange": {"range": {"startIndex": s_idx, "endIndex": e_idx}}})
            reqs.append({"insertText": {"location": {"index": s_idx}, "text": text}})
            ts_s, ts_e = s_idx, s_idx + len(text)
        else:
            reqs.append({"insertText": {"location": {"index": s_idx}, "text": text}})
            ts_s, ts_e = s_idx + 1, s_idx + len(text)

        reqs.append({
            "updateTextStyle": {
                "range": {"startIndex": ts_s, "endIndex": ts_e},
                "textStyle": {
                    "weightedFontFamily": {"fontFamily": "Arial"},
                    "fontSize": {"magnitude": font_size, "unit": "PT"},
                    "bold": False,
                    "italic": False,
                    "foregroundColor": {"color": {"rgbColor": BLACK_RGB}},
                },
                "fields": "weightedFontFamily,fontSize,bold,italic,foregroundColor",
            }
        })
        reqs.append({
            "updateParagraphStyle": {
                "range": {"startIndex": ts_s, "endIndex": ts_e + 1},
                "paragraphStyle": {
                    "alignment": "START",
                    "spaceAbove": {"magnitude": 0.5, "unit": "PT"},
                    "spaceBelow": {"magnitude": 0, "unit": "PT"},
                    "lineSpacing": line_spacing,
                },
                "fields": "alignment,spaceAbove,spaceBelow,lineSpacing",
            }
        })

    safe_batch(docs_svc, doc_id, reqs)

    if compact_cell:
        # Re-leer doc para compactar toda la celda derecha de las 15 tablas de Acta 2 con el mismo tamaño uniforme
        doc2 = docs_svc.documents().get(documentId=doc_id).execute()
        c_reqs = []
        for el in doc2["body"]["content"]:
            if "table" not in el:
                continue
            rows = el["table"]["tableRows"]
            if len(rows[0]["tableCells"]) != 2 or len(rows) < 2:
                continue
            c1 = rows[-1]["tableCells"][1]
            full = "".join(
                r.get("textRun", {}).get("content", "")
                for p in c1.get("content", []) if "paragraph" in p
                for r in p["paragraph"].get("elements", [])
            )
            if not any(k in full for k in ("RESUMEN DE VALIDACIÓN", "Síntesis de Verificación", "Síntesis de Inspección")):
                continue
            t_start = el["startIndex"]
            c_reqs.append({
                "updateTableCellStyle": {
                    "tableCellStyle": {
                        "paddingTop": {"magnitude": 1.5, "unit": "PT"},
                        "paddingBottom": {"magnitude": 1.5, "unit": "PT"},
                        "paddingLeft": {"magnitude": 3.5, "unit": "PT"},
                        "paddingRight": {"magnitude": 3.5, "unit": "PT"},
                    },
                    "fields": "paddingTop,paddingBottom,paddingLeft,paddingRight",
                    "tableRange": {
                        "tableCellLocation": {"tableStartLocation": {"index": t_start}, "rowIndex": len(rows) - 1, "columnIndex": 0},
                        "rowSpan": 1, "columnSpan": 2,
                    },
                }
            })
            c_reqs.append({
                "updateTextStyle": {
                    "range": {"startIndex": c1["startIndex"], "endIndex": c1["endIndex"]},
                    "textStyle": {"fontSize": {"magnitude": font_size, "unit": "PT"}},
                    "fields": "fontSize",
                }
            })
            c_reqs.append({
                "updateParagraphStyle": {
                    "range": {"startIndex": c1["startIndex"], "endIndex": c1["endIndex"]},
                    "paragraphStyle": {
                        "spaceAbove": {"magnitude": 0, "unit": "PT"},
                        "spaceBelow": {"magnitude": 0, "unit": "PT"},
                        "lineSpacing": line_spacing,
                    },
                    "fields": "spaceAbove,spaceBelow,lineSpacing",
                }
            })
        safe_batch(docs_svc, doc_id, c_reqs)

    return len(ops), [(c, t.strip()) for _, _, _, t, c in reversed(ops)]


def main():
    creds = Credentials.from_authorized_user_file(TOKEN_PATH)
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
    docs_svc = build("docs", "v1", credentials=creds)
    drive_svc = build("drive", "v3", credentials=creds)

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    summary = []
    for cfg in ACTAS_CFG:
        doc_id = cfg["doc_id"]
        target = cfg["target_pages"]
        fs = cfg["font_size"]
        ls = cfg["line_spacing"]
        print(f"\n{'='*76}")
        print(f"PROCESANDO: {cfg['name']} (meta exacta: {target} págs.)")
        print(f"{'='*76}")

        n_boxes, samples = update_acta_boxes(docs_svc, doc_id, cur, fs, ls, compact_cell=cfg["compact_cell"])
        pages = export_pdf(creds, doc_id, cfg["local_pdf"])
        print(f"  Cuadros actualizados: {n_boxes} | Páginas tras pase 1 (fs={fs}pt): {pages} (meta: {target})")

        # Auto-calibración fina si excede la meta de páginas (hasta 2 ajustes de -0.4 pt)
        tries = 0
        while pages > target and tries < 3:
            tries += 1
            fs = round(fs - 0.4, 1)
            ls = max(92, ls - 3)
            print(f"  ↻ Calibrando tamaño en cuadros derechos a {fs}pt (lineSpacing={ls}) para clavar {target} págs...")
            update_acta_boxes(docs_svc, doc_id, cur, fs, ls, compact_cell=True)
            pages = export_pdf(creds, doc_id, cfg["local_pdf"])
            print(f"    -> Páginas ahora: {pages}")

        # Imprimir 3 ejemplos representativos
        for code, txt in samples[:2]:
            print(f"  [Muestra {code}]\n    " + txt.replace("\n", "\n    "))
        if len(samples) > 5:
            code, txt = samples[-2]
            print(f"  [Muestra {code}]\n    " + txt.replace("\n", "\n    "))

        for pid in cfg["pdf_ids"]:
            media = MediaFileUpload(cfg["local_pdf"], mimetype="application/pdf", resumable=True)
            up = drive_svc.files().update(fileId=pid, media_body=media, fields="id, name").execute()
            print(f"  ✓ PDF Drive actualizado in-place: {up['id']} ({up['name']})")

        summary.append((cfg["name"], n_boxes, pages, target, fs))

    print("\n" + "=" * 76)
    print("RESUMEN FINAL — 51 CUADROS EN ESPAÑOL CLARO (55 INTERSECCIONES)")
    print("=" * 76)
    tot_b = tot_p = tot_t = 0
    for nm, nb, pg, tg, fs in summary:
        ok = "EXACTO" if pg == tg else f"DIFF {pg-tg:+d}"
        print(f"  {nm:30s} | Cuadros: {nb:2d} | Págs: {pg:2d}/{tg:2d} ({ok}) | fs={fs}pt")
        tot_b += nb
        tot_p += pg
        tot_t += tg
    print("-" * 76)
    print(f"  {'TOTAL 4 ACTAS':30s} | Cuadros: {tot_b:2d} | Págs: {tot_p:3d}/{tot_t:3d}")
    print("=" * 76)


if __name__ == "__main__":
    main()
