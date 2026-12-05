#!/usr/bin/env python3
"""
Genera el paquete imprimible (EXACTAMENTE 10 PÁGINAS — 1 página por intersección, tamaño Carta)
de las Planillas de Re-Verificación en Campo para las 10 intersecciones NO FUNCIONALES /
No Aceptadas del Lote 2 (#01, #06, #07, #19, #24, #26, #34, #37, #38 y #51).

Formato institucional idéntico a las Planillas de Verificación en Campo de la Alcaldía de
Santiago de Cali | Secretaría de Movilidad, enriquecido con:
  - Casillas de Dictamen de Re-verificación ([ ] ACEPTADA / [ ] NO ACEPTADA)
  - Banda de Antecedente Visita 1 / Motivo de No Aceptación
  - Tabla completa de insumos CCD con seriales en rojo, formato '___ / N' y guía de pendientes
  - Líneas amplias para observaciones manuscritas y bloque oficial de 4 firmas.

Sube el PDF a Google Drive (carpeta 'Actas' 1FHgNwNYF0B-hGRWN-hDyJ7ssefPNhM3B).
"""
import json
import os
import sqlite3
import subprocess
import sys
from collections import Counter, OrderedDict

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch, mm
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

sys.path.insert(0, "/root/hermes-agent")
import generar_excel_no_funcionales_ccd as gen

DB_PATH = "/root/hermes-agent/inventario_ssi.db"
M55_PATH = "/root/hermes-agent/master_55_intersecciones.json"
TOKEN_PATH = "/root/.hermes/google_token.json"
ACTAS_FOLDER_ID = "1FHgNwNYF0B-hGRWN-hDyJ7ssefPNhM3B"
FILE_NAME = "PLANILLAS_REVERIFICACION_10_INTERSECCIONES_NO_FUNCIONALES_SSI_2026.pdf"
OUT_PATH = f"/root/hermes-agent/entregables_binarios/{FILE_NAME}"

TARGET_IDS = [1, 6, 7, 19, 24, 26, 34, 37, 38, 51]

CORREDOR_BY_ITEM = {
    1:  "CORREDOR 1: CALLE 16 (SUR)",
    6:  "CORREDOR 1: CALLE 16 (SUR)",
    7:  "CORREDOR 1: CALLE 16 (SUR)",
    19: "CORREDOR 2: CALLE 13 (PASOANCHO)",
    24: "CORREDOR 2: CALLE 13 (PASOANCHO)",
    26: "CORREDOR 2: CALLE 13 (PASOANCHO)",
    34: "CORREDOR 2: CALLE 13 (PASOANCHO)",
    37: "CORREDOR 3: CALLE 14",
    38: "CORREDOR 3: CALLE 14",
    51: "CORREDOR 6: TRANSVERSAL 25 Y CARRERA 23",
}

ANTECEDENTE_VISITA1 = {
    1:  "Visita 1 (Acta 086): Cruce APAGADO. Faltante físico: 1 Semáforo Peatonal S3 + 1 Poste T1 troncocónico (solo anclaje en piso). Verificar energización, operación integral y reposición de faltantes.",
    6:  "Visita 1 (Acta 086): Excluida por NO FUNCIONALIDAD — en falla por fuente de poder dañada. Base CCD: 2 S3 y 1 S1 no funcionales. Verificar encendido, estabilidad eléctrica, inventario físico y operación.",
    7:  "Visita 1 (Acta 086): Excluida por NO FUNCIONALIDAD — cruce APAGADO. Base CCD: 5 S1, 3 S3 y 2 S4 no funcionales (LEDs apagados/intermitentes). Verificar energización, inventario físico y módulos ópticos.",
    19: "Visita 1 (Acta 095): En falla / INTERMITENCIA (cruce satélite de C13 K98). Base CCD: 3 S1 no funcionales (rojo/verde apagado e intermitente). Verificar normalización de fases y módulos S1.",
    24: "Visita 1 (Acta 095): APAGADA por cajas de paso vandalizadas, corte de cables y desenergización. Base CCD: 5 S1, 4 S3 y 1 S4 no funcionales. Verificar reconstrucción de acometida, cajas y encendido.",
    26: "Visita 1 (Acta 095): Modalidad DUAL — apagada/en intermitencia con regulación manual; operando con equipo SM y mobiliario SSI sin funcionar. Verificar puesta en servicio y transición operativa.",
    34: "Visita 1 (Acta 3): Modalidad DUAL — APAGADA, pedestal demolido y sin gabinete/controlador SSI (UT argumenta hurto); excluida de recepción. Verificar reposición de pedestal, gabinete, controlador y operación.",
    37: "Visita 1 (Acta 4): Operando con SSI pero NO ACEPTADA — 4 módulos ópticos rojos de S1 fuera de servicio por falta de mantenimiento (CCD: 2 S1 y 3 S3 no func.). Verificar cambio/reparación de módulos LED.",
    38: "Visita 1 (Acta 4): Operando con SSI pero NO ACEPTADA — falta 1 semáforo S4 (0/1), 1 módulo rojo y 5 módulos verdes de S3 sin prender (CCD: 5 S1, 6 S3, 1 S4 no func.). Verificar reposición de S4 y LEDs.",
    51: "Visita 1 (Acta 3): Operando pero NO ACEPTADA — falta 1 semáforo S1 por accidente de tránsito (10/11), módulos tenues y 1 Pigtail sin conector (CCD: 2 S1 y 2 S3 no func.). Verificar reposición S1 y mantenimiento.",
}

