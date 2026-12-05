#!/usr/bin/env python3
"""
📄 generar_planillas_imprimibles.py
Genera un documento imprimible (1 página por intersección) con las fichas técnicas
y checklists de verificación en campo para las 10 primeras intersecciones del cronograma SSI.
Ajustado al 100% con la estética y maqueta de Jimmy Opayome:
  - Encabezado y metadatos sin emojis, con tipografía calibrada.
  - Tabla de insumos con columna 'Serial CCD'.
  - Columna Cant. con prefijo '/ ' para denotar valor contabilizado por CCD.
  - Celda 'Serial en Placa (Campo)' y 'Observaciones' limpias para escritura manual.
  - 3 líneas horizontales de observaciones.
  - Espaciado amplio hacia las firmas.
  - Bloque de firmas 2x2:
      * Izquierda (x2): Firma Contratista UT - SCC - 2023
      * Derecha (Fila 1): Ing. Jimmy Ricardo Opayome Alvarado - Contratista Secretaría de Movilidad
      * Derecha (Fila 2): Contratista Secretaría de Movilidad — Cali (en blanco con C.C.:)
"""

import sqlite3
import json
import os
import sys
from pathlib import Path
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn

def set_cell_background(cell, fill_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), fill_hex)
    tcPr.append(shd)

def set_cell_margins(cell, top=35, bottom=35, left=55, right=55):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
        node = OxmlElement(f'w:{m}')
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def set_cell_width(cell, width):
    cell.width = width
    tcPr = cell._tc.get_or_add_tcPr()
    tcW = tcPr.find(qn('w:tcW'))
    if tcW is None:
        tcW = OxmlElement('w:tcW')
        tcPr.append(tcW)
    tcW.set(qn('w:w'), str(int(width.pt * 20)))
    tcW.set(qn('w:type'), 'dxa')

def apply_table_col_widths(table, col_widths):
    table.autofit = False
    for i, w in enumerate(col_widths):
        table.columns[i].width = w
    for row in table.rows:
        for i, cell in enumerate(row.cells):
            set_cell_width(cell, col_widths[i])

def set_row_cant_split(row):
    trPr = row._tr.get_or_add_trPr()
    trPr.append(parse_xml(r'<w:cantSplit xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"/>'))

def set_table_header(row):
    trPr = row._tr.get_or_add_trPr()
    trPr.append(parse_xml(r'<w:tblHeader xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"/>'))

def set_table_borders(table, color="A0B4C8", sz="4", val="single"):
    tblPr = table._tbl.tblPr
    borders = OxmlElement('w:tblBorders')
    for border_name in ['top', 'left', 'bottom', 'right', 'insideH', 'insideV']:
        border = OxmlElement(f'w:{border_name}')
        border.set(qn('w:val'), val)
        border.set(qn('w:sz'), sz)
        border.set(qn('w:space'), '0')
        border.set(qn('w:color'), color)
        borders.append(border)
    tblPr.append(borders)

