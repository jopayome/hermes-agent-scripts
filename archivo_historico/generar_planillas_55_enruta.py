#!/usr/bin/env python3
"""
Genera las 55 Planillas de Verificación en Campo EN BLANCO para recorrido conjunto
con dos (2) delegados de ENRUTA (1 hoja Carta exacta por intersección = 55 páginas).
Usa la línea base oficial CCD (inventario_ssi.db + master_55_intersecciones.json)
sin notas prellenadas de visitas previas, con bloque de firmas para:
  - Firma Delegado 1 — ENRUTA
  - Firma Delegado 2 — ENRUTA
  - Firma Delegado Secretaría de Movilidad — Cali (x2)
Sube o actualiza el PDF resultante en Google Drive (Carpeta 'Actas').
"""
import json
import os
import re
import sqlite3
import subprocess
import sys
from collections import OrderedDict

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

sys.path.insert(0, "/root/hermes-agent")
import generar_excel_no_funcionales_ccd as gen

DB_PATH = "/root/hermes-agent/inventario_ssi.db"
M55_PATH = "/root/hermes-agent/master_55_intersecciones.json"
TOKEN_PATH = "/root/.hermes/google_token.json"
ACTAS_FOLDER_ID = "1FHgNwNYF0B-hGRWN-hDyJ7ssefPNhM3B"
FILE_NAME = "PLANILLAS_VERIFICACION_55_INTERSECCIONES_ENRUTA_SSI_2026.pdf"
OUT_PATH = f"/root/hermes-agent/entregables_binarios/{FILE_NAME}"

# Orden de presentación canónico de ítems en las planillas
ITEM_SORT_KEY = {
    "4.1.3.1": 1, "4.1.3.2": 2, "4.1.3.3": 3, "4.1.3.4": 4, "4.1.3.5": 5,
    "4.1.3.6": 6, "4.1.3.7": 7, "4.1.3.8": 8, "4.1.3.9": 9,
    "4.1.5.2": 10,
    "4.1.4.8": 11, "4.1.4.9": 12, "4.1.4.10": 13, "4.1.4.11": 14,
    "4.1.5.1": 15, "4.1.5.3": 16, "4.1.5.4": 17, "4.1.5.5": 18,
    "4.1.5.6": 19, "4.1.5.7": 20, "4.1.5.8": 21,
    "4.1.4.15": 22, "4.1.4.16": 23, "4.1.4.17": 24, "4.1.4.18": 25,
    "4.1.4.19": 26, "4.1.4.20": 27, "4.1.4.21": 28, "4.1.4.22": 29,
    "4.1.4.23": 30, "4.1.4.24": 31,
}


def get_corredor(item_54):
    if 1 <= item_54 <= 14:
        return "CORREDOR 1: CALLE 16 / CALLE 19"
    if 15 <= item_54 <= 34:
        return "CORREDOR 2: CALLE 13 (PASOANCHO)"
    if 35 <= item_54 <= 38:
        return "CORREDOR 3: CALLE 14"
    if 39 <= item_54 <= 42:
        return "CORREDOR 4: CALLE 10"
    if 43 <= item_54 <= 45:
        return "CORREDOR 5: CALLE 25 / AUTOPISTA SURORIENTAL"
    return "CORREDOR 6: TRANSVERSAL 25 / CARRERA 23"


def sanitize_ubicacion(ubic, item_54):
    if item_54 == 47:
        return "CALLE 28 con TRANSVERSAL 25 (Par Vial C28–C30)"
    if item_54 == 54:
        return "CALLE 30 con TRANSVERSAL 25 (Par Vial C28–C30)"
    s = str(ubic or "").strip()
    s = s.replace("CALLEL ", "CALLE ")
    s = re.sub(r"CARRERA(\d)", r"CARRERA \1", s)
    s = re.sub(r"CALLE(\d)", r"CALLE \1", s)
    s = s.replace("25y 26", "25 y 26")
    s = s.replace("26con ", "26 con ")
    s = s.replace("29con ", "29 con ")
    s = re.sub(r"\s+", " ", s)
    return s.strip()


