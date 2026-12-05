#!/usr/bin/env python3
"""
📄 generar_planillas_antes_despues.py
Genera las planillas comparativas 'ANTES vs DESPUÉS' para las 9 intersecciones
cuyo controlador fue reportado como no funcional en el inventario base.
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

DATOS_ANTES = {
    1: {
        "origen": "Inventario CCD + Inspección Semana 1 (Acta 086)",
        "diagnostico_antes": "CCD reportó: 'El equipo se encuentra instalado, pero al hacer la revisión del armario no se encuentra encendido funcional'.\nInspección de campo Semana 1 (20/10): Cruce verificado apagado. 36 de 37 insumos presentes físicamente. Novedad: falta 1 semáforo peatonal S3 con su poste T1 (solo anclaje en piso).",
        "estado_antes": "APAGADO / NO FUNCIONAL (36/37 Insumos)",
        "ctrl_sn": "Cross Rs4s SN 4444"
    },
    2: {
        "origen": "Inventario CCD + Inspección Semana 1 (Acta 086)",
        "diagnostico_antes": "CCD reportó: 'El equipo se encuentra instalado en el armario, pero no se evidencia funcionamiento o encendido del equipo al llegar al sitio'.\nInspección de campo Semana 1 (20/10): Cruce verificado apagado (Tipología: Instalada solo controlador). Presentes 7 insumos (Cross 4449, UPS APC y Switch Advantech).",
        "estado_antes": "APAGADO / NO FUNCIONAL (Solo Controlador)",
        "ctrl_sn": "Cross Rs4s SN 4449"
    },
    11: {
        "origen": "Inventario CCD + Inspección Semana 1 (Acta 086)",
        "diagnostico_antes": "CCD reportó: 'El equipo se encuentra instalado en el armario correspondiente pero no hay encendido por ningún medio'.\nInspección de campo Semana 1 (21/10): Cruce verificado apagado (Tipología: Instalada). 31 insumos presentes en sitio, gabinete sin energización.",
        "estado_antes": "APAGADO / NO FUNCIONAL (Gabinete sin tensión)",
        "ctrl_sn": "Cross Rs4s SN 4438"
    },
    15: {
        "origen": "Inventario CCD + Inspección Semana 2 (Acta 087)",
        "diagnostico_antes": "CCD reportó: 'El equipo se encuentra instalado, pero al hacer la revisión del armario este no se encuentra encendido funcional'.\nInspección de campo Semana 2 (27/10): Intersección opera con equipo controlador de la Secretaría de Movilidad. Se verifica presencia en gabinete de Controlador Cross SN 4465, Switch y UPS.",
        "estado_antes": "NO FUNCIONAL SSI / OPERA CON EQUIPO SM",
        "ctrl_sn": "Cross Rs4s SN 4465"
    },
    17: {
        "origen": "Inventario CCD + Inspección Semana 2 (Acta 087)",
        "diagnostico_antes": "CCD reportó: 'El equipo se encuentra instalado, pero al hacer la revisión del armario este no se encuentra encendido funcional'.\nInspección de campo Semana 2 (27/10): Intersección funciona con equipo controlador de la Secretaría de Movilidad. Se verifica presencia en gabinete de Controlador Cross 4461 y Switch 7106.",
        "estado_antes": "NO FUNCIONAL SSI / OPERA CON EQUIPO SM",
        "ctrl_sn": "Cross Rs4s SN 4461"
    },
    25: {
        "origen": "Inventario CCD + Inspección Semana 2 (Acta 087)",
        "diagnostico_antes": "CCD reportó: 'Se evidencia el equipo instalado pero al llegar a la intersección no se encuentra encendido'.\nInspección de campo Semana 2: Registro fotográfico levantado en sitio (Tipología: Instalada solo controlador, Cross SN 4471).",
        "estado_antes": "APAGADO / NO FUNCIONAL (Solo Controlador)",
        "ctrl_sn": "Cross Rs4s SN 4471"
    },
    32: {
        "origen": "Inventario Base CCD (Pendiente Tramo A)",
        "diagnostico_antes": "CCD reportó: 'El equipo no se encuentra funcional al realizar la revisión del armario'. Tipología: Instalada solo controlador (6 insumos en BD: Cross 4459, UPS APC y Switch Advantech).",
        "estado_antes": "APAGADO / NO FUNCIONAL (Línea Base CCD)",
        "ctrl_sn": "Cross Rs4s SN 4459"
    },
    36: {
        "origen": "Inventario Base CCD (Pendiente Tramo B)",
        "diagnostico_antes": "CCD reportó: 'El equipo se encuentra instalado funcional, pero al validar la intersección y el armario este no se encontraba encendido'. Tipología: Instalada solo controlador (49 insumos en BD: Cross 4463 y 1 cámara FLIR).",
        "estado_antes": "APAGADO / NO FUNCIONAL (Línea Base CCD)",
        "ctrl_sn": "Cross Rs4s SN 4463"
    },
    39: {
        "origen": "Inventario Base CCD (Pendiente Tramo C)",
        "diagnostico_antes": "CCD reportó: 'La controladora no se encuentra encendida cuando se interviene el armario'. Tipología: Instalada (50 insumos en BD: Cross 4445, 3 cámaras FLIR y UPS APC).",
        "estado_antes": "APAGADO / NO FUNCIONAL (Línea Base CCD)",
        "ctrl_sn": "Cross Rs4s SN 4445"
    }
}

def main():
    json_path = "/tmp/resultado_cruce_ssi.json"
    with open(json_path, 'r', encoding='utf-8') as f:
        cronograma = json.load(f)

    intersecciones = [it for it in cronograma if int(it["item"]) in DATOS_ANTES.keys()]
    intersecciones.sort(key=lambda x: int(x["item"]))

    db_path = "/root/hermes-agent/inventario_ssi.db"
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    doc = docx.Document()

    for s in doc.sections:
        s.page_width = Inches(8.5)
        s.page_height = Inches(11.0)
        s.top_margin = Inches(0.32)
        s.bottom_margin = Inches(0.32)
        s.left_margin = Inches(0.40)
        s.right_margin = Inches(0.40)

    print(f"Generando {len(intersecciones)} planillas comparativas ANTES vs DESPUÉS...")

    for idx, item in enumerate(intersecciones):
        item_num = int(item["item"])
        dir_sheet = item["dir_sheet"].strip()
        tipo = item["tipo_sheet"].strip()
        corredor_num = item["corredor"].strip()
        corredor_txt = CORREDOR_INFO.get(corredor_num, f"CORREDOR {corredor_num}")
        info_antes = DATOS_ANTES[item_num]
        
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
        r1.font.size = Pt(9.0)
        r1.font.bold = True
        r1.font.color.rgb = RGBColor(60, 70, 80)

        r2 = hdr_p.add_run("PLANILLA DE COTEJO Y SEGUIMIENTO EN CAMPO — 'ANTES vs. DESPUÉS' (SSI CALI)\n")
        r2.font.name = "Arial"
        r2.font.size = Pt(11.0)
        r2.font.bold = True
        r2.font.color.rgb = RGBColor(24, 76, 120)

        r3 = hdr_p.add_run(f"{corredor_txt}  •  FICHA DE INSPECCIÓN #{item_num:02d}  •  {info_antes['ctrl_sn']}")
        r3.font.name = "Arial"
        r3.font.size = Pt(9.0)
        r3.font.bold = True
        r3.font.color.rgb = RGBColor(190, 50, 10)

        # 2. Caja Comparativa: EL "ANTES" vs EL "DESPUÉS"
        comp_table = doc.add_table(rows=1, cols=2)
        comp_table.alignment = WD_TABLE_ALIGNMENT.CENTER
        set_table_borders(comp_table, "94A3B8", "6")
        comp_widths = [Inches(3.8), Inches(3.9)]

        # Columna Izquierda: EL ANTES
        cell_antes = comp_table.cell(0, 0)
        set_cell_background(cell_antes, "FEF2F2")  # Rojo muy claro
        p_a = cell_antes.paragraphs[0]
        p_a.paragraph_format.space_before = Pt(1)
        p_a.paragraph_format.space_after = Pt(1)
        r_atit = p_a.add_run("🚩 EL 'ANTES' (LÍNEA BASE / HISTÓRICO):\n")
        r_atit.font.name = "Arial"
        r_atit.font.size = Pt(8.0)
        r_atit.font.bold = True
        r_atit.font.color.rgb = RGBColor(153, 27, 27)
        
        r_atxt = p_a.add_run(
            f"• Intersección: {ubic_db} ({dir_sheet})\n"
            f"• Estado Anterior: {info_antes['estado_antes']}\n"
            f"• Controlador Base: {info_antes['ctrl_sn']}\n"
            f"• Diagnóstico Previo: {info_antes['diagnostico_antes']}"
        )
        r_atxt.font.name = "Arial"
        r_atxt.font.size = Pt(7.0)
        r_atxt.font.color.rgb = RGBColor(60, 20, 20)

        # Columna Derecha: EL DESPUÉS (CAMPOS A LLENAR EN SITIO)
        cell_despues = comp_table.cell(0, 1)
        set_cell_background(cell_despues, "F0FDF4")  # Verde muy claro
        p_d = cell_despues.paragraphs[0]
        p_d.paragraph_format.space_before = Pt(1)
        p_d.paragraph_format.space_after = Pt(1)
        r_dtit = p_d.add_run("🎯 EL 'DESPUÉS' (VERIFICACIÓN EN SITIO HOY):\n")
        r_dtit.font.name = "Arial"
        r_dtit.font.size = Pt(8.0)
        r_dtit.font.bold = True
        r_dtit.font.color.rgb = RGBColor(22, 101, 52)
        
        r_dtxt = p_d.add_run(
            "• Fecha Visita: ____ / ____ / 2026   Hora: ______:______\n"
            "• ¿Enciende Controlador?: [  ] SÍ   [  ] NO  (Breakers: [  ] OK [  ] Disparado)\n"
            "• Tensión AC Medida: __________ VAC (Fase-Neutro) / UPS: [  ] Operando [  ] Bypass\n"
            "• Serial Físico en Placa: ___________________ ([  ] Coincide con BD [  ] Difiere)\n"
            "• Modo de Operación: [  ] Centralizado SCALA  [  ] Local  [  ] Fuera de Servicio\n"
            "• Estado Físico General: [  ] Restablecido / Operativo   [  ] Persiste Apagado"
        )
        r_dtxt.font.name = "Arial"
        r_dtxt.font.size = Pt(7.0)
        r_dtxt.font.color.rgb = RGBColor(20, 60, 30)

        for c_idx, cell in enumerate(comp_table.rows[0].cells):
            set_cell_width(cell, comp_widths[c_idx])
            set_cell_margins(cell, top=20, bottom=20, left=35, right=35)

        p_spacer = doc.add_paragraph()
        p_spacer.paragraph_format.space_before = Pt(1)
        p_spacer.paragraph_format.space_after = Pt(1)

        # 3. Tabla de Insumos Base
        items_table = doc.add_table(rows=1, cols=6)
        items_table.alignment = WD_TABLE_ALIGNMENT.CENTER
        set_table_borders(items_table, "CBD5E1", "4")
        col_widths = [Inches(0.55), Inches(2.2), Inches(1.3), Inches(1.15), Inches(0.95), Inches(1.55)]
        
        hdr_row = items_table.rows[0]
        set_table_header(hdr_row)
        set_row_cant_split(hdr_row)
        hdr_titles = ["Cant.", "Descripción del Insumo", "Marca / Modelo", "Serial CCD", "Serial en Placa", "Estado 'Después' (Campo)"]
        for c_idx, title in enumerate(hdr_titles):
            cell = hdr_row.cells[c_idx]
            cell.text = title
            set_cell_background(cell, "1E3A8A")
            set_cell_margins(cell, top=25, bottom=25, left=30, right=30)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if c_idx in [0, 3, 4] else WD_ALIGN_PARAGRAPH.LEFT
            p.runs[0].font.name = "Arial"
            p.runs[0].font.size = Pt(7.5)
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
                set_cell_margins(cell, top=15, bottom=15, left=25, right=25)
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
                    r.font.size = Pt(7.0)
                    if c_idx == 3:
                        r.font.bold = True
                        r.font.color.rgb = RGBColor(160, 20, 20)
                    else:
                        r.font.color.rgb = RGBColor(40, 45, 50)

        apply_table_col_widths(items_table, col_widths)

        # 4. Observaciones Finales y Diagnóstico de Restablecimiento
        obs_p = doc.add_paragraph()
        obs_p.paragraph_format.space_before = Pt(2)
        obs_p.paragraph_format.space_after = Pt(1)
        r_obs = obs_p.add_run("OBSERVACIONES TÉCNICAS Y CAUSA RAIZ (¿POR QUÉ NO FUNCIONABA Y CUÁL ES EL ESTADO ACTUAL?):")
        r_obs.font.name = "Arial"
        r_obs.font.size = Pt(7.5)
        r_obs.font.bold = True
        r_obs.font.color.rgb = RGBColor(30, 40, 50)

        obs_lines = doc.add_paragraph()
        obs_lines.paragraph_format.space_before = Pt(0)
        obs_lines.paragraph_format.space_after = Pt(1)
        r_lines = obs_lines.add_run(
            "1. _____________________________________________________________________________________________________\n"
            "2. _____________________________________________________________________________________________________"
        )
        r_lines.font.name = "Arial"
        r_lines.font.size = Pt(7.0)
        r_lines.font.color.rgb = RGBColor(120, 130, 140)

        # 5. Firmas 2x2
        firmas_table = doc.add_table(rows=2, cols=2)
        firmas_table.alignment = WD_TABLE_ALIGNMENT.CENTER
        firmas_widths = [Inches(3.85), Inches(3.85)]
        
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
                set_cell_margins(cell, top=10, bottom=10, left=15, right=15)
                for p in cell.paragraphs:
                    p.paragraph_format.space_before = Pt(1)
                    p.paragraph_format.space_after = Pt(1)
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    for r in p.runs:
                        r.font.name = "Arial"
                        r.font.size = Pt(7.0)
                        r.font.color.rgb = RGBColor(50, 60, 70)

        if idx < len(intersecciones) - 1:
            doc.add_page_break()

    out_docx = "/root/hermes-agent/entregables_binarios/Planillas_Campo_Comparativas_Antes_y_Despues_9_Cruces.docx"
    doc.save(out_docx)
    print(f"✅ Documento generado con éxito en: {out_docx}")

    # Subir a Google Drive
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
        "name": "PLANILLAS COMPARATIVAS — ANTES vs. DESPUÉS (9 CRUCES NO FUNCIONALES) — SSI Cali",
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
