#!/usr/bin/env python3
"""
Genera la Nota Técnica de Conciliación de Cifras en Bodega — Proyecto SSI (Lote 2)
en formato Word (.docx) institucional (Alcaldía de Santiago de Cali | Secretaría de Movilidad),
explicando al detalle el cuadre entre CCD (1.095), O.T. Innovación Yumbo (1.146 / 990),
corte infografía 11-Nov (1.175) y Acta 178 San Pedro / I.E. La Merced (1.195 / 1.221).
Sube o actualiza el archivo en Google Drive (carpeta raíz '8. SSI - 2026').
"""
import os
import docx
from docx.shared import Inches, Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

TOKEN_PATH = "/root/.hermes/google_token.json"
SSI_FOLDER_ID = "1GCDNpc0WlA-FBa8C4WKMnv9A6AJpVcSf"
FILE_NAME = "Nota_Tecnica_Conciliacion_Cifras_Bodega_SSI_Lote2_2026.docx"
OUT_PATH = f"/root/hermes-agent/entregables_binarios/{FILE_NAME}"

NAVY = RGBColor(0x18, 0x4C, 0x78)
TEAL = RGBColor(0x0F, 0x6A, 0x9A)
RED = RGBColor(0xB0, 0x2A, 0x1E)
DARK = RGBColor(0x1E, 0x1E, 0x1E)
MUTED = RGBColor(0x55, 0x55, 0x55)

HEX_NAVY = "184C78"
HEX_TEAL = "0F6A9A"
HEX_LIGHT = "EDF4F8"
HEX_ZEBRA = "F7FAFC"
HEX_AMBER_BG = "FFF8E7"
HEX_AMBER_BD = "D4A017"
HEX_BORDER = "B8C9D6"


def set_cell_shading(cell, color_hex):
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{color_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_cell_margins(cell, top=60, bottom=60, left=100, right=100):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_table_borders(table, border_color=HEX_BORDER):
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="6" w:space="0" w:color="{border_color}"/>'
        f'<w:bottom w:val="single" w:sz="8" w:space="0" w:color="{HEX_NAVY}"/>'
        f'<w:left w:val="single" w:sz="4" w:space="0" w:color="{border_color}"/>'
        f'<w:right w:val="single" w:sz="4" w:space="0" w:color="{border_color}"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{border_color}"/>'
        f'<w:insideV w:val="single" w:sz="4" w:space="0" w:color="{border_color}"/>'
        f'</w:tblBorders>'
    )
    tblPr.append(borders)


def add_heading_bar(doc, num_text, title_text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(5)
    p.paragraph_format.keep_with_next = True
    pPr = p._p.get_or_add_pPr()
    pBdr = parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="12" w:space="3" w:color="{HEX_TEAL}"/></w:pBdr>')
    pPr.append(pBdr)
    r1 = p.add_run(f"{num_text}  ")
    r1.bold = True
    r1.font.name = "Calibri"
    r1.font.size = Pt(12)
    r1.font.color.rgb = TEAL
    r2 = p.add_run(title_text)
    r2.bold = True
    r2.font.name = "Calibri"
    r2.font.size = Pt(12)
    r2.font.color.rgb = NAVY
    return p


def add_body(doc, text, bold_prefix=None, space_after=5, justify=True):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY if justify else WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.15
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.bold = True
        rb.font.name = "Calibri"
        rb.font.size = Pt(10)
        rb.font.color.rgb = DARK
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(10)
    r.font.color.rgb = DARK
    return p


def add_bullet(doc, bold_prefix, text):
    p = doc.add_paragraph(style="List Bullet")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.12
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.bold = True
        rb.font.name = "Calibri"
        rb.font.size = Pt(9.8)
        rb.font.color.rgb = DARK
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(9.8)
    r.font.color.rgb = DARK
    return p


def add_callout_box(doc, title, lines, bg_hex=HEX_LIGHT, bd_hex=HEX_TEAL, title_rgb=NAVY):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    cell = tbl.cell(0, 0)
    cell.width = Inches(6.7)
    set_cell_shading(cell, bg_hex)
    set_cell_margins(cell, top=90, bottom=90, left=140, right=140)
    tcPr = cell._tc.get_or_add_tcPr()
    borders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="6" w:space="0" w:color="{bd_hex}"/>'
        f'<w:bottom w:val="single" w:sz="6" w:space="0" w:color="{bd_hex}"/>'
        f'<w:left w:val="single" w:sz="24" w:space="0" w:color="{bd_hex}"/>'
        f'<w:right w:val="single" w:sz="6" w:space="0" w:color="{bd_hex}"/>'
        f'</w:tcBorders>'
    )
    tcPr.append(borders)
    p0 = cell.paragraphs[0]
    p0.paragraph_format.space_before = Pt(0)
    p0.paragraph_format.space_after = Pt(4)
    rt = p0.add_run(title)
    rt.bold = True
    rt.font.name = "Calibri"
    rt.font.size = Pt(10)
    rt.font.color.rgb = title_rgb
    for idx, ln in enumerate(lines):
        p = cell.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(2 if idx < len(lines) - 1 else 0)
        p.paragraph_format.line_spacing = 1.12
        if isinstance(ln, tuple):
            r1 = p.add_run(ln[0])
            r1.bold = True
            r1.font.name = "Calibri"
            r1.font.size = Pt(9.5)
            r1.font.color.rgb = DARK
            r2 = p.add_run(ln[1])
            r2.font.name = "Calibri"
            r2.font.size = Pt(9.5)
            r2.font.color.rgb = DARK
        else:
            r = p.add_run(ln)
            r.font.name = "Calibri"
            r.font.size = Pt(9.5)
            r.font.color.rgb = DARK
    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)