# Notas breves preimpresas por (item_54, item_contractual) para guiar verificación puntual en sitio
HINT_BY_ITEM = {
    (1,  "4.1.4.10"): "Visita 1: faltaba 1 S3 (+ Poste T1)",
    (6,  "4.1.4.8"):  "CCD: 1 S1 no func.",
    (6,  "4.1.4.10"): "CCD: 2 S3 no func.",
    (7,  "4.1.4.8"):  "CCD: 5 S1 no func.",
    (7,  "4.1.4.10"): "CCD: 3 S3 no func.",
    (7,  "4.1.4.11"): "CCD: 2 S4 no func.",
    (19, "4.1.4.8"):  "CCD: 3 S1 no func.",
    (24, "4.1.4.8"):  "CCD: 5 S1 no func.",
    (24, "4.1.4.10"): "CCD: 4 S3 no func.",
    (24, "4.1.4.11"): "CCD: 1 S4 no func.",
    (37, "4.1.4.8"):  "Visita 1: 4 rojos S1 sin encender",
    (37, "4.1.4.10"): "CCD: 3 S3 no func.",
    (38, "4.1.4.8"):  "CCD: 5 S1 no func.",
    (38, "4.1.4.10"): "Visita 1: 5 verdes S3 sin prender",
    (38, "4.1.4.11"): "Visita 1: faltaba 1 S4 (0/1)",
    (51, "4.1.4.8"):  "Visita 1: faltaba 1 S1 (accidente)",
    (51, "4.1.4.10"): "CCD: 2 S3 no func.",
    (51, "4.1.7.2"):  "CCD: faltaba conector principal",
}

# Orden lógico de presentación de ítems (igual a las planillas originales: gabinete -> FLIR -> semáforos -> ITS -> fibra -> postes)
ITEM_SORT_KEY = {
    "4.1.3.1": 1, "4.1.3.2": 2, "4.1.3.3": 3, "4.1.3.4": 4, "4.1.3.5": 5,
    "4.1.3.6": 6, "4.1.7.1": 7, "4.1.5.2": 8,
    "4.1.4.14": 9, "4.1.4.8": 10, "4.1.4.9": 11, "4.1.4.10": 12, "4.1.4.11": 13,
    "4.1.4.16": 14, "4.1.4.15": 15, "4.1.6.3": 16, "4.1.6.4": 17,
    "4.1.7.3": 18, "4.1.7.2": 19,
    "4.1.4.2": 20, "4.1.4.1": 21, "4.1.4.4": 22, "4.1.4.5": 23, "4.1.4.6": 24, "4.1.4.7": 25,
    "4.1.4.22": 26, "4.1.4.23": 27, "4.1.4.24": 28, "4.1.4.25": 29,
}


def get_clean_serial(r):
    alt = str(r["digite_serial_si_es_el_caso"] or "").strip()
    pri = str(r["serial_del_insumo"] or "").strip()
    if alt and alt.lower() not in ("aplica", "no aplica", "sin serial", "n/a", "none"):
        return alt
    if pri and pri.lower() not in ("aplica", "no aplica", "sin serial", "n/a", "none"):
        return pri
    return "SIN SERIAL"


