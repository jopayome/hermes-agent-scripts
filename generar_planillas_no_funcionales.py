#!/usr/bin/env python3
"""
📄 generar_planillas_no_funcionales.py
Genera un documento imprimible exclusivo con las planillas de las intersecciones
cuyo controlador o equipo fue marcado como 'Instalado no funcional' en el inventario base CCD.
Exactamente 1 página por intersección, con la estética institucional de Jimmy Opayome.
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

sys.path.insert(0, "/root/.hermes/skills/productivity/google-workspace/scripts")
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from _hermes_home import get_hermes_home

from generar_planillas_maestro_55 import (
    set_cell_background, set_cell_margins, set_cell_width,
    apply_table_col_widths, set_row_cant_split, set_table_header,
    set_table_borders, MAPEO_UBICACIONES, CORREDOR_INFO
)

ITEMS_NO_FUNCIONALES = [1, 2, 11, 15, 17, 25, 32, 36, 39]

def main():
    json_path = "/tmp/resultado_cruce_ssi.json"
    with open(json_path, 'r', encoding='utf-8') as f:
        cronograma = json.load(f)

    # Filtrar solo los ítems no funcionales
    intersecciones = [it for it in cronograma if int(it["item"]) in ITEMS_NO_FUNCIONALES]
    intersecciones.sort(key=lambda x: int(x["item"]))

    db_path = "/root/hermes-agent/inventario_ssi.db"
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    doc = docx.Document()

    for s in doc.sections:
        s.page_width = Inches(8.5)
        s.page_height = Inches(11.0)
        s.top_margin = Inches(0.35)
        s.bottom_margin = Inches(0.35)
        s.left_margin = Inches(0.45)
        s.right_margin = Inches(0.45)

    print(f"Generando {len(intersecciones)} fichas imprimibles no funcionales...")

    for idx, item in enumerate(intersecciones):
        item_num = int(item["item"])
        dir_sheet = item["dir_sheet"].strip()
        tipo = item["tipo_sheet"].strip()
        corredor_num = item["corredor"].strip()
        corredor_txt = CORREDOR_INFO.get(corredor_num, f"CORREDOR {corredor_num}")
        
        ubic_db = MAPEO_UBICACIONES.get(dir_sheet, item["ubicacion_db"])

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

        r3 = hdr_p.add_run(f"{corredor_txt}  •  FICHA DE INSPECCIÓN TÉCNICA #{item_num:02d} [ESTADO BASE: NO FUNCIONAL / APAGADO]")
        r3.font.name = "Arial"
        r3.font.size = Pt(9.5)
        r3.font.bold = True
        r3.font.color.rgb = RGBColor(190, 50, 10)

        # 2. Caja de Metadatos
        meta_table = doc.add_table(rows=2, cols=3)
        meta_table.alignment = WD_TABLE_ALIGNMENT.CENTER
        set_table_borders(meta_table, "B0C4DE", "5")
        meta_widths = [Inches(3.1), Inches(2.3), Inches(2.2)]
        
        c00 = meta_table.cell(0, 0)
        c00.text = f"Intersección: {ubic_db}\nCódigo Cronograma: {dir_sheet}\n({tipo.upper()})"
        c01 = meta_table.cell(0, 1)
        c01.text = "Fecha: ____ / ____ / 2026\n\nHora Inicio: ______   Final: ______"
        c02 = meta_table.cell(0, 2)
        c02.text = f"Insumos Contabilizados x CCD: {total_ins}\n\nEstado Base CCD: NO FUNCIONAL"
        
        c10 = meta_table.cell(1, 0)
        c10.text = "Comisión Movilidad: Jimmy Opayome / Eduardo Londoño / Técnicos"
        c11 = meta_table.cell(1, 1)
        c11.text = "Comisión Contratista: Delegados UT-SCC-SITS-2023"
        c12 = meta_table.cell(1, 2)
        c12.text = "Estado Físico en Sitio:\n[  ] Enciende   [  ] Apagado   [  ] Falla"

        for row in meta_table.rows:
            set_row_cant_split(row)
            for idx_c, cell in enumerate(row.cells):
                set_cell_width(cell, meta_widths[idx_c])
                set_cell_background(cell, "F4F8FA")
                set_cell_margins(cell, top=25, bottom=25, left=45, right=45)
                for p in cell.paragraphs:
                    p.paragraph_format.space_before = Pt(0)
                    p.paragraph_format.space_after = Pt(0)
                    for r in p.runs:
                        r.font.name = "Arial"
                        r.font.size = Pt(7.5)
                        r.font.color.rgb = RGBColor(30, 40, 50)

        p_spacer = doc.add_paragraph()
        p_spacer.paragraph_format.space_before = Pt(1)
        p_spacer.paragraph_format.space_after = Pt(1)

        # 3. Tabla de Insumos
        items_table = doc.add_table(rows=1, cols=6)
        items_table.alignment = WD_TABLE_ALIGNMENT.CENTER
        set_table_borders(items_table, "CBD5E1", "4")
        col_widths = [Inches(0.6), Inches(2.2), Inches(1.3), Inches(1.2), Inches(0.9), Inches(1.4)]
        
        hdr_row = items_table.rows[0]
        set_table_header(hdr_row)
        set_row_cant_split(hdr_row)
        hdr_titles = ["Cant.", "Descripción del Insumo", "Marca / Modelo", "Serial CCD", "Serial en Placa", "Estado / Novedad"]
        for c_idx, title in enumerate(hdr_titles):
            cell = hdr_row.cells[c_idx]
            cell.text = title
            set_cell_background(cell, "1E3A8A")
            set_cell_margins(cell, top=30, bottom=30, left=35, right=35)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if c_idx in [0, 3, 4] else WD_ALIGN_PARAGRAPH.LEFT
            p.runs[0].font.name = "Arial"
            p.runs[0].font.size = Pt(8.0)
            p.runs[0].font.bold = True
            p.runs[0].font.color.rgb = RGBColor(255, 255, 255)

        for ins in insumos:
            row = items_table.add_row()
            set_row_cant_split(row)
            cant_ccd = ins["cant"]
            desc = ins["descripción"] or ""
            marca_mod = f"{ins['marca'] or ''} {ins['modelo'] or ''}".strip()
            serial_ccd = ins["digite_serial_si_es_el_caso"] or ins["serial_del_insumo"] or ""
            
            cells = row.cells
            cells[0].text = f"/ {cant_ccd}"
            cells[1].text = desc
            cells[2].text = marca_mod
            cells[3].text = serial_ccd
            cells[4].text = ""
            cells[5].text = ""

            for c_idx, cell in enumerate(cells):
                set_cell_width(cell, col_widths[c_idx])
                set_cell_margins(cell, top=20, bottom=20, left=30, right=30)
                p = cell.paragraphs[0]
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(0)
                if c_idx == 0:
                    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                elif c_idx in [3, 4]:
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                else:
                    p.alignment = WD_ALIGN_PARAGRAPH.LEFT

                for r in p.runs:
                    r.font.name = "Arial"
                    r.font.size = Pt(7.5)
                    if c_idx == 3:
                        r.font.bold = True
                        r.font.color.rgb = RGBColor(160, 20, 20)
                    else:
                        r.font.color.rgb = RGBColor(40, 45, 50)

        apply_table_col_widths(items_table, col_widths)

        # 4. Observaciones
        obs_p = doc.add_paragraph()
        obs_p.paragraph_format.space_before = Pt(3)
        obs_p.paragraph_format.space_after = Pt(1)
        r_obs = obs_p.add_run("OBSERVACIONES TÉCNICAS Y ESTADO DEL CONTROLADOR / ENERGÍA EN SITIO:")
        r_obs.font.name = "Arial"
        r_obs.font.size = Pt(8.0)
        r_obs.font.bold = True
        r_obs.font.color.rgb = RGBColor(30, 40, 50)

        obs_lines = doc.add_paragraph()
        obs_lines.paragraph_format.space_before = Pt(0)
        obs_lines.paragraph_format.space_after = Pt(2)
        r_lines = obs_lines.add_run(
            "1. _____________________________________________________________________________________________________\n"
            "2. _____________________________________________________________________________________________________\n"
            "3. _____________________________________________________________________________________________________"
        )
        r_lines.font.name = "Arial"
        r_lines.font.size = Pt(7.5)
        r_lines.font.color.rgb = RGBColor(120, 130, 140)

        # 5. Firmas 2x2
        firmas_table = doc.add_table(rows=2, cols=2)
        firmas_table.alignment = WD_TABLE_ALIGNMENT.CENTER
        firmas_widths = [Inches(3.8), Inches(3.8)]
        
        f00 = firmas_table.cell(0, 0)
        f00.text = "_________________________________________________\nIng. Jimmy Ricardo Opayome Alvarado\nContratista Supervisión — Secretaría de Movilidad\nC.C. 94.381.543 de Cali"
        
        f01 = firmas_table.cell(0, 1)
        f01.text = "_________________________________________________\nDelegado Técnico / Ingeniero Residente\nContratista Unión Temporal UT-SCC-SITS-2023\nC.C."

        f10 = firmas_table.cell(1, 0)
        f10.text = "_________________________________________________\nIng. Eduardo Londoño\nLíder de Semaforización Electrónica — SM Cali\nSecretaría de Movilidad Distrital"

        f11 = firmas_table.cell(1, 1)
        f11.text = "_________________________________________________\nTécnico de Soporte / Acompañamiento\nContratista Unión Temporal UT-SCC-SITS-2023\nC.C."

        for r_idx, row in enumerate(firmas_table.rows):
            set_row_cant_split(row)
            for c_idx, cell in enumerate(row.cells):
                set_cell_width(cell, firmas_widths[c_idx])
                set_cell_margins(cell, top=15, bottom=15, left=20, right=20)
                for p in cell.paragraphs:
                    p.paragraph_format.space_before = Pt(2)
                    p.paragraph_format.space_after = Pt(1)
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    for r in p.runs:
                        r.font.name = "Arial"
                        r.font.size = Pt(7.5)
                        r.font.color.rgb = RGBColor(50, 60, 70)

        # Salto de página entre cruces (excepto el último)
        if idx < len(intersecciones) - 1:
            doc.add_page_break()

    out_docx = "/root/hermes-agent/entregables_binarios/Planillas_Campo_Intersecciones_No_Funcionales.docx"
    doc.save(out_docx)
    print(f"✅ Documento generado con éxito en: {out_docx}")

    # Subir a Google Drive y convertir a Google Docs para descarga en PDF
    token_path = get_hermes_home() / "google_token.json"
    creds = Credentials.from_authorized_user_file(str(token_path))
    drive_service = build("drive", "v3", credentials=creds)

    folder_ssi_id = "1GCDNpc0WlA-FBa8C4WKMnv9A6AJpVcSf"  # 8. SSI - 2026

    media = MediaFileUpload(
        out_docx,
        mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        resumable=True
    )

    file_metadata = {
        "name": "PLANILLAS DE CAMPO — INTERSECCIONES NO FUNCIONALES (9 CRUCES) — SSI Cali",
        "mimeType": "application/vnd.google-apps.document",
        "parents": [folder_ssi_id]
    }
    print("Subiendo a Google Drive y convirtiendo a Google Docs...")
    doc_file = drive_service.files().create(
        body=file_metadata,
        media_body=media,
        fields="id, name, webViewLink"
    ).execute()

    doc_id = doc_file['id']
    pdf_export_url = f"https://docs.google.com/document/d/{doc_id}/export?format=pdf"
    print(f"✅ Archivo creado en Drive: {doc_file['name']}")
    print(f"🔗 Google Doc: {doc_file['webViewLink']}")
    print(f"📥 Enlace de Descarga PDF: {pdf_export_url}")

if __name__ == "__main__":
    main()