def get_clean_serial(r):
    alt = str(r["digite_serial_si_es_el_caso"] or "").strip()
    pri = str(r["serial_del_insumo"] or "").strip()
    if alt and alt.lower() not in ("aplica", "no aplica", "sin serial", "n/a", "none"):
        return alt
    if pri and pri.lower() not in ("aplica", "no aplica", "sin serial", "n/a", "none"):
        return pri
    return "SIN SERIAL"


def build_inventory_rows(cur, ubic):
    """Agrupa las filas de inventario igual que en las planillas oficiales (equipos serializados 1 a 1; masivos agrupados)."""
    cur.execute("SELECT rowid, * FROM inventario_ssi WHERE ubicación = ? ORDER BY item, rowid", (ubic,))
    raw = [r for r in cur.fetchall() if str(r["item"] or "").strip() not in gen.EXCL_ITEMS]

    grouped = OrderedDict()
    for r in raw:
        it = str(r["item"] or "").strip()
        desc = str(r["descripción"] or "").replace(" (UND)", "").strip()
        marca = str(r["marca"] or "").strip()
        modelo = str(r["modelo"] or "").strip()
        mm_str = f"{marca} {modelo}".strip() if (marca and modelo and modelo.lower() != marca.lower()) else (marca or modelo or "-")
        sn = get_clean_serial(r)

        if sn != "SIN SERIAL":
            key = ("SN", it, desc, mm_str, sn, r["rowid"])
        else:
            key = ("BULK", it, desc, mm_str, "SIN SERIAL")

        if key not in grouped:
            grouped[key] = {"it": it, "desc": desc, "mm": mm_str, "sn": sn, "cnt": 0}
        grouped[key]["cnt"] += 1

    items = list(grouped.values())
    items.sort(key=lambda x: (ITEM_SORT_KEY.get(x["it"], 99), x["it"], x["sn"]))
    return items, len(raw)