def main():
    json_path = "/tmp/resultado_cruce_ssi.json"
    with open(json_path, 'r', encoding='utf-8') as f:
        cronograma = json.load(f)

    db_path = "/root/hermes-agent/inventario_ssi.db"
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    doc = docx.Document()

    # Configuración de página: Carta con márgenes reducidos
    for s in doc.sections:
        s.page_width = Inches(8.5)
        s.page_height = Inches(11.0)
        s.top_margin = Inches(0.35)
        s.bottom_margin = Inches(0.35)
        s.left_margin = Inches(0.45)
        s.right_margin = Inches(0.45)

    primeros_10 = cronograma[:10]

    for idx, item in enumerate(primeros_10):
        item_num = int(item["item"])
        dir_sheet = item["dir_sheet"]
        tipo = item["tipo_sheet"]
        estado_cron = item["estado_sheet"]
        ubic_db = item["ubicacion_db"]
        total_ins = item["total_insumos"]

        # 1. Encabezado Institucional (Idéntico a la maqueta)
        hdr_p = doc.add_paragraph()
        hdr_p.paragraph_format.space_before = Pt(0)
        hdr_p.paragraph_format.space_after = Pt(1)
        hdr_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        r1 = hdr_p.add_run("ALCALDÍA DE SANTIAGO DE CALI | SECRETARÍA DE MOVILIDAD\n")
        r1.font.name = "Arial"
        r1.font.size = Pt(9.5)
        r1.font.bold = True
        r1.font.color.rgb = RGBColor(60, 70, 80)

        r2 = hdr_p.add_run("PLANILLA DE VERIFICACIÓN EN CAMPO — SISTEMA DE SEMAFORIZACIÓN INTELIGENTE (SSI)\n")
        r2.font.name = "Arial"
        r2.font.size = Pt(11.5)
        r2.font.bold = True
        r2.font.color.rgb = RGBColor(24, 76, 120)

        r3 = hdr_p.add_run(f"CORREDOR 1: CALLE 16  •  FICHA DE INSPECCIÓN TÉCNICA #{item_num:02d}")
        r3.font.name = "Arial"
        r3.font.size = Pt(9.5)
        r3.font.bold = True
        r3.font.color.rgb = RGBColor(190, 50, 10)

        # 2. Caja de Metadatos de la Intersección (2 filas x 3 columnas - Idéntica a la imagen)
        meta_table = doc.add_table(rows=2, cols=3)
        meta_table.alignment = WD_TABLE_ALIGNMENT.CENTER
        set_table_borders(meta_table, "B0C4DE", "5")

        meta_widths = [Inches(3.1), Inches(2.3), Inches(2.2)]
        
        # Fila 0
        c00 = meta_table.cell(0, 0)
        c00.text = f"Intersección: {ubic_db}\nCódigo Cronograma: {dir_sheet}\n({tipo.upper()})"
        c01 = meta_table.cell(0, 1)
        c01.text = "Fecha: 20 / 10 / 2026\n\nHora Inicio: ______   Final: ______"
        c02 = meta_table.cell(0, 2)
        c02.text = f"Insumos Contabilizados x CCD: {total_ins} UND\nEstado Cronograma.: {estado_cron}"

        # Fila 1
        c10 = meta_table.cell(1, 0)
        c10.text = "Cuadrilla Técnica:"
        c11 = meta_table.cell(1, 1)
        c11.text = "Verificación de Presencia Física en Vía"
        c12 = meta_table.cell(1, 2)
        c12.text = "Cruce Semafórico:\n[ ] Operativo  [ ] Apagado  [ ] Falla"

        for row_i, r in enumerate(meta_table.rows):
            for col_i, c in enumerate(r.cells):
                c.width = meta_widths[col_i]
                set_cell_margins(c, 25, 25, 45, 45)
                set_cell_background(c, "FFFFFF")
                p = c.paragraphs[0]
                p.paragraph_format.line_spacing = 1.05
                p.paragraph_format.space_after = Pt(0)
                for run in p.runs:
                    run.font.name = "Arial"
                    run.font.size = Pt(8.0)
                    run.font.color.rgb = RGBColor(30, 40, 50)

        doc.add_paragraph().paragraph_format.space_after = Pt(3)

        # 3. Consultar Insumos en BD
        cur.execute("""
            SELECT descripción, marca, modelo, serial_del_insumo, digite_serial_si_es_el_caso, estado_funcional_del_insumo, COUNT(*) as cant
            FROM inventario_ssi
            WHERE REPLACE(ubicación, '  ', ' ') = REPLACE(?, '  ', ' ')
            GROUP BY descripción, marca, modelo, serial_del_insumo, digite_serial_si_es_el_caso, estado_funcional_del_insumo
            ORDER BY 
                CASE 
                    WHEN descripción LIKE '%CONTROLADOR%' THEN 1
                    WHEN descripción LIKE '%GABINETE%' THEN 2
                    WHEN descripción LIKE '%UPS%' THEN 3
                    WHEN descripción LIKE '%SWITCH%' THEN 4
                    WHEN descripción LIKE '%WIRELESS%' OR descripción LIKE '%LTE%' OR descripción LIKE '%MODEM%' THEN 5
                    WHEN descripción LIKE '%TRANSCIVER%' OR descripción LIKE '%TRANSCEIVER%' THEN 6
                    WHEN descripción LIKE '%CAMARA%' OR marca LIKE '%FLIR%' THEN 7
                    WHEN descripción LIKE '%SEMAFORO%' THEN 8
                    ELSE 9
                END;
        """, (ubic_db,))
        insumos = cur.fetchall()

        # 4. Tabla de Insumos con las columnas exactas de la imagen y anchos proporcionales
        table = doc.add_table(rows=1, cols=7)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        set_table_borders(table, "A0B4C8", "4")

        # Anchos de columna proporcionales optimizados (Suma = 7.6 pulgadas)
        col_w = [Inches(0.30), Inches(2.10), Inches(1.00), Inches(0.95), Inches(0.55), Inches(1.10), Inches(1.60)]
        headers_tbl = [
            "[✓]", 
            "Componente / Insumo", 
            "Marca / Modelo", 
            "Serial CCD", 
            "Cant.", 
            "Serial en\nPlaca (Campo)", 
            "Observaciones / Novedad en Vía"
        ]

        hdr_row = table.rows[0]
        set_row_cant_split(hdr_row)
        set_table_header(hdr_row)
        for c_idx, h_text in enumerate(headers_tbl):
            cell = hdr_row.cells[c_idx]
            cell.text = h_text
            set_cell_background(cell, "184C78")
            set_cell_margins(cell, top=25, bottom=25, left=25, right=25)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            for r in p.runs:
                r.font.name = "Arial"
                r.font.size = Pt(7.3)
                r.font.bold = True
                r.font.color.rgb = RGBColor(255, 255, 255)

        font_size_pt = 6.8 if len(insumos) > 13 else 7.2

        for row_i, r in enumerate(insumos, start=1):
            row = table.add_row()
            set_row_cant_split(row)
            cells = row.cells
            
            desc = (r["descripción"] or "").replace(" (UND)", "").strip()
            marca_mod = f"{r['marca'] or ''} {r['modelo'] or ''}".strip()
            sn_dig = r["digite_serial_si_es_el_caso"] or ""
            sn_ins = r["serial_del_insumo"] or ""
            sn_bd = sn_dig if sn_dig and sn_dig != "SIN SERIAL" else (sn_ins if sn_ins and sn_ins != "Aplica" else "SIN SERIAL")
            cant = str(r["cant"])

            cells[0].text = "[  ]"
            cells[1].text = desc
            cells[2].text = marca_mod
            cells[3].text = sn_bd
            cells[4].text = f"/ {cant}"
            cells[5].text = ""
            cells[6].text = ""

            for c_idx, c in enumerate(cells):
                set_cell_margins(c, top=16, bottom=16, left=25, right=25)
                set_cell_background(c, "FFFFFF")

                p = c.paragraphs[0]
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.line_spacing = 1.0
                
                if c_idx == 0:
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                elif c_idx == 3:
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                elif c_idx == 4:
                    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                    p.paragraph_format.left_indent = Pt(3)
                else:
                    p.alignment = WD_ALIGN_PARAGRAPH.LEFT

                for run in p.runs:
                    run.font.name = "Arial"
                    run.font.size = Pt(font_size_pt)
                    # Seriales en rojo como en la imagen
                    if c_idx == 3 and sn_bd not in ["SIN SERIAL", "NO APLICA"]:
                        run.font.bold = True
                        run.font.color.rgb = RGBColor(180, 30, 20)
                    elif c_idx == 1 and any(k in desc for k in ["CONTROLADOR", "UPS", "SWITCH", "CAMARA"]):
                        run.font.color.rgb = RGBColor(20, 60, 110)
                    else:
                        run.font.color.rgb = RGBColor(30, 30, 30)

        apply_table_col_widths(table, col_w)

        # 5. Sección de Observaciones de Campo (3 líneas como en la imagen)
        obs_p = doc.add_paragraph()
        obs_p.paragraph_format.space_before = Pt(3)
        obs_p.paragraph_format.space_after = Pt(2)
        obs_p.paragraph_format.keep_with_next = True
        r_obs = obs_p.add_run("Observaciones de Campo / Novedades Técnicas:\n"
                              "_____________________________________________________________________________________________________________________\n"
                              "_____________________________________________________________________________________________________________________\n"
                              "_____________________________________________________________________________________________________________________")
        r_obs.font.name = "Arial"
        r_obs.font.size = Pt(7.0)
        r_obs.font.color.rgb = RGBColor(110, 110, 110)

        # Espacio equivalente antes de las firmas
        doc.add_paragraph().paragraph_format.space_after = Pt(4)

        # 6. Bloque de Firmas (Matriz 2x2 con espacio amplio para rúbrica manuscrita)
        sig_table = doc.add_table(rows=2, cols=2)
        sig_table.alignment = WD_TABLE_ALIGNMENT.CENTER
        set_table_borders(sig_table, "FFFFFF", "0", "none")
        sig_w = [Inches(3.8), Inches(3.8)]

        for row_i in range(2):
            set_row_cant_split(sig_table.rows[row_i])
            for col_i in range(2):
                cell = sig_table.cell(row_i, col_i)
                set_cell_margins(cell, top=10, bottom=10, left=30, right=30)
                
                p0 = cell.paragraphs[0]
                p0.alignment = WD_ALIGN_PARAGRAPH.LEFT
                p0.paragraph_format.line_spacing = 1.0
                p0.paragraph_format.space_before = Pt(22)
                p0.paragraph_format.space_after = Pt(2)
                r0 = p0.add_run("___________________________________________________")
                r0.font.name = "Arial"
                r0.font.size = Pt(7.0)
                r0.font.color.rgb = RGBColor(90, 90, 90)

                p1 = cell.add_paragraph()
                p1.alignment = WD_ALIGN_PARAGRAPH.LEFT
                p1.paragraph_format.line_spacing = 1.0
                p1.paragraph_format.space_before = Pt(1)
                p1.paragraph_format.space_after = Pt(2)
                entidad_txt = "Firma Contratista UT-SCC-SITS-2023" if col_i == 0 else "Contratista Secretaría de Movilidad — Cali"
                r1 = p1.add_run(entidad_txt)
                r1.font.name = "Arial"
                r1.font.size = Pt(7.2)
                r1.font.bold = True
                r1.font.color.rgb = RGBColor(24, 76, 120)

                p2 = cell.add_paragraph()
                p2.alignment = WD_ALIGN_PARAGRAPH.LEFT
                p2.paragraph_format.line_spacing = 1.0
                p2.paragraph_format.space_before = Pt(1)
                p2.paragraph_format.space_after = Pt(2)
                r2 = p2.add_run("Nombre: ___________________________________________")
                r2.font.name = "Arial"
                r2.font.size = Pt(7.0)
                r2.font.color.rgb = RGBColor(40, 40, 40)

                p3 = cell.add_paragraph()
                p3.alignment = WD_ALIGN_PARAGRAPH.LEFT
                p3.paragraph_format.line_spacing = 1.0
                p3.paragraph_format.space_before = Pt(1)
                p3.paragraph_format.space_after = Pt(14) if row_i == 0 else Pt(2)
                r3 = p3.add_run("C.C.: _____________________________________________")
                r3.font.name = "Arial"
                r3.font.size = Pt(7.0)
                r3.font.color.rgb = RGBColor(40, 40, 40)

        apply_table_col_widths(sig_table, sig_w)

        # Salto de página para la siguiente intersección (excepto la última)
        if idx < len(primeros_10) - 1:
            doc.add_page_break()

    out_docx = "/tmp/Planillas_Campo_Imprimibles_10_Intersecciones.docx"
    doc.save(out_docx)
    print(f"✅ Documento imprimible generado exitosamente: {out_docx}")

if __name__ == "__main__":
    main()