def build_inventory_rows(cur, ubic, item_54):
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

        # Equipos con serial real -> fila individual; sin serial -> agrupados por (item, desc, mm_str)
        if sn != "SIN SERIAL":
            key = ("SN", it, desc, mm_str, sn, r["rowid"])
        else:
            key = ("BULK", it, desc, mm_str, "SIN SERIAL")

        if key not in grouped:
            grouped[key] = {"it": it, "desc": desc, "mm": mm_str, "sn": sn, "cnt": 0}
        grouped[key]["cnt"] += 1

    items = list(grouped.values())
    items.sort(key=lambda x: (ITEM_SORT_KEY.get(x["it"], 99), x["it"], x["sn"]))

    # Asignar sugerencia de verificación (hint) solo en la primera fila de cada tipo de ítem
    seen_hint = set()
    for row in items:
        it = row["it"]
        if it == "4.1.5.2":
            row["hint"] = "Verificar presencia / estado"
        elif (item_54, it) in HINT_BY_ITEM and it not in seen_hint:
            row["hint"] = HINT_BY_ITEM[(item_54, it)]
            seen_hint.add(it)
        else:
            row["hint"] = ""
    return items, len(raw)


def main():
    with open(M55_PATH, "r", encoding="utf-8") as f:
        m55 = {loc["item"]: loc for loc in json.load(f)}

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    # Colores institucionales exactos de las planillas Alcaldía de Cali
    NAVY = colors.HexColor("#184C78")
    TEAL = colors.HexColor("#0F6A9A")
    RED = colors.HexColor("#C0392B")
    BORDER = colors.HexColor("#8CAEC4")
    LIGHT_BG = colors.HexColor("#F2F7FA")
    AMBER_BG = colors.HexColor("#FFF7E6")
    AMBER_BD = colors.HexColor("#D4A017")
    DARK_TXT = colors.HexColor("#1A1A1A")
    MUTED_TXT = colors.HexColor("#555555")

    # Estilos tipográficos
    s_inst = ParagraphStyle("inst", fontName="Helvetica-Bold", fontSize=8.5, leading=10, alignment=1, textColor=NAVY)
    s_main = ParagraphStyle("main", fontName="Helvetica-Bold", fontSize=10.4, leading=12.5, alignment=1, textColor=TEAL)
    s_sub  = ParagraphStyle("sub",  fontName="Helvetica-Bold", fontSize=8.5, leading=10.5, alignment=1, textColor=RED)
    s_meta = ParagraphStyle("meta", fontName="Helvetica", fontSize=7.4, leading=9.4, textColor=DARK_TXT)
    s_ant  = ParagraphStyle("ant",  fontName="Helvetica", fontSize=7.3, leading=9.3, textColor=DARK_TXT)
    s_th   = ParagraphStyle("th",   fontName="Helvetica-Bold", fontSize=7.2, leading=8.4, alignment=1, textColor=colors.white)
    s_td   = ParagraphStyle("td",   fontName="Helvetica", fontSize=7.0, leading=8.2, textColor=DARK_TXT)
    s_td_c = ParagraphStyle("tdc",  fontName="Helvetica", fontSize=7.0, leading=8.2, alignment=1, textColor=DARK_TXT)
    s_sn_r = ParagraphStyle("snr",  fontName="Helvetica-Bold", fontSize=7.0, leading=8.2, alignment=1, textColor=RED)
    s_hint = ParagraphStyle("hint", fontName="Helvetica-Oblique", fontSize=6.6, leading=7.8, textColor=MUTED_TXT)
    s_obs  = ParagraphStyle("obs",  fontName="Helvetica-Bold", fontSize=7.3, leading=9.0, textColor=NAVY)
    s_sig_b = ParagraphStyle("sigb", fontName="Helvetica-Bold", fontSize=7.2, leading=9.0, textColor=TEAL)
    s_sig   = ParagraphStyle("sig",  fontName="Helvetica", fontSize=7.0, leading=10.0, textColor=DARK_TXT)
    s_foot  = ParagraphStyle("foot", fontName="Helvetica-Oblique", fontSize=6.5, leading=8.0, alignment=1, textColor=MUTED_TXT)

    doc = SimpleDocTemplate(
        OUT_PATH,
        pagesize=letter,
        leftMargin=12 * mm,
        rightMargin=12 * mm,
        topMargin=10 * mm,
        bottomMargin=10 * mm,
        title="Planillas de Re-Verificación en Campo — 10 Intersecciones No Funcionales SSI Lote 2",
    )
    usable_w = letter[0] - 24 * mm  # ~544 pt

    story = []

    for idx_pg, it54 in enumerate(TARGET_IDS):
        loc = m55[it54]
        ubic = loc["ubicacion_db"]
        ubic_disp = ubic.replace("CALLEL ", "CALLE ").strip()
        codigo = loc["interseccion"].replace("  ", " ").strip()
        mod_54 = loc.get("equipos_5_4", "SSI")
        corredor = CORREDOR_BY_ITEM[it54]
        antecedente = ANTECEDENTE_VISITA1[it54]

        inv_rows, tot_ccd = build_inventory_rows(cur, ubic, it54)

        # 1. Encabezado oficial
        story.append(Paragraph("ALCALDÍA DE SANTIAGO DE CALI | SECRETARÍA DE MOVILIDAD", s_inst))
        story.append(Paragraph("PLANILLA DE RE-VERIFICACIÓN EN CAMPO — SISTEMA DE SEMAFORIZACIÓN INTELIGENTE (SSI)", s_main))
        story.append(Paragraph(f"{corredor}  •  FICHA DE RE-VERIFICACIÓN TÉCNICA #{it54:02d}", s_sub))
        story.append(Spacer(1, 3.5))

        # 2. Cuadro de metadatos (3 columnas)
        meta_data = [
            [
                Paragraph(f"<b>Intersección:</b> {ubic_disp}<br/><b>Código Cronograma:</b> {codigo}<br/><b>Modalidad Tabla 5.4:</b> {mod_54}", s_meta),
                Paragraph("<b>Fecha Re-verif.:</b> ____ / ____ / 2026<br/><b>Hora Inicio:</b> ________  <b>Final:</b> ________<br/><b>Re-verificación Física y Operativa en Vía</b>", s_meta),
                Paragraph(f"<b>Insumos Contabilizados CCD:</b> {tot_ccd} UND<br/><b>Estado:</b> [ ] Operativo  [ ] Apagado  [ ] Falla<br/><b>Dictamen:</b> [ ] ACEPTADA   [ ] NO ACEPTADA", s_meta),
            ],
            [
                Paragraph("<b>Cuadrilla Técnica / Asistentes:</b> ____________________________________________", s_meta),
                "",
                Paragraph("<b>Acta de Origen:</b> " + loc.get("acta", ""), s_meta),
            ],
        ]
        t_meta = Table(meta_data, colWidths=[usable_w * 0.36, usable_w * 0.29, usable_w * 0.35])
        t_meta.setStyle(TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
            ("SPAN", (0, 1), (1, 1)),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 2.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
            ("BACKGROUND", (0, 0), (-1, 0), LIGHT_BG),
        ]))
        story.append(t_meta)
        story.append(Spacer(1, 3))

        # 3. Banda de Antecedente Visita 1 (qué causó la no aceptación)
        t_ant = Table([[Paragraph(f"<b>ANTECEDENTE VISITA 1 (MOTIVO DE RE-VERIFICACIÓN):</b> {antecedente}", s_ant)]], colWidths=[usable_w])
        t_ant.setStyle(TableStyle([
            ("BOX", (0, 0), (-1, -1), 0.7, AMBER_BD),
            ("BACKGROUND", (0, 0), (-1, -1), AMBER_BG),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 2.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
        ]))
        story.append(t_ant)
        story.append(Spacer(1, 3.5))

        # 4. Tabla de inventario con altura adaptable para garantizar SIEMPRE 1 página exacta
        n_rows = len(inv_rows)
        # Compactar ligeramente el padding solo si el cruce tiene >= 17 filas (ej. #24 y #38)
        v_pad = 1.6 if n_rows >= 17 else (2.2 if n_rows >= 13 else 3.0)
        td_fs = 6.7 if n_rows >= 17 else 7.1
        s_td_dyn   = ParagraphStyle("tdd",  parent=s_td,   fontSize=td_fs, leading=td_fs + 1.1)
        s_tdc_dyn  = ParagraphStyle("tdcd", parent=s_td_c, fontSize=td_fs, leading=td_fs + 1.1)
        s_snr_dyn  = ParagraphStyle("snrd", parent=s_sn_r, fontSize=td_fs, leading=td_fs + 1.1)
        s_hint_dyn = ParagraphStyle("hntd", parent=s_hint, fontSize=max(6.2, td_fs - 0.5), leading=td_fs + 0.6)

        tbl_data = [[
            Paragraph("[✓]", s_th),
            Paragraph("Componente / Insumo", s_th),
            Paragraph("Marca / Modelo", s_th),
            Paragraph("Serial CCD", s_th),
            Paragraph("Cant.", s_th),
            Paragraph("Serial en Placa<br/>(Campo)", s_th),
            Paragraph("Verificación de Subsanación / Novedad en Vía", s_th),
        ]]
        for r in inv_rows:
            sn_p = Paragraph(r["sn"], s_snr_dyn if r["sn"] != "SIN SERIAL" else s_tdc_dyn)
            cant_p = Paragraph(f"____ / {r['cnt']}", s_tdc_dyn)
            tbl_data.append([
                Paragraph("[  ]", s_tdc_dyn),
                Paragraph(r["desc"], s_td_dyn),
                Paragraph(r["mm"], s_td_dyn),
                sn_p,
                cant_p,
                Paragraph("", s_tdc_dyn),
                Paragraph(r["hint"], s_hint_dyn),
            ])

        # Suma colWidths = usable_w (~544 pt)
        cw = [
            usable_w * 0.042,  # [✓]
            usable_w * 0.258,  # Componente
            usable_w * 0.140,  # Marca/Modelo
            usable_w * 0.125,  # Serial CCD
            usable_w * 0.075,  # Cant
            usable_w * 0.115,  # Serial Placa
            usable_w * 0.245,  # Observación / Subsanación
        ]
        t_inv = Table(tbl_data, colWidths=cw, repeatRows=1)
        inv_style = [
            ("BACKGROUND", (0, 0), (-1, 0), TEAL),
            ("GRID", (0, 0), (-1, -1), 0.45, BORDER),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 3),
            ("RIGHTPADDING", (0, 0), (-1, -1), 3),
            ("TOPPADDING", (0, 0), (-1, 0), 3),
            ("BOTTOMPADDING", (0, 0), (-1, 0), 3),
            ("TOPPADDING", (0, 1), (-1, -1), v_pad),
            ("BOTTOMPADDING", (0, 1), (-1, -1), v_pad),
        ]
        for r_i in range(2, len(tbl_data), 2):
            inv_style.append(("BACKGROUND", (0, r_i), (-1, r_i), colors.HexColor("#F8FBFC")))
        t_inv.setStyle(TableStyle(inv_style))
        story.append(t_inv)
        story.append(Spacer(1, 5))

        # 5. Líneas manuscritas de observaciones de re-verificación
        story.append(Paragraph("Observaciones de Re-verificación en Campo / Constancia de Subsanación y Pruebas Operativas:", s_obs))
        obs_lines = [[""], [""], [""]] if n_rows < 17 else [[""], [""]]
        row_h_obs = 15 if n_rows < 17 else 13
        t_obs = Table(obs_lines, colWidths=[usable_w], rowHeights=[row_h_obs] * len(obs_lines))
        t_obs.setStyle(TableStyle([
            ("LINEBELOW", (0, 0), (-1, -1), 0.55, colors.HexColor("#999999")),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ]))
        story.append(t_obs)
        story.append(Spacer(1, 14 if n_rows < 17 else 9))

        # 6. Bloque oficial de 4 firmas (idéntico al formato de campo)
        def sig_cell(role_title):
            return Paragraph(
                "____________________________________________<br/>"
                f"<b>{role_title}</b><br/>"
                "Nombre: ____________________________________<br/>"
                "C.C.: ______________________________________",
                s_sig,
            )

        sig_gap = 18 if n_rows < 17 else 12
        sig_data = [
            [sig_cell("Firma Contratista UT-SCC-SITS-2023"), "", sig_cell("Contratista Secretaría de Movilidad — Cali")],
            ["", "", ""],
            [sig_cell("Firma Contratista UT-SCC-SITS-2023"), "", sig_cell("Contratista Secretaría de Movilidad — Cali")],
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
        story.append(Spacer(1, 5))
        story.append(Paragraph(
            f"Contrato No. 4152.010.26.1.003.2023 (Lote 2)  |  Oficio No. 202641520200032371  |  Re-verificación Provisional bajo Reserva Legal (Rad. 76001-23-33-000-2025-00858-00)  |  Hoja {idx_pg+1} de 10",
            s_foot,
        ))

        if idx_pg < len(TARGET_IDS) - 1:
            story.append(PageBreak())

    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    doc.build(story)

    info = subprocess.check_output(["pdfinfo", OUT_PATH], text=True)
    pages = int([l for l in info.splitlines() if l.startswith("Pages:")][0].split(":")[1].strip())
    sz_kb = os.path.getsize(OUT_PATH) / 1024
    print(f"✓ PDF GENERADO: {OUT_PATH} ({sz_kb:.1f} KB) | Páginas exactas: {pages} (esperadas: 10)")
    assert pages == 10, f"¡ATENCIÓN! Se generaron {pages} páginas en vez de 10!"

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