def main():
    with open(M55_PATH, "r", encoding="utf-8") as f:
        m55_list = sorted(json.load(f), key=lambda x: x["item"])

    assert len(m55_list) == 55, f"Esperadas 55 intersecciones, halladas {len(m55_list)}"

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    # Colores institucionales Alcaldía de Santiago de Cali
    NAVY = colors.HexColor("#184C78")
    TEAL = colors.HexColor("#0F6A9A")
    RED = colors.HexColor("#C0392B")
    BORDER = colors.HexColor("#8CAEC4")
    LIGHT_BG = colors.HexColor("#F2F7FA")
    DARK_TXT = colors.HexColor("#1A1A1A")
    MUTED_TXT = colors.HexColor("#555555")

    # Estilos tipográficos
    s_inst = ParagraphStyle("inst", fontName="Helvetica-Bold", fontSize=8.5, leading=10, alignment=1, textColor=NAVY)
    s_main = ParagraphStyle("main", fontName="Helvetica-Bold", fontSize=10.6, leading=12.6, alignment=1, textColor=TEAL)
    s_sub  = ParagraphStyle("sub",  fontName="Helvetica-Bold", fontSize=8.5, leading=10.5, alignment=1, textColor=RED)
    s_meta = ParagraphStyle("meta", fontName="Helvetica", fontSize=7.4, leading=9.5, textColor=DARK_TXT)
    s_th   = ParagraphStyle("th",   fontName="Helvetica-Bold", fontSize=7.2, leading=8.4, alignment=1, textColor=colors.white)
    s_td   = ParagraphStyle("td",   fontName="Helvetica", fontSize=7.0, leading=8.3, textColor=DARK_TXT)
    s_td_c = ParagraphStyle("tdc",  fontName="Helvetica", fontSize=7.0, leading=8.3, alignment=1, textColor=DARK_TXT)
    s_sn_r = ParagraphStyle("snr",  fontName="Helvetica-Bold", fontSize=7.0, leading=8.3, alignment=1, textColor=RED)
    s_note = ParagraphStyle("note", fontName="Helvetica-Oblique", fontSize=7.2, leading=9.2, alignment=1, textColor=MUTED_TXT)
    s_obs  = ParagraphStyle("obs",  fontName="Helvetica-Bold", fontSize=7.4, leading=9.2, textColor=NAVY)
    s_sig  = ParagraphStyle("sig",  fontName="Helvetica", fontSize=7.1, leading=10.2, textColor=DARK_TXT)
    s_foot = ParagraphStyle("foot", fontName="Helvetica-Oblique", fontSize=6.5, leading=8.0, alignment=1, textColor=MUTED_TXT)

    doc = SimpleDocTemplate(
        OUT_PATH,
        pagesize=letter,
        leftMargin=12 * mm,
        rightMargin=12 * mm,
        topMargin=10 * mm,
        bottomMargin=10 * mm,
        title="Planillas de Verificación en Campo (55 Intersecciones) — Recorrido Conjunto con ENRUTA (SSI)",
    )
    usable_w = letter[0] - 24 * mm  # ~544 pt

    story = []

    for idx_pg, loc in enumerate(m55_list):
        it54 = loc["item"]
        ubic_raw = loc["ubicacion_db"]
        ubic_disp = sanitize_ubicacion(ubic_raw, it54)
        codigo = re.sub(r"\s+", " ", str(loc["interseccion"] or "")).strip()
        mod_54 = str(loc.get("equipos_5_4") or "SSI").strip()
        corredor = get_corredor(it54)

        inv_rows, tot_ccd = build_inventory_rows(cur, ubic_raw)

        # 1. Encabezado institucional
        story.append(Paragraph("ALCALDÍA DE SANTIAGO DE CALI | SECRETARÍA DE MOVILIDAD", s_inst))
        story.append(Paragraph("PLANILLA DE VERIFICACIÓN EN CAMPO — RECORRIDO CONJUNTO CON ENRUTA (SSI)", s_main))
        story.append(Paragraph(f"{corredor}  •  FICHA DE VERIFICACIÓN TÉCNICA #{it54:02d} DE 55", s_sub))
        story.append(Spacer(1, 4))

        # 2. Cuadro de metadatos (100% en blanco para diligenciar en campo)
        meta_data = [
            [
                Paragraph(
                    f"<b>Intersección:</b> {ubic_disp}<br/>"
                    f"<b>Código Cronograma:</b> {codigo}<br/>"
                    f"<b>Modalidad Tabla 5.4:</b> {mod_54}",
                    s_meta,
                ),
                Paragraph(
                    "<b>Fecha Visita:</b> ____ / ____ / 2026<br/>"
                    "<b>Hora Inicio:</b> ________  <b>Final:</b> ________<br/>"
                    "<b>Recorrido Conjunto SM – ENRUTA</b>",
                    s_meta,
                ),
                Paragraph(
                    f"<b>Insumos Contabilizados CCD:</b> {tot_ccd} UND<br/>"
                    "<b>Estado:</b> [ ] Operativo  [ ] Apagado  [ ] Falla<br/>"
                    "<b>Concepto:</b> [ ] Conforme  [ ] Con Novedad",
                    s_meta,
                ),
            ],
            [
                Paragraph("<b>Cuadrilla Técnica / Asistentes:</b> ____________________________________________", s_meta),
                "",
                Paragraph("<b>Referencia:</b> SSI Lote 2 — Inventario CCD", s_meta),
            ],
        ]
        t_meta = Table(meta_data, colWidths=[usable_w * 0.37, usable_w * 0.28, usable_w * 0.35])
        t_meta.setStyle(TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
            ("SPAN", (0, 1), (1, 1)),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ("BACKGROUND", (0, 0), (-1, 0), LIGHT_BG),
        ]))
        story.append(t_meta)
        story.append(Spacer(1, 5))

        # 3. Tabla de inventario CCD en blanco (altura adaptable para garantizar 1 página exacta)
        n_rows = len(inv_rows) if inv_rows else 6
        v_pad = 1.9 if n_rows >= 18 else (2.4 if n_rows >= 14 else 3.4)
        td_fs = 6.8 if n_rows >= 18 else 7.2
        s_td_dyn  = ParagraphStyle("tdd",  parent=s_td,   fontSize=td_fs, leading=td_fs + 1.2)
        s_tdc_dyn = ParagraphStyle("tdcd", parent=s_td_c, fontSize=td_fs, leading=td_fs + 1.2)
        s_snr_dyn = ParagraphStyle("snrd", parent=s_sn_r, fontSize=td_fs, leading=td_fs + 1.2)

        tbl_data = [[
            Paragraph("[✓]", s_th),
            Paragraph("Componente / Insumo", s_th),
            Paragraph("Marca / Modelo", s_th),
            Paragraph("Serial CCD", s_th),
            Paragraph("Cant.", s_th),
            Paragraph("Serial en Placa<br/>(Campo)", s_th),
            Paragraph("Estado / Observación en Vía", s_th),
        ]]

        col_w = [
            usable_w * 0.045,  # [✓]
            usable_w * 0.255,  # Componente
            usable_w * 0.145,  # Marca / Modelo
            usable_w * 0.135,  # Serial CCD
            usable_w * 0.080,  # Cant. ___ / N
            usable_w * 0.115,  # Serial Campo
            usable_w * 0.225,  # Estado / Obs (100% en blanco)
        ]

        extra_spans = []
        if inv_rows:
            for r in inv_rows:
                sn_para = Paragraph(r["sn"], s_snr_dyn if r["sn"] != "SIN SERIAL" else s_tdc_dyn)
                tbl_data.append([
                    Paragraph("[ ]", s_tdc_dyn),
                    Paragraph(r["desc"], s_td_dyn),
                    Paragraph(r["mm"], s_td_dyn),
                    sn_para,
                    Paragraph(f"____ / {r['cnt']}", s_tdc_dyn),
                    Paragraph("", s_td_dyn),
                    Paragraph("", s_td_dyn),
                ])
        else:
            # Intersecciones con 0 UND en CCD (#16 C13XK102 y #55 T29XTV25)
            tbl_data.append([
                Paragraph(
                    "Sin insumos registrados en la línea base CCD (0 UND). "
                    "Utilice las filas en blanco para registrar cualquier elemento o novedad observada en vía durante el recorrido con ENRUTA.",
                    s_note,
                ),
                "", "", "", "", "", "",
            ])
            extra_spans.append(("SPAN", (0, 1), (6, 1)))
            extra_spans.append(("BACKGROUND", (0, 1), (6, 1), LIGHT_BG))
            for _ in range(5):
                tbl_data.append([
                    Paragraph("[ ]", s_tdc_dyn),
                    Paragraph("", s_td_dyn),
                    Paragraph("", s_td_dyn),
                    Paragraph("", s_tdc_dyn),
                    Paragraph("____ / ___", s_tdc_dyn),
                    Paragraph("", s_td_dyn),
                    Paragraph("", s_td_dyn),
                ])

        t_inv = Table(tbl_data, colWidths=col_w, repeatRows=1)
        inv_styles = [
            ("BACKGROUND", (0, 0), (-1, 0), TEAL),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.45, BORDER),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 3),
            ("RIGHTPADDING", (0, 0), (-1, -1), 3),
            ("TOPPADDING", (0, 0), (-1, 0), 3.5),
            ("BOTTOMPADDING", (0, 0), (-1, 0), 3.5),
            ("TOPPADDING", (0, 1), (-1, -1), v_pad),
            ("BOTTOMPADDING", (0, 1), (-1, -1), v_pad),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
        ] + extra_spans
        if not inv_rows:
            # Dar altura cómoda a las 5 filas manuales en blanco
            inv_styles.append(("TOPPADDING", (0, 2), (-1, -1), 7))
            inv_styles.append(("BOTTOMPADDING", (0, 2), (-1, -1), 7))
        t_inv.setStyle(TableStyle(inv_styles))
        story.append(t_inv)
        story.append(Spacer(1, 5))

        # 4. Observaciones manuscritas (líneas en blanco)
        story.append(Paragraph("Observaciones de Verificación en Campo (Recorrido Conjunto Secretaría de Movilidad – ENRUTA):", s_obs))
        obs_lines = 2 if n_rows >= 19 else (3 if n_rows >= 15 else 4)
        obs_h = 14 if n_rows >= 18 else 17
        obs_data = [[""] for _ in range(obs_lines)]
        t_obs = Table(obs_data, colWidths=[usable_w], rowHeights=[obs_h] * obs_lines)
        t_obs.setStyle(TableStyle([
            ("LINEBELOW", (0, 0), (-1, -1), 0.5, colors.HexColor("#888888")),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ]))
        story.append(t_obs)
        story.append(Spacer(1, 14 if n_rows >= 18 else 20))

        # 5. Bloque de 4 firmas (2 Delegados ENRUTA + 2 Delegados Secretaría de Movilidad)
        def sig_cell(role_title, second_label="C.C.:"):
            return Paragraph(
                f"____________________________________________<br/>"
                f"<b>{role_title}</b><br/>"
                f"Nombre: ____________________________________<br/>"
                f"{second_label} ______________________________________",
                s_sig,
            )

        sig_gap = 12 if n_rows >= 18 else 20
        sig_data = [
            [
                sig_cell("Firma Delegado 1 — ENRUTA", "Cargo / C.C.:"),
                "",
                sig_cell("Firma Delegado Secretaría de Movilidad — Cali", "C.C.:"),
            ],
            ["", "", ""],
            [
                sig_cell("Firma Delegado 2 — ENRUTA", "Cargo / C.C.:"),
                "",
                sig_cell("Firma Delegado Secretaría de Movilidad — Cali", "C.C.:"),
            ],
        ]
        t_sig = Table(sig_data, colWidths=[usable_w * 0.46, usable_w * 0.08, usable_w * 0.46], rowHeights=[None, sig_gap, None])
        t_sig.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ]))
        story.append(t_sig)
        story.append(Spacer(1, 6))
        story.append(Paragraph(
            f"Alcaldía de Santiago de Cali | Secretaría de Movilidad — Recorrido Conjunto de Verificación SSI (Lote 2) con ENRUTA  |  Hoja {idx_pg+1} de 55",
            s_foot,
        ))

        if idx_pg < len(m55_list) - 1:
            story.append(PageBreak())

    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    doc.build(story)

    info = subprocess.check_output(["pdfinfo", OUT_PATH], text=True)
    pages = int([l for l in info.splitlines() if l.startswith("Pages:")][0].split(":")[1].strip())
    sz_kb = os.path.getsize(OUT_PATH) / 1024
    print(f"✓ PDF GENERADO: {OUT_PATH} ({sz_kb:.1f} KB) | Páginas exactas: {pages} (esperadas: 55)")
    assert pages == 55, f"¡ATENCIÓN! Se generaron {pages} páginas en vez de 55!"

    # Subir o actualizar in-place en Google Drive (Carpeta 'Actas')
    creds = Credentials.from_authorized_user_file(TOKEN_PATH)
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
    drive = build("drive", "v3", credentials=creds)

    q = f"'{ACTAS_FOLDER_ID}' in parents and name = '{FILE_NAME}' and trashed = false"
    existing = drive.files().list(q=q, fields="files(id,name)").execute().get("files", [])
    media = MediaFileUpload(OUT_PATH, mimetype="application/pdf", resumable=True)
    if existing:
        up = drive.files().update(fileId=existing[0]["id"], media_body=media, fields="id,name,webViewLink").execute()
        print("✓ ACTUALIZADO EN DRIVE (Actas):", up)
    else:
        up = drive.files().create(body={"name": FILE_NAME, "parents": [ACTAS_FOLDER_ID]}, media_body=media, fields="id,name,webViewLink").execute()
        print("✓ CREADO EN DRIVE (Actas):", up)


if __name__ == "__main__":
    main()