def add_styled_table(doc, headers, rows, col_widths, alignments=None, bold_last_row=False):
    tbl = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    set_table_borders(tbl)

    # Repeat header across pages
    trPr = tbl.rows[0]._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))

    for c_idx, h in enumerate(headers):
        cell = tbl.cell(0, c_idx)
        cell.width = Inches(col_widths[c_idx])
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_shading(cell, HEX_NAVY)
        set_cell_margins(cell, top=70, bottom=70, left=80, right=80)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(h)
        r.bold = True
        r.font.name = "Calibri"
        r.font.size = Pt(9)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    for r_idx, row_data in enumerate(rows):
        is_last = bold_last_row and (r_idx == len(rows) - 1)
        tr = tbl.rows[r_idx + 1]
        tr._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        bg = HEX_LIGHT if is_last else (HEX_ZEBRA if r_idx % 2 == 1 else "FFFFFF")
        for c_idx, val in enumerate(row_data):
            cell = tbl.cell(r_idx + 1, c_idx)
            cell.width = Inches(col_widths[c_idx])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_shading(cell, bg)
            set_cell_margins(cell, top=55, bottom=55, left=80, right=80)
            p = cell.paragraphs[0]
            align = alignments[c_idx] if alignments else WD_ALIGN_PARAGRAPH.LEFT
            p.alignment = align
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.08
            r = p.add_run(str(val))
            r.bold = is_last or (c_idx == 0 and len(headers) <= 4 and not bold_last_row)
            r.font.name = "Calibri"
            r.font.size = Pt(8.8)
            r.font.color.rgb = NAVY if is_last else DARK

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)
    return tbl


