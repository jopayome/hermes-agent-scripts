#!/usr/bin/env python3
"""
📄 generar_planillas_maestro_55.py
Genera el DOSSIER MAESTRO IMPRIMIBLE de las 55 intersecciones en vía pública del proyecto SSI Cali.
Exactamente 1 página por intersección (55 páginas en total).
Estética 100% calibrada con la maqueta aprobada por Jimmy Opayome:
  - Encabezado institucional y corredor específico.
  - Metadatos sin emojis con 'Insumos Contabilizados x CCD'.
  - Tabla con columna 'Serial CCD' (rojo), Cantidad con formato '/ [cant]'.
  - Celdas limpias en blanco para escritura manual.
  - 3 líneas de observaciones horizontales.
  - Espacio de dos Enter antes de las firmas.
  - Firmas 2x2: UT-SCC-SITS-2023 (izq x2) vs Contratista Secretaría de Movilidad (der x2).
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

def set_cell_margins(cell, top=30, bottom=30, left=50, right=50):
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

# Mapeo manual exacto y robusto de las 55 intersecciones
MAPEO_UBICACIONES = {
    "C16XKR 105": "CALLE 16 con CARRERA 105",
    "C16XKR 100": "CALLE 16 con CARRERA 100",
    "C19XKR100": "CALLE 19 con CARRERA 100",
    "C16XK98": "CALLE 16 con CARRERA 98",
    "C16XK86": "CALLE 16 con CARRERA 86",
    "C16XK85C": "CALLE 16  con CARRERA 85C",
    "C16XK83": "CALLE  16 con CARRERA 83",
    "C16XK80": "CALLE 16 con CARRERA 80",
    "C16XK70": "CALLE 16 con CARRERA 70",
    "C16XK66": "CALLE 16 con CARRERA66",
    "C16XK56": "CALLE 16 con CARRERA 56",
    "C16XK50": "CALLE 16 con CARRERA 50",
    "C16XK44": "CALLE 16 con CARRERA 44",
    "C16XK39": "CALLE 16 con CARRERA 39",
    "C13XKR 103": "CALLE 13 con CARRERA 103",
    "C13XK102": "CALLE 13 con CARRERA 102",
    "C13XK100": "CALLE 13 con CARRERA 100",
    "C13XK98": "CALLE 13 con CARRERA 98",
    "C13XKR 97": "CALLE 13 con CARRERA 97",
    "C13XK83": "CALLE 13 con CARRERA 83",
    "C13XK70": "CALLE 13 con CARRERA 70",
    "C11AXKR 70": "CALLE 11A con CARRERA 70",
    "C13XK66": "CALLE 13 con CARRERA 66",
    "C13XK56": "CALLE 13 con CARRERA 56",
    "C13EXKR 56": "CALLEL 13 E con CARRERA 56",
    "C13XK50": "CALLE 13 con CARRERA 50",
    "C13XK44": "CALLE 13 con CARRERA 44",
    "C13XK39": "CALLE 13 con CARRERA 39",
    "C13XK34": "CALLE 13 con CARRERA 34",
    "C13XK32": "CALLE 13 con CARRERA 32",
    "C13XC14": "CALLE 13 con CALLE14",
    "C13XD23": "CALLE 13 con DIAGONAL 23",
    "C13XK23": "CALLE 13 con CARRERA 23",
    "C13XK20": "CALLE 13 con CARRERA 20",
    "C14XK66": "CALLE 14 con CARRERA 66",
    "C14XK56": "CALLEL 14 con CARRERA 56",
    "C14XK44": "CALLEL 14 con CARRERA 44",
    "C14XK39": "CALLEL 14 con CARRERA 39",
    "C10XKR 66": "CALLE 10 con CARRERA 66",
    "C10XK56": "CALLE 10 con CARRERA 56",
    "C10XK39": "CALLE 10 con CARRERA 39",
    "C10XK32": "CALLE 10 con CARRERA 32",
    "C25Y26XK8": "CALLE 25y 26 con CARRERA 8",
    "C25XK5": "CALLE 25 con CARRERA 5",
    "C25Y26XK10": "CALLE 25 y 26con CARRERA 10",
    "C23Y25XK23": "CALLE 23 y 25 con CARRERA 23",
    "C28XTV 25": "TRANSVERSAL 25 con CALLE 28 y 30",
    "T25XK23": "TRANSVERSAL  25 con CARRERA 23",
    "C33CXK23": "CALLE 33C con CARRERA 23",
    "T29XK23": "TRANSVERSAL 29con CARRERA 23",
    "C34XK23": "CALLE 34 con CARRERA 23",
    "C44XK23": "CALLE 44 con CARRERA 23",
    "C52XK23": "CALLE 52 con CARRERA 23",
    "C30XTV 25": "TRANSVERSAL 25 con CALLE 28 y 30",
    "DG18XTV25": "DIAGONAL 18 con TRANSVERSAL 25"
}

CORREDOR_INFO = {
    "1": "CORREDOR 1: CALLE 16 (SUR)",
    "2": "CORREDOR 2: CALLE 13 (PASOANCHO)",
    "3": "CORREDOR 3: CALLE 14",
    "4": "CORREDOR 4: CALLE 10",
    "5": "CORREDOR 5: CALLE 25 Y 26 (AUTOPISTA SURORIENTAL)",
    "6": "CORREDOR 6: TRANSVERSAL 25 Y CARRERA 23"
}

def main():
    json_path = "/tmp/resultado_cruce_ssi.json"
    with open(json_path, 'r', encoding='utf-8') as f:
        cronograma = json.load(f)

    # Filtrar estrictamente las 55 intersecciones de vía pública (ítems 1 al 55)
    intersecciones_55 = [it for it in cronograma if int(it["item"]) <= 55]

    db_path = "/root/hermes-agent/inventario_ssi.db"
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    doc = docx.Document()

    # Tamaño Carta y márgenes compactos de 0.35 in
    for s in doc.sections:
        s.page_width = Inches(8.5)
        s.page_height = Inches(11.0)
        s.top_margin = Inches(0.35)
        s.bottom_margin = Inches(0.35)
        s.left_margin = Inches(0.45)
        s.right_margin = Inches(0.45)

    print(f"Generando {len(intersecciones_55)} fichas imprimibles...")

    for idx, item in enumerate(intersecciones_55):
        item_num = int(item["item"])
        dir_sheet = item["dir_sheet"].strip()
        tipo = item["tipo_sheet"].strip()
        estado_cron = item["estado_sheet"].strip()
        corredor_num = item["corredor"].strip()
        corredor_txt = CORREDOR_INFO.get(corredor_num, f"CORREDOR {corredor_num}")
        
        # Resolver ubicación exacta en BD
        ubic_db = MAPEO_UBICACIONES.get(dir_sheet, item["ubicacion_db"])

        # Consultar insumos en BD
        cur.execute("""
            SELECT descripción, marca, modelo, serial_del_insumo, digite_serial_si_es_el_caso, estado_funcional_del_insumo, COUNT(*) as cant
            FROM inventario_ssi
            WHERE ubicación = ? OR REPLACE(ubicación, '  ', ' ') = REPLACE(?, '  ', ' ')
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
        """, (ubic_db, ubic_db))
        insumos = cur.fetchall()

        cur.execute("""
            SELECT COUNT(*) FROM inventario_ssi 
            WHERE ubicación = ? OR REPLACE(ubicación, '  ', ' ') = REPLACE(?, '  ', ' ');
        """, (ubic_db, ubic_db))
        total_ins = cur.fetchone()[0]

        # 1. Encabezado Institucional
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

        r3 = hdr_p.add_run(f"{corredor_txt}  •  FICHA DE INSPECCIÓN TÉCNICA #{item_num:02d}")
        r3.font.name = "Arial"
        r3.font.size = Pt(9.5)
        r3.font.bold = True
        r3.font.color.rgb = RGBColor(190, 50, 10)

        # 2. Caja de Metadatos de la Intersección (2x3)
        meta_table = doc.add_table(rows=2, cols=3)
        meta_table.alignment = WD_TABLE_ALIGNMENT.CENTER
        set_table_borders(meta_table, "B0C4DE", "5")
        meta_widths = [Inches(3.1), Inches(2.3), Inches(2.2)]
        
        # Fila 0
        c00 = meta_table.cell(0, 0)
        c00.text = f"Intersección: {ubic_db}\nCódigo Cronograma: {dir_sheet}\n({tipo.upper()})"
        c01 = meta_table.cell(0, 1)
        c01.text = "Fecha: ____ / ____ / 2026\n\nHora Inicio: ______   Final: ______"
        c02 = meta_table.cell(0, 2)
        c02.text = f"Insumos Contabilizados x CCD: {total_ins} UND\nEstado Cronograma.: {estado_cron}"

        # Fila 1
        c10 = meta_table.cell(1, 0)
        c10.text = "Cuadrilla Técnica: _________________________"
        c11 = meta_table.cell(1, 1)
        c11.text = "Verificación de Presencia Física en Vía"
        c12 = meta_table.cell(1, 2)
        c12.text = "Cruce Semafórico:\n[ ] Operativo  [ ] Apagado  [ ] Falla"

        for row_i, r in enumerate(meta_table.rows):
            set_row_cant_split(r)
            for col_i, c in enumerate(r.cells):
                set_cell_margins(c, 25, 25, 45, 45)
                set_cell_background(c, "FFFFFF")
                p = c.paragraphs[0]
                p.paragraph_format.line_spacing = 1.05
                p.paragraph_format.space_after = Pt(0)
                for run in p.runs:
                    run.font.name = "Arial"
                    run.font.size = Pt(8.0)
                    run.font.color.rgb = RGBColor(30, 40, 50)
        apply_table_col_widths(meta_table, meta_widths)

        doc.add_paragraph().paragraph_format.space_after = Pt(3)

        # 3. Preparar filas de insumos
        if not insumos:
            # Caso de cruce satélite / infraestructura sin lote individual en BD
            insumos = [
                {"descripción": "INFRAESTRUCTURA / CRUCE SATÉLITE", "marca": "Verificar en vía", "modelo": "Esclavo / Satélite", "digite_serial_si_es_el_caso": "SIN CONTROLADOR PROPIO", "serial_del_insumo": "", "cant": 1, "estado_funcional_del_insumo": "Verificar"},
                {"descripción": "GABINETE / ACOMETIDA EN VÍA", "marca": "Caja de paso", "modelo": "Acometida", "digite_serial_si_es_el_caso": "SIN SERIAL", "serial_del_insumo": "", "cant": 1, "estado_funcional_del_insumo": "Verificar"},
                {"descripción": "SEMAFORIZACIÓN VEHICULAR / PEATONAL", "marca": "Reflex / Otro", "modelo": "LED", "digite_serial_si_es_el_caso": "SIN SERIAL", "serial_del_insumo": "", "cant": "—", "estado_funcional_del_insumo": "Inspeccionar"}
            ]

        # 4. Tabla de Insumos con las 7 columnas exactas y anchos proporcionales al contenido
        table = doc.add_table(rows=1, cols=7)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        set_table_borders(table, "A0B4C8", "4")

        # Anchos proporcionales optimizados con holgura en Cant. para escritura manual:
        # [✓]: 0.30 in | Componente: 2.10 in | Marca: 1.00 in | Serial CCD: 0.95 in | Cant: 0.55 in | Serial Campo: 1.10 in | Obs: 1.60 in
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

        # Ajuste de tamaño de fuente: cruces con muchos ítems usan 6.8 pt para optimizar espacio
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
                    if c_idx == 3 and sn_bd not in ["SIN SERIAL", "NO APLICA", "SIN CONTROLADOR PROPIO"]:
                        run.font.bold = True
                        run.font.color.rgb = RGBColor(180, 30, 20)
                    elif c_idx == 1 and any(k in desc for k in ["CONTROLADOR", "UPS", "SWITCH", "CAMARA"]):
                        run.font.color.rgb = RGBColor(20, 60, 110)
                    else:
                        run.font.color.rgb = RGBColor(30, 30, 30)

        # Aplicar anchos obligatorios a toda la tabla y a cada celda (XML dxa)
        apply_table_col_widths(table, col_w)

        # 5. Sección de Observaciones de Campo (3 líneas)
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
                
                # Párrafo 0: Espacio vertical amplio para la firma / rúbrica manuscrita sobre la línea
                p0 = cell.paragraphs[0]
                p0.alignment = WD_ALIGN_PARAGRAPH.LEFT
                p0.paragraph_format.line_spacing = 1.0
                p0.paragraph_format.space_before = Pt(22)
                p0.paragraph_format.space_after = Pt(2)
                r0 = p0.add_run("___________________________________________________")
                r0.font.name = "Arial"
                r0.font.size = Pt(7.0)
                r0.font.color.rgb = RGBColor(90, 90, 90)

                # Párrafo 1: Entidad / Rol institucional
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

                # Párrafo 2: Nombre
                p2 = cell.add_paragraph()
                p2.alignment = WD_ALIGN_PARAGRAPH.LEFT
                p2.paragraph_format.line_spacing = 1.0
                p2.paragraph_format.space_before = Pt(1)
                p2.paragraph_format.space_after = Pt(2)
                r2 = p2.add_run("Nombre: ___________________________________________")
                r2.font.name = "Arial"
                r2.font.size = Pt(7.0)
                r2.font.color.rgb = RGBColor(40, 40, 40)

                # Párrafo 3: C.C. con espacio posterior holgado en fila 0 para no tocar la fila 1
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
        if idx < len(intersecciones_55) - 1:
            doc.add_page_break()

    out_docx = "/tmp/Planillas_Campo_Maestro_55_Intersecciones.docx"
    doc.save(out_docx)
    print(f"✅ Dossier Maestro de 55 Intersecciones generado exitosamente: {out_docx}")

if __name__ == "__main__":
    main()