def main():
    doc = docx.Document()

    # Configuración de página tamaño Carta con márgenes ejecutivos
    for section in doc.sections:
        section.page_width = Inches(8.5)
        section.page_height = Inches(11.0)
        section.top_margin = Cm(1.8)
        section.bottom_margin = Cm(1.8)
        section.left_margin = Cm(2.0)
        section.right_margin = Cm(2.0)

        # Pie de página institucional con numeración
        footer = section.footer
        fp = footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        fr = fp.add_run(
            "Alcaldía de Santiago de Cali | Secretaría de Movilidad — Conciliación de Inventario en Bodega SSI (Lote 2) | Contrato No. 4152.010.26.1.003.2023"
        )
        fr.font.name = "Calibri"
        fr.font.size = Pt(8)
        fr.font.italic = True
        fr.font.color.rgb = MUTED

    # Encabezado institucional
    p_inst = doc.add_paragraph()
    p_inst.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_inst.paragraph_format.space_before = Pt(0)
    p_inst.paragraph_format.space_after = Pt(2)
    r_inst = p_inst.add_run("ALCALDÍA DE SANTIAGO DE CALI | SECRETARÍA DE MOVILIDAD")
    r_inst.bold = True
    r_inst.font.name = "Calibri"
    r_inst.font.size = Pt(10)
    r_inst.font.color.rgb = NAVY

    p_tit = doc.add_paragraph()
    p_tit.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_tit.paragraph_format.space_before = Pt(0)
    p_tit.paragraph_format.space_after = Pt(3)
    r_tit = p_tit.add_run("NOTA TÉCNICA DE CONCILIACIÓN DE INVENTARIO EN BODEGA — PROYECTO SSI (LOTE 2)")
    r_tit.bold = True
    r_tit.font.name = "Calibri"
    r_tit.font.size = Pt(13.5)
    r_tit.font.color.rgb = TEAL

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_before = Pt(0)
    p_sub.paragraph_format.space_after = Pt(10)
    r_sub = p_sub.add_run(
        "Cruce y explicación detallada de las diferencias entre el censo base de la Corporación Colombia Digital (1.095), "
        "las Órdenes de Trabajo de ID Innovación Documental en ACOPI – Yumbo (1.146 / 990), el corte del 11 de noviembre (1.175) "
        "y el Acta No. 4152.010.14.12.178 (San Pedro e I.E. La Merced)"
    )
    r_sub.italic = True
    r_sub.font.name = "Calibri"
    r_sub.font.size = Pt(9.5)
    r_sub.font.color.rgb = MUTED

    # Cuadro de metadatos
    meta_rows = [
        ["Fecha de elaboración:", "02 de diciembre de 2026", "Contrato objeto de análisis:", "4152.010.26.1.003.2023 (Lote 2 — UT SCC-SITS 2023)"],
        ["Oficio de requerimiento:", "202641520200029021 (09/09/2026)", "Condición jurídica:", "Custodia provisional sin recibo a satisfacción (Rad. 2025-00858-00)"],
    ]
    tbl_m = doc.add_table(rows=2, cols=4)
    tbl_m.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl_m.autofit = False
    set_table_borders(tbl_m)
    m_widths = [1.45, 1.85, 1.55, 1.85]
    for ri, mr in enumerate(meta_rows):
        for ci, mv in enumerate(mr):
            c = tbl_m.cell(ri, ci)
            c.width = Inches(m_widths[ci])
            set_cell_shading(c, HEX_LIGHT if ci in (0, 2) else "FFFFFF")
            set_cell_margins(c, top=50, bottom=50, left=70, right=70)
            p = c.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(mv)
            r.bold = ci in (0, 2)
            r.font.name = "Calibri"
            r.font.size = Pt(8.6)
            r.font.color.rgb = NAVY if ci in (0, 2) else DARK
    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(4)

    # =========================================================================
    # SECCIÓN 1: RESUMEN EJECUTIVO
    # =========================================================================
    add_heading_bar(doc, "1.", "RESUMEN EJECUTIVO — POR QUÉ EXISTEN CIFRAS DISTINTAS")
    add_body(
        doc,
        "Las diferencias aparentes entre los totales de bienes en bodega del Proyecto de Semaforización Inteligente "
        "(SSI — Lote 2) no corresponden a un único error de suma, sino a la comparación directa entre fuentes con "
        "criterios de conteo distintos: (i) el inventario base elaborado por la Corporación Colombia Digital (CCD), "
        "que cuenta únicamente ítems contractuales; (ii) las cuatro Órdenes de Trabajo de ID Innovación Documental S.A.S. "
        "en ACOPI – Yumbo, que contabilizaron bultos y accesorios sueltos adicionales; (iii) el corte proyectado al 11 de "
        "noviembre de 2026 (1.175 unidades); y (iv) el Acta No. 4152.010.14.12.178, donde se recibieron postes tipo T2 "
        "desarmados en dos ubicaciones distintas (ménsulas en San Pedro y mástiles en la Institución Educativa La Merced)."
    )

    add_styled_table(
        doc,
        ["Cifra", "Fuente / Corte Documental", "Qué incluye exactamente", "Relación frente a CCD (1.095)"],
        [
            ["1.095", "Inventario base CCD (BODEGA-CALI)", "1.094 ítems en estado 'No instalado' + 1 controlador 16g 'Incompleto' censados en bodega del contratista.", "Línea base oficial de referencia (100 %)."],
            ["990", "Bienes contractuales trasladados a Yumbo", "Solo los ítems contractuales comparables contra CCD dentro de las 4 O.T. (006577, 006579, 006580 y 006582).", "-105 ítems CCD (35 postes trasladados luego en Acta 178 + 70 ítems pendientes/faltantes)."],
            ["1.146", "Total bruto en Bodega ACOPI – Yumbo", "990 bienes contractuales CCD + 156 accesorios y componentes sueltos no-CCD recibidos en las 4 O.T.", "+51 sobre CCD por mezcla de +156 accesorios no-CCD y -105 ítems CCD ausentes."],
            ["1.175", "Infografía corte 11 de noviembre de 2026", "1.146 unidades brutas de Yumbo + 29 postes T2 proyectados como pendientes (26 T2 + 3 troncocónicos T2).", "Corte intermedio anterior al Acta 178; no incluía 21 T1, 1 T1X ni 1 T4."],
            ["1.195", "Yumbo (1.146) + Postes completos Acta 178", "1.146 de Yumbo + 49 postes completos del Acta 178 (21 T1 + 1 T1X + 26 T2 completos + 1 T4, sin duplicar ménsulas).", "+100 sobre CCD (+156 accesorios Yumbo + 14 postes netos Acta 178 - 70 faltantes CCD)."],
            ["1.221", "Suma bruta de piezas (ALERTA DOBLE CONTEO)", "1.146 de Yumbo + 75 piezas del Acta 178 contando las 26 ménsulas de San Pedro aparte de los 26 mástiles de La Merced.", "NO USAR como total de bienes: duplica los 26 postes T2 al sumar brazo y mástil por separado."],
        ],
        [0.65, 1.75, 2.30, 2.00],
        [WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT],
    )

    add_callout_box(
        doc,
        "FÓRMULA EXACTA DE CONCILIACIÓN CONTRA EL INVENTARIO BASE CCD (1.095 UNIDADES)",
        [
            ("Paso 1 (Depuración de Bodega Yumbo):  ", "1.146 (total bruto 4 O.T. Innovación)  −  156 (accesorios/componentes no-CCD)  =  990 bienes contractuales CCD."),
            ("Paso 2 (Cierre exacto con CCD):  ", "990 (en Yumbo)  +  35 (postes censados por CCD)  +  70 (faltantes CCD: 60 semáforos, 4 FLIR, 3 PTZ, 1 ANPR, 1 gabinete, 1 fibra)  =  1.095."),
            ("Paso 3 (Excedente neto en Acta 178):  ", "En postes, el Acta 178 suma 49 postes completos frente a los 35 de CCD (+16 postes T2 y +1 T1X; faltando discriminar 3 T2 troncocónicos de 6,5 m)."),
        ],
    )

    # =========================================================================
    # SECCIÓN 2: INVENTARIO BASE CCD (1.095)
    # =========================================================================
    add_heading_bar(doc, "2.", "INVENTARIO BASE ELABORADO POR LA CORPORACIÓN COLOMBIA DIGITAL (CCD)")
    add_body(
        doc,
        "De los 3.917 registros totales del diagnóstico técnico elaborado por la Corporación Colombia Digital (tercero "
        "que levantó el inventario base), 1.718 figuran con ubicación del insumo 'Almacenado'. Sin embargo, al discriminar "
        "por sede física se verifica que únicamente 1.095 corresponden a la bodega del contratista (BODEGA-CALI, Calle 44 # 11-68), "
        "mientras que 622 reposan almacenados en instalaciones de la Secretaría de Movilidad (principalmente 599 Jacks RJ-45 Cat. 6A "
        "y equipamiento de centro de control/oficina) y 1 figura asociado a Calle 14 con Carrera 66."
    )

    add_styled_table(
        doc,
        ["Categoría", "Ítem", "Descripción del insumo (CCD)", "Cant. CCD", "Observaciones relevantes en base CCD"],
        [
            ["Semáforos y accesorios (759)", "4.1.4.8", "Semáforos S1 - 200 mm (Reflex Od4162)", "252", "No instalado (varios sin cable especificado)."],
            ["", "4.1.4.10", "Semáforos S3 - 200 mm (Reflex Od4162)", "249", "No instalado (varios sin cable especificado)."],
            ["", "4.1.4.12", "Mascarillas - 200 mm", "179", "No instalado."],
            ["", "4.1.4.11", "Semáforos S4 - 200 mm (Reflex Od4162)", "38", "No instalado."],
            ["", "4.1.4.9", "Semáforos S1 - 300 mm (Reflex Od4162)", "20", "No instalado."],
            ["", "4.1.4.16", "Actuador peatonal (Ptb20v12)", "20", "No instalado."],
            ["", "4.1.4.14", "Semáforo de advertencia", "1", "No instalado."],
            ["Comunicaciones y fibra (168)", "4.1.7.2", "Pigtails (Teralan 33000647)", "153", "No instalado."],
            ["", "4.1.7.1", "Transceiver (Mikrotik S35lc20d)", "14", "No instalado."],
            ["", "4.1.7.4", "Fibra óptica (Furukawa At3beh2yt)", "1", "1 registro = carrete con 4.180 m restantes de 6.000 m."],
            ["Cámaras FLIR e ITS (122)", "4.1.5.2", "Cámaras de monitoreo FLIR (AI690)", "66", "No instalado."],
            ["", "4.1.6.5", "ITS PTZ (Vivotek Sd9368ehl)", "25", "Encienden, sin visualización por falta de software."],
            ["", "4.1.6.4", "ITS ANPR (Vivotek Ip9165lpcv2)", "21", "No instalado."],
            ["", "4.1.6.3", "ITS Bluetooth-Wifi (Deepblue V2t)", "10", "No instalado."],
            ["Postes metálicos (35)", "4.1.4.1", "Postes T1, 3.80 m", "21", "Incluye 1 con nota de siniestro vial."],
            ["", "4.1.4.4", "Postes T2, 4.50 m", "4", "3 con observación expresa 'Bodega Lorpintec'."],
            ["", "4.1.4.5", "Postes T2, 5.50 m", "3", "3 con observación expresa 'Bodega Lorpintec'."],
            ["", "4.1.4.6", "Postes T2, 6.50 m", "3", "2 con observación expresa 'Bodega Lorpintec'."],
            ["", "4.1.4.24", "Postes troncocónicos T2, 6.50 m", "3", "No instalado."],
            ["", "4.1.4.26", "Poste metálico Tipo 4", "1", "Almacenado en 6 partes."],
            ["Control y gabinete (11)", "4.1.3.4", "UPS Online 1 kVA (APC Srt1000xla)", "4", "No instalado."],
            ["", "4.1.3.3", "Gabinete en acero inoxidable", "3", "No instalado."],
            ["", "4.1.3.1", "Controlador de tráfico 16 grupos (Cross Rs4s)", "1", "Estado 'Incompleto': fuente dañada por corto eléctrico."],
            ["", "4.1.3.2", "Controlador de tráfico 32 grupos (Cross Rs4s)", "1", "No instalado (SN 4428)."],
            ["", "4.1.3.5", "Switch industrial (Advantech Eki7710e12iae)", "1", "No instalado (SN Kma8516155)."],
            ["", "4.1.3.6", "Wireless LTE - Digi (1003cm07)", "1", "No instalado (SN Ix20100908012363)."],
            ["TOTAL BODEGA-CALI (CCD)", "", "Total de registros en bodega del contratista", "1.095", "1.094 'No instalado' + 1 'Incompleto' (34 con nota siniestro)."],
        ],
        [1.35, 0.60, 2.25, 0.65, 1.85],
        [WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT],
        bold_last_row=True,
    )

    # =========================================================================
    # SECCIÓN 3: ACTAS DE INNOVACIÓN (YUMBO - 1.146)
    # =========================================================================
    add_heading_bar(doc, "3.", "ENTREGAS EN BODEGA ACOPI – YUMBO (ID INNOVACIÓN DOCUMENTAL: 1.146 BRUTAS)")
    add_body(
        doc,
        "En cumplimiento del Oficio No. 202641520200029021 del 9 de septiembre de 2026, entre el 28 de septiembre y el "
        "19 de octubre de 2026 se trasladaron 1.146 unidades documentadas en cuatro (4) Órdenes de Trabajo (formato F-OP-009) "
        "suscritas en el módulo operado por ID Innovación Documental S.A.S. en ACOPI – Yumbo:"
    )

    add_styled_table(
        doc,
        ["Orden de Trabajo", "Fecha", "Unidades", "Principales componentes recibidos según anexo O.T."],
        [
            ["O.T. No. 006577", "28/09/2026", "206", "19 Semáforos S1 200 mm, 179 Semáforos S3 200 mm (33 sin soporte, 3 averiados) y 8 Semáforos S4 bicicleta."],
            ["O.T. No. 006579", "29/09/2026", "241", "1 Controlador 16g, 1 Controlador 32g, 122 S1 200 mm, 20 S4, 62 Cámaras FLIR, 9 WiFi/BT, 19 ANPR y 7 PTZ."],
            ["O.T. No. 006580", "30/09/2026", "520", "2 Gabinetes, 4 UPS + 6 bancos de baterías, 1 Switch, 1 Digi, 63 S1 200 mm, 57 S3 200 mm, 9 S4, 179 Mascarillas, 20 Actuadores, 1 WiFi/BT, 1 ANPR + 2 soportes, 15 PTZ, transceivers y pigtails."],
            ["O.T. No. 006582", "19/10/2026", "179", "33 Semáforos S1 300 mm, 1 S3, 1 S4, 1 S. Advertencia, 17 Cámaras Vivotek IB9367, 27 Tarjetas de red UPS, 85 Soportes de poste (AM-312, AP-GIC, AA-352, AA-315), 1 RPL y 13 Interfaces."],
            ["TOTAL 4 O.T. YUMBO", "Sep–Oct 2026", "1.146", "990 bienes contractuales comparables contra CCD + 156 accesorios/componentes sueltos no-CCD."],
        ],
        [1.15, 0.85, 0.70, 4.00],
        [WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT],
        bold_last_row=True,
    )

    add_body(
        doc,
        "El operador logístico registró cada caja o accesorio suelto para efectos de custodia física. Al aislar los 156 "
        "componentes que no son ítems independientes en el censo de BODEGA-CALI de CCD (85 soportes de poste, 27 tarjetas "
        "de red de UPS, 17 cámaras Vivotek IB9367, 13 interfaces, 1 RPL, 6 bancos de baterías, 2 soportes ANPR y accesorios menores), "
        "los bienes contractuales comparables ingresados a Yumbo ascienden exactamente a 990 unidades.",
        bold_prefix="Depuración técnica (+156 accesorios no-CCD): "
    )

    # =========================================================================
    # SECCIÓN 4: ACTA 178 (SAN PEDRO + COLEGIO LA MERCED)
    # =========================================================================
    add_heading_bar(doc, "4.", "ENTREGAS DE POSTES Y MÉNSULAS — ACTA No. 4152.010.14.12.178 (SAN PEDRO Y LA MERCED)")
    add_body(
        doc,
        "Ante la saturación física del módulo en ACOPI – Yumbo (Oficio Rad. 202641520200038791 del 20/11/2026), los postes "
        "y ménsulas metálicas fueron trasladados en cuatro jornadas consolidadas en el borrador del Acta No. 4152.010.14.12.178 "
        "(sede San Pedro e Institución Educativa La Merced, Calle 44 # 4B-00):"
    )

    add_styled_table(
        doc,
        ["Jornada", "Fecha", "Destino físico", "Detalle registrado en Acta 178", "Piezas", "Postes completos"],
        [
            ["1ª Jornada", "11/11/2026", "Sede San Pedro", "26 ménsulas semafóricas T2 (14 de 4,5 m + 8 de 5,5 m + 4 de 6,5 m). Corresponden a los brazos de los postes T2.", "26", "(Complemento T2)"],
            ["2ª Jornada", "22/11/2026", "Recepción SM", "21 postes tipo T1 (el texto dice '21 postes tipo T1'; la tabla de fotos dice 'MENSULAS T1').", "21", "21 postes T1"],
            ["3ª Jornada", "23/11/2026", "I.E. La Merced", "11 postes/mástiles tipo T2 + 1 poste tipo T1X.", "12", "11 T2 + 1 T1X"],
            ["4ª Jornada", "29–30/11/2026", "I.E. La Merced", "15 postes/mástiles tipo T2 + 1 poste tipo T4 con accesorios (el párrafo dice '15' por error; suman 16).", "16", "15 T2 + 1 T4"],
            ["TOTAL ACTA 178", "Nov 2026", "San Pedro + La Merced", "26 ménsulas T2 (San Pedro) emparejadas con 26 mástiles T2 (La Merced) + 21 T1 + 1 T1X + 1 T4.", "75 piezas", "49 postes completos"],
        ],
        [0.80, 0.85, 1.05, 2.30, 0.70, 1.00],
        [WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER],
        bold_last_row=True,
    )

    add_bullet(
        doc,
        "Evitar el doble conteo de postes T2: ",
        "Cada poste tipo T2 está fabricado en dos secciones (mástil vertical + ménsula horizontal). Los 11 + 15 = 26 "
        "mástiles T2 trasladados al Colegio La Merced corresponden a las mismas 14 + 8 + 4 = 26 ménsulas T2 entregadas "
        "en San Pedro el 11 de noviembre. Contar 75 piezas como si fueran postes independientes duplicaría 26 postes T2."
    )
    add_bullet(
        doc,
        "Diferencia en postes frente a CCD (+14 postes netos): ",
        "CCD censó 35 postes en BODEGA-CALI (21 T1 + 10 T2 + 3 T2 troncocónicos 6,5 m + 1 T4). En el Acta 178 se "
        "recibieron 49 postes completos (21 T1 + 1 T1X + 26 T2 + 1 T4): es decir, +16 postes T2 adicionales (que ya "
        "aparecían declarados por la UT en la Matriz de Conciliación —varios ubicados en Bodega Lorpintec—), +1 poste "
        "T1X adicional, y quedan sin discriminar los 3 postes troncocónicos T2 de 6,50 m."
    )

    # =========================================================================
    # SECCIÓN 5: ORIGEN EXACTO DEL DATO 1.175
    # =========================================================================
    add_heading_bar(doc, "5.", "ORIGEN EXACTO DEL DATO 1.175 (CORTE 11 DE NOVIEMBRE DE 2026)")
    add_body(
        doc,
        "El número 1.175 proviene directamente del recuadro 'Recepción de elementos en bodega' de la infografía de "
        "seguimiento con fecha de actualización 11 de noviembre de 2026, el cual sumó las unidades ya ingresadas a "
        "ACOPI – Yumbo con los postes T2 que en ese momento figuraban como pendientes de traslado:"
    )
    add_callout_box(
        doc,
        "DESCOMPOSICIÓN DEL DATO 1.175 (CORTE 11-NOV-2026)",
        [
            ("Unidades registradas en Yumbo (O.T. 006577, 006579, 006580 y 006582):  ", "1.146 unidades"),
            ("Pendientes de entrega reportados al 11 de noviembre (26 postes T2 + 3 postes troncocónicos T2):  ", "+ 29 postes"),
            ("Total proyectado al 11 de noviembre de 2026:  ", "1.175 unidades"),
            ("Por qué cambia al cierre con Acta 178 (1.195):  ", "Al corte del 11-Nov aún no se habían sumado los 21 postes T1 (22/11), 1 poste T1X (23/11) ni 1 poste T4 (30/11), y los 3 troncocónicos T2 no quedaron discriminados en el Acta 178 (1.175 + 21 + 1 + 1 − 3 = 1.195)."),
        ],
    )

    # =========================================================================
    # SECCIÓN 6: FALTANTES REALES CCD NO INGRESADOS A YUMBO (70 ÍTEMS)
    # =========================================================================
    add_heading_bar(doc, "6.", "DETALLE DE LOS 105 ÍTEMS CCD AUSENTES EN LAS 4 O.T. DE YUMBO")
    add_body(
        doc,
        "Para efectos de cierre y liquidación, lo más relevante es que, descontando los 35 postes (que sí se trasladaron "
        "posteriormente en el Acta 178), siguen existiendo 70 ítems censados por CCD en BODEGA-CALI que no figuran "
        "ingresados en las cuatro Órdenes de Trabajo de Yumbo y deben quedar conciliados con soporte documental:"
    )

    add_styled_table(
        doc,
        ["Rubro / Grupo de bienes (CCD)", "Censo CCD (BODEGA-CALI)", "Ingresado Yumbo (comparable)", "Diferencia (Pend. / Faltante)", "Estado actual de cierre"],
        [
            ["Postes metálicos (T1, T2, T4)", "35", "0", "35", "Cubiertos y superados en Acta 178 (49 postes completos; revisar 3 troncocónicos T2)."],
            ["Semáforos LED (S1, S3, S4, SA)", "560", "500", "60", "Pendiente conciliación: faltan 48 S1-200mm y 12 S3-200mm (en S1-300mm entraron 33 vs 20 CCD)."],
            ["Cámaras de monitoreo FLIR (AI690)", "66", "62", "4", "Pendiente verificación de paradero o entrega de 4 unidades FLIR."],
            ["Cámaras ITS PTZ robotizadas", "25", "22", "3", "Pendiente verificación de 3 cámaras PTZ (15 en OT 006580 + 7 en OT 006579 = 22)."],
            ["Cámaras ITS ANPR (placas)", "21", "20", "1", "Pendiente 1 unidad ANPR (19 en OT 006579 + 1 en OT 006580 = 20)."],
            ["Gabinete en acero inoxidable", "3", "2", "1", "Pendiente 1 gabinete (2 recibidos en OT 006580 vs. 3 censados por CCD)."],
            ["Fibra óptica (carrete remanente)", "1", "0", "1", "Nota CCD indica 4.180 m almacenados en Secretaría de Movilidad (verificar custodia)."],
            ["Resto de ítems CCD (Controladores, UPS, Switch, Digi, Mascarillas, Actuadores, WiFi/BT, SFP, Pigtails)", "384", "384", "0", "Coincide 100 % en cantidad contra el censo CCD (controlador 16g en estado no funcional)."],
            ["TOTAL CONCILIACIÓN CCD", "1.095", "990", "105", "35 postes trasladados en Acta 178 + 70 ítems CCD pendientes por conciliar."],
        ],
        [1.90, 0.75, 0.85, 0.85, 2.35],
        [WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT],
        bold_last_row=True,
    )

    # =========================================================================
    # SECCIÓN 7: AJUSTES RECOMENDADOS AL BORRADOR DEL ACTA 178
    # =========================================================================
    add_heading_bar(doc, "7.", "CORRECCIONES RECOMENDADAS ANTES DE FIRMAR EL BORRADOR DEL ACTA 178")
    add_callout_box(
        doc,
        "OBSERVACIONES DE CONTROL DOCUMENTAL SOBRE EL BORRADOR DEL ACTA No. 4152.010.14.12.178",
        [
            ("1. Error de suma en Jornada 4 (pág. 5):  ", "El texto afirma 'un total de quince (15) elementos', pero las viñetas detallan 15 postes tipo T2 + 1 poste tipo T4 con accesorios = 16 elementos. Debe corregirse a dieciséis (16)."),
            ("2. Rótulo inconsistente en Jornada 2 (pág. 3):  ", "El texto señala correctamente 'veintiún (21) postes tipo T1', pero el recuadro de registro fotográfico los titula 'MENSULAS T1'. Debe unificarse a 'POSTES T1'."),
            ("3. Fecha inconsistente en Jornada 4 (pág. 5):  ", "El párrafo registra el 30 de noviembre de 2026, mientras el cuadro de evidencia y el encabezado indican 29/NOV/2026. Debe unificarse la fecha real de entrega y suscripción."),
            ("4. Nota expresa contra doble conteo de postes T2:  ", "Incluir un párrafo aclaratorio indicando que las 26 ménsulas T2 entregadas el 11/11 en San Pedro son los brazos complementarios de los 26 mástiles T2 trasladados a la I.E. La Merced (23/11 y 30/11), conformando 26 postes T2 completos (para un total de 49 postes completos en el Acta 178), y precisar si los 3 postes troncocónicos T2 de 6,50 m están incluidos dentro de los 26 T2 o pendientes de entrega."),
        ],
        bg_hex=HEX_AMBER_BG,
        bd_hex=HEX_AMBER_BD,
        title_rgb=RED,
    )

    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    doc.save(OUT_PATH)
    sz_kb = os.path.getsize(OUT_PATH) / 1024
    print(f"✓ WORD GENERADO: {OUT_PATH} ({sz_kb:.1f} KB)")

    # Subir o actualizar in-place en Google Drive (carpeta raíz '8. SSI - 2026')
    creds = Credentials.from_authorized_user_file(TOKEN_PATH)
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
    drive = build("drive", "v3", credentials=creds)

    q = f"'{SSI_FOLDER_ID}' in parents and name = '{FILE_NAME}' and trashed = false"
    ex = drive.files().list(q=q, fields="files(id,name)").execute().get("files", [])
    media = MediaFileUpload(
        OUT_PATH,
        mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        resumable=True,
    )
    if ex:
        up = drive.files().update(fileId=ex[0]["id"], media_body=media, fields="id,name,webViewLink").execute()
        print("✓ ACTUALIZADO EN DRIVE (8. SSI - 2026):", up)
    else:
        up = drive.files().create(
            body={"name": FILE_NAME, "parents": [SSI_FOLDER_ID]},
            media_body=media,
            fields="id,name,webViewLink",
        ).execute()
        print("✓ CREADO EN DRIVE (8. SSI - 2026):", up)


if __name__ == "__main__":
    main()
