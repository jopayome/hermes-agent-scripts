#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
📑 Generador del Informe Ejecutivo Oficial para el Supervisor (Ing. Gustavo Racines)
Tema: Hallazgos Críticos y Conciliación Previa para Recibo de Inventario en Bodega SSI (Lote 2)
Genera el informe formal en formato .docx (Word profesional) y en Markdown para Obsidian.
"""

import sys
import os
import datetime
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import parse_xml, OxmlElement
from docx.oxml.ns import nsdecls, qn

DOCX_OUTPUT = "/root/hermes-agent/INFORME_EJECUTIVO_HALLAZGOS_BODEGA_SSI.docx"
MD_OUTPUT = "/root/hermes-agent/obsidian_vault/02_Contrato_Movilidad/INFORME_EJECUTIVO_HALLAZGOS_BODEGA_SSI.md"

def set_cell_background(cell, fill_hex):
    tcPr = cell._element.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    tcPr = cell._element.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('w:top', top), ('w:bottom', bottom), ('w:left', left), ('w:right', right)]:
        node = OxmlElement(m)
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def construir_docx():
    doc = Document()

    # Configuración de márgenes (Estándar 2.5 cm)
    sections = doc.sections
    for section in sections:
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)

    # Estilos de encabezado
    p_header = doc.add_paragraph()
    p_header.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_inst = p_header.add_run("ALCALDÍA DE SANTIAGO DE CALI\nSECRETARÍA DE MOVILIDAD DISTRITAL\n")
    run_inst.font.name = "Calibri"
    run_inst.font.size = Pt(13)
    run_inst.font.bold = True
    run_inst.font.color.rgb = RGBColor(31, 73, 125)

    run_sub = p_header.add_run("SUBDIRECCIÓN DE MOVILIDAD SOSTENIBLE Y SEGURIDAD VIAL\nÁREA DE SEMAFORIZACIÓN ELECTRÓNICA")
    run_sub.font.name = "Calibri"
    run_sub.font.size = Pt(10)
    run_sub.font.color.rgb = RGBColor(89, 89, 89)

    doc.add_paragraph().paragraph_format.space_after = Pt(6)

    # Título del Memorando / Informe
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_title = p_title.add_run("INFORME TÉCNICO EJECUTIVO DE CONCILIACIÓN PREVIA\nRECEPCIÓN MATERIAL DE INVENTARIO EN BODEGA - PROYECTO SSI (LOTE 2)")
    run_title.font.name = "Calibri"
    run_title.font.size = Pt(12)
    run_title.font.bold = True
    run_title.font.color.rgb = RGBColor(31, 73, 125)

    doc.add_paragraph().paragraph_format.space_after = Pt(12)

    # Cuadro de Metadatos
    t_meta = doc.add_table(rows=5, cols=2)
    t_meta.alignment = WD_TABLE_ALIGNMENT.CENTER
    meta_data = [
        ("PARA:", "Ing. GUSTAVO ADOLFO RACINES PÉREZ - Supervisor Oficial del Contrato"),
        ("DE:", "Ing. JIMMY RICARDO OPAYOME ALVARADO - Contratista Apoyo Técnico (Contrato 4152.010.26.1.946-2026)"),
        ("ASUNTO:", "Dictamen Técnico Previo y Alertas de Discrepancias para Diligencia de Recibo en Bodega (UT SCC SITS 2023 vs. Peritaje CCD)"),
        ("FECHA:", "28 de Septiembre de 2026"),
        ("OBLIGACIONES:", "Obligaciones Contractuales 2, 4 y 7 (Seguimiento SSI, Validación Seriales e Inventarios)")
    ]
    for row_idx, (k, v) in enumerate(meta_data):
        row = t_meta.rows[row_idx]
        cell_k = row.cells[0]
        cell_v = row.cells[1]
        cell_k.width = Inches(1.8)
        cell_v.width = Inches(4.7)
        
        pk = cell_k.paragraphs[0]
        rk = pk.add_run(k)
        rk.font.name = "Calibri"
        rk.font.size = Pt(10)
        rk.font.bold = True
        
        pv = cell_v.paragraphs[0]
        rv = pv.add_run(v)
        rv.font.name = "Calibri"
        rv.font.size = Pt(10)
        
        set_cell_background(cell_k, "F2F2F2")
        set_cell_margins(cell_k, 60, 60, 100, 100)
        set_cell_margins(cell_v, 60, 60, 100, 100)

    doc.add_paragraph().paragraph_format.space_after = Pt(14)

    # 1. OBJETO
    h1 = doc.add_paragraph()
    r_h1 = h1.add_run("1. OBJETO Y ALCANCE")
    r_h1.font.name = "Calibri"
    r_h1.font.size = Pt(11)
    r_h1.font.bold = True
    r_h1.font.color.rgb = RGBColor(31, 73, 125)

    p_obj = doc.add_paragraph()
    p_obj.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_obj.paragraph_format.line_spacing = 1.15
    r_obj = p_obj.add_run(
        "El presente informe tiene por objeto brindar a la Supervisión Técnica del Contrato No. 4152.010.26.1.946-2026 "
        "un análisis técnico de conciliación previo y preventivo ante la diligencia programada para la recepción física de los elementos "
        "e insumos semafóricos ubicados en la bodega del contratista Unión Temporal SCC SITS 2023 (Lote 2 del Sistema de Semaforización Inteligente - SSI). "
        "Este dictamen contrasta la declaración unilateral de inventario suministrada por el contratista en el archivo oficial 'BODEGA.xlsx' "
        "frente a la base de datos maestra y consolidada de peritaje técnico levantada por la Corporación Colombia Digital (CCD) para el Distrito de Santiago de Cali."
    )
    r_obj.font.name = "Calibri"
    r_obj.font.size = Pt(10.5)

    # 2. ANTECEDENTES Y METODOLOGÍA
    h2 = doc.add_paragraph()
    r_h2 = h2.add_run("2. ANTECEDENTES Y METODOLOGÍA DEL CRUCE DE DATOS")
    r_h2.font.name = "Calibri"
    r_h2.font.size = Pt(11)
    r_h2.font.bold = True
    r_h2.font.color.rgb = RGBColor(31, 73, 125)

    p_met = doc.add_paragraph()
    p_met.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_met.paragraph_format.line_spacing = 1.15
    r_met = p_met.add_run(
        "Para garantizar la trazabilidad y la defensa de los intereses técnicos y patrimoniales de la Secretaría de Movilidad, "
        "se cruzaron los 26 ítems declarados por el contratista con el universo de 1.095 registros individualizados que el peritaje de CCD "
        "censó de manera presencial con el código de ubicación 'BODEGA-CALI'. Dicho censo contiene no solamente las cantidades globales, "
        "sino los números de serie de fabricante (digitalizados en la columna de verificación técnica), estados funcionales y notas de avería."
    )
    r_met.font.name = "Calibri"
    r_met.font.size = Pt(10.5)

    # 3. HALLAZGOS CRÍTICOS (ALERTA TEMPRANA)
    h3 = doc.add_paragraph()
    r_h3 = h3.add_run("3. HALLAZGOS CRÍTICOS Y DISCREPANCIAS DE ALTO IMPACTO")
    r_h3.font.name = "Calibri"
    r_h3.font.size = Pt(11)
    r_h3.font.bold = True
    r_h3.font.color.rgb = RGBColor(192, 0, 0)

    # Alerta 1
    p_a1 = doc.add_paragraph()
    p_a1.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    r_a1_t = p_a1.add_run("• Faltante de 1 Cámara ANPR de Detección de Placas (Ítem 4.1.6.4 / Ref: ITS-ENFORC-0001):\n")
    r_a1_t.font.bold = True
    r_a1_t.font.color.rgb = RGBColor(192, 0, 0)
    r_a1_d = p_a1.add_run(
        "El contratista declaró en su archivo la existencia de 20 unidades. No obstante, el peritaje pericial de CCD registró físicamente "
        "21 cámaras Vivotek IP9165LPCV2 con sus respectivos 21 seriales de fábrica. Existe un faltante de 1 cámara de alta gama en la relación del contratista. "
        "Adicionalmente, CCD certificó que los equipos fueron energizados pero NO se pudo validar su operación integral por ausencia de accesorios complementarios. "
        "Recomendación: Exigir la entrega de las 21 unidades completas con su juego de accesorios."
    )
    r_a1_d.font.name = "Calibri"
    r_a1_d.font.size = Pt(10)

    # Alerta 2
    p_a2 = doc.add_paragraph()
    p_a2.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    r_a2_t = p_a2.add_run("• Faltante de 1 Gabinete de Acero Inoxidable para Controlador (Ítem 4.1.3.3 / Ref: SSI-GB-0001):\n")
    r_a2_t.font.bold = True
    r_a2_t.font.color.rgb = RGBColor(192, 0, 0)
    r_a2_d = p_a2.add_run(
        "El contratista reporta 2 gabinetes, mientras que el censo pericial de CCD inventarió 3 gabinetes en BODEGA-CALI. "
        "Se debe requerir la entrega del tercer gabinete físico o la justificación técnica documental de su destino."
    )
    r_a2_d.font.name = "Calibri"
    r_a2_d.font.size = Pt(10)

    # Alerta 3
    p_a3 = doc.add_paragraph()
    p_a3.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    r_a3_t = p_a3.add_run("• Avería Severa en Controlador de Tráfico de 16 Grupos OCIT (Ítem 4.1.3.1 / Serial: 4383):\n")
    r_a3_t.font.bold = True
    r_a3_t.font.color.rgb = RGBColor(192, 0, 0)
    r_a3_d = p_a3.add_run(
        "El contratista relaciona el controlador Cross RS4S como disponible. Sin embargo, en el peritaje de CCD consta expresamente: "
        "'Incompleto: El equipo cuenta con la fuente de poder dañada debido a corto eléctrico, se hizo la prueba de encendido con una fuente alterna'. "
        "Recomendación: No recibir este equipo a satisfacción sin prueba de banco y sin exigir la sustitución o reparación previa de la fuente de poder original por garantía."
    )
    r_a3_d.font.name = "Calibri"
    r_a3_d.font.size = Pt(10)

    # Alerta 4
    p_a4 = doc.add_paragraph()
    p_a4.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    r_a4_t = p_a4.add_run("• Discrepancia Significativa en Postes T2 con Ménsula (Ítems 4.1.4.4, 4.1.4.5 y 4.1.4.6):\n")
    r_a4_t.font.bold = True
    r_a4_t.font.color.rgb = RGBColor(192, 0, 0)
    r_a4_d = p_a4.add_run(
        "El contratista relaciona un total de 26 postes T2 (9 de 4.5m, 13 de 5.5m y 4 de 6.5m), mientras que en el inventario de CCD "
        "únicamente se censaron 10 postes T2 en BODEGA-CALI (4 de 4.5m, 3 de 5.5m y 3 de 6.5m). "
        "Dado que el contratista pretende entregar 16 postes adicionales a los censados por CCD en ese recinto, se debe verificar minuciosamente "
        "si estos corresponden a remanentes de obra, si cumplen las normas ASTM A-500 y si los certificados de galvanizado corresponden al Lote 2."
    )
    r_a4_d.font.name = "Calibri"
    r_a4_d.font.size = Pt(10)

    # Alerta 5
    p_a5 = doc.add_paragraph()
    p_a5.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    r_a5_t = p_a5.add_run("• Mástil T1 Afectado por Siniestro Vial (Ítem 4.1.4.1):\n")
    r_a5_t.font.bold = True
    r_a5_t.font.color.rgb = RGBColor(192, 0, 0)
    r_a5_d = p_a5.add_run(
        "El contratista reporta '20 unidades (1 dañado por siniestro vial, en total serían 21)'. CCD registró 21 postes. "
        "Se debe verificar la gravedad de la deformación estructural del mástil dañado y condicionar su recibo al peritaje de aseguradora o reposición por parte del contratista."
    )
    r_a5_d.font.name = "Calibri"
    r_a5_d.font.size = Pt(10)

    doc.add_paragraph().paragraph_format.space_after = Pt(10)

    # 4. TABLA COMPARATIVA CONSOLIDADA
    h4 = doc.add_paragraph()
    r_h4 = h4.add_run("4. MATRIZ SINTÉTICA DE CONCILIACIÓN (26 ÍTEMS DE BODEGA)")
    r_h4.font.name = "Calibri"
    r_h4.font.size = Pt(11)
    r_h4.font.bold = True
    r_h4.font.color.rgb = RGBColor(31, 73, 125)

    resumen_items = [
        ("4.1.3.1", "Controlador 16 Grupos OCIT", "1", "1", "0", "ALERTA (Fuente en Corto)", "Serial 4383 (Cross RS4S)"),
        ("4.1.3.2", "Controlador 32 Grupos OCIT", "1", "1", "0", "OK", "Serial 4428 (Cross RS4S)"),
        ("4.1.3.3", "Gabinete Acero Inoxidable", "2", "3", "-1", "DISCREPANCIA (Falta 1)", "CCD censó 3 en bodega"),
        ("4.1.3.4", "UPS Online 1 KVA", "4", "4", "0", "OK", "4 seriales APC verificados"),
        ("4.1.3.5", "Switch Industrial Gestionable", "1", "1", "0", "OK", "Serial Kma8516155 (Advantech)"),
        ("4.1.3.6", "Wireless LTE Digi", "1", "1", "0", "OK", "Serial Ix20100908012363"),
        ("4.1.4.1", "Postes Mástil T1 3.8m", "20", "21", "-1", "ALERTA (1 con siniestro)", "1 poste con daño estructural"),
        ("4.1.4.4", "Postes T2 Ménsula 4.5m", "9", "4", "+5", "DISCREPANCIA (Verificar)", "Excedente de 5 postes en reporte"),
        ("4.1.4.5", "Postes T2 Ménsula 5.5m", "13", "3", "+10", "DISCREPANCIA (Verificar)", "Excedente de 10 postes en reporte"),
        ("4.1.4.6", "Postes T2 Ménsula 6.5m", "4", "3", "+1", "DISCREPANCIA (Verificar)", "Excedente de 1 poste en reporte"),
        ("4.1.4.24", "Poste Troncocónico T2 6.5m", "3", "3", "0", "OK", "Completo"),
        ("4.1.4.26", "Poste Metálico Tipo 4", "1", "1", "0", "OK", "Completo"),
        ("4.1.4.8", "Semáforos S1 Vehicular 200mm", "252", "252", "0", "OK (100% Coincidente)", "Reflex OD4162 con seriales"),
        ("4.1.4.9", "Semáforos S1 Vehicular 300mm", "20", "20", "0", "OK (100% Coincidente)", "Completo"),
        ("4.1.4.10", "Semáforos S3 Peatonal 200mm", "249", "249", "0", "OK (100% Coincidente)", "Reflex OD4162"),
        ("4.1.4.11", "Semáforos S4 Bici 200mm", "38", "38", "0", "OK (100% Coincidente)", "Reflex OD4162"),
        ("4.1.4.12", "Mascarillas Módulos 200mm", "179", "179", "0", "OK (100% Coincidente)", "Completo"),
        ("4.1.4.14", "Semáforo Advertencia Amarillo", "1", "1", "0", "OK", "Completo"),
        ("4.1.4.16", "Actuador Peatonal (Braille)", "20", "20", "0", "OK", "Completo"),
        ("4.1.5.2", "Cámaras Monitoreo FLIR", "66", "66", "0", "OK (100% Coincidente)", "Cámaras FLIR diurnas/nocturnas"),
        ("4.1.6.3", "Sensores Bluetooth / WiFi", "10", "10", "0", "OK", "10 seriales Deepblue V2T"),
        ("4.1.6.4", "Cámaras ANPR (Placas)", "20", "21", "-1", "DISCREPANCIA (Falta 1)", "Exigir entrega de 21 unidades"),
        ("4.1.6.5", "Cámaras Robotizadas PTZ", "25", "25", "0", "OK (100% Coincidente)", "25 seriales Vivotek SD9368EHL"),
        ("4.1.7.1", "Transceivers SFP Monomodo", "14", "14", "0", "OK", "Completo"),
        ("4.1.7.2", "Pigtails de Fibra LCS", "153", "153", "0", "OK", "Completo"),
        ("4.1.7.4", "Fibra Óptica OM4 (Carrete)", "1", "1", "0", "OK", "6.000 metros conectorizados")
    ]

    t_rep = doc.add_table(rows=len(resumen_items) + 1, cols=7)
    t_rep.alignment = WD_TABLE_ALIGNMENT.CENTER
    rep_headers = ["Ítem", "Descripción Insumo", "Contr.", "CCD", "Dif.", "Estado / Alerta", "Detalle Técnico"]
    
    for c_idx, h_text in enumerate(rep_headers):
        cell = t_rep.rows[0].cells[c_idx]
        cell.text = h_text
        set_cell_background(cell, "1F497D")
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for r in p.runs:
            r.font.name = "Calibri"
            r.font.size = Pt(9.5)
            r.font.bold = True
            r.font.color.rgb = RGBColor(255, 255, 255)
        set_cell_margins(cell, 80, 80, 80, 80)

    for r_idx, row_vals in enumerate(resumen_items, 1):
        row = t_rep.rows[r_idx]
        for c_idx, val in enumerate(row_vals):
            cell = row.cells[c_idx]
            cell.text = val
            p = cell.paragraphs[0]
            for r in p.runs:
                r.font.name = "Calibri"
                r.font.size = Pt(8.5)
            set_cell_margins(cell, 60, 60, 60, 60)
            
            # Alineaciones
            if c_idx in [0, 2, 3, 4]:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            elif c_idx == 5:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                if "ALERTA" in val or "DISCREPANCIA" in val:
                    set_cell_background(cell, "FCE4D6")
                    for r in p.runs:
                        r.font.bold = True
                        r.font.color.rgb = RGBColor(192, 0, 0)
                else:
                    set_cell_background(cell, "E2EFDA")
                    for r in p.runs:
                        r.font.bold = True
                        r.font.color.rgb = RGBColor(55, 86, 35)

    doc.add_paragraph().paragraph_format.space_after = Pt(14)

    # 5. RECOMENDACIONES TÁCTICAS PARA LA DILIGENCIA
    h5 = doc.add_paragraph()
    r_h5 = h5.add_run("5. RECOMENDACIONES PARA EL ACTA DE RECIBO DEL DÍA LUNES")
    r_h5.font.name = "Calibri"
    r_h5.font.size = Pt(11)
    r_h5.font.bold = True
    r_h5.font.color.rgb = RGBColor(31, 73, 125)

    recs = [
        "1. No suscribir acta de recibo a satisfacción total sin incluir la salvedad expresa sobre el controlador 4.1.3.1 (Serial 4383), exigiendo prueba de banco con fuente de poder reemplazada y garantía técnica vigente.",
        "2. Exigir la entrega material de la cámara ANPR número 21 (Seriales Vivotek peritados por CCD) y del tercer gabinete de controlador.",
        "3. Realizar cotejo presencial mediante pistoleo de los seriales críticos en bodega utilizando la Hoja 2 de la matriz de conciliación anexa.",
        "4. En cuanto a los postes T2 excedentes, verificar si cuentan con las placas de rotulado y certificados de galvanizado que acrediten que son insumos nuevos y no remanentes de otros contratos.",
        "5. Dejar registro fotográfico de alta resolución de las cajas, seriales y embalajes para incorporar como evidencia contractual al Informe de Supervisión de la Cuota correspondiente."
    ]
    for rec in recs:
        p_rec = doc.add_paragraph()
        p_rec.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        r_rec = p_rec.add_run(rec)
        r_rec.font.name = "Calibri"
        r_rec.font.size = Pt(10)

    doc.add_paragraph().paragraph_format.space_after = Pt(25)

    # Firmas
    t_sig = doc.add_table(rows=1, cols=2)
    t_sig.alignment = WD_TABLE_ALIGNMENT.CENTER
    c_s1 = t_sig.rows[0].cells[0]
    c_s2 = t_sig.rows[0].cells[1]
    c_s1.width = Inches(3.2)
    c_s2.width = Inches(3.2)

    p_s1 = c_s1.paragraphs[0]
    p_s1.add_run("Elaboró y Presentó:\n\n\n_____________________________________\n").font.bold = True
    p_s1.add_run("Ing. JIMMY RICARDO OPAYOME ALVARADO\nContratista de Apoyo Técnico a la Supervisión\nC.C. 94.381.543 de Cali\nContrato No. 4152.010.26.1.946-2026")
    for r in p_s1.runs:
        r.font.name = "Calibri"
        r.font.size = Pt(9.5)

    p_s2 = c_s2.paragraphs[0]
    p_s2.add_run("Recibió para Trámite:\n\n\n_____________________________________\n").font.bold = True
    p_s2.add_run("Ing. GUSTAVO ADOLFO RACINES PÉREZ\nSupervisor Oficial del Contrato\nLíder de Semaforización Electrónica\nSecretaría de Movilidad Distrital de Cali")
    for r in p_s2.runs:
        r.font.name = "Calibri"
        r.font.size = Pt(9.5)

    doc.save(DOCX_OUTPUT)
    print(f"✅ Documento Word generado con éxito en: {DOCX_OUTPUT}")

def construir_markdown():
    md = """# 📋 INFORME TÉCNICO EJECUTIVO DE CONCILIACIÓN PREVIA
## RECEPCIÓN MATERIAL DE INVENTARIO EN BODEGA - PROYECTO SSI (LOTE 2)

> **PARA:** Ing. GUSTAVO ADOLFO RACINES PÉREZ - Supervisor Oficial del Contrato  
> **DE:** Ing. JIMMY RICARDO OPAYOME ALVARADO - Contratista Apoyo Técnico (Contrato 4152.010.26.1.946-2026)  
> **FECHA:** 28 de Septiembre de 2026  
> **ASUNTO:** Dictamen Técnico Previo y Alertas de Discrepancias para Diligencia de Recibo en Bodega (UT SCC SITS 2023 vs. Peritaje CCD)  
> **OBLIGACIONES SUSTENTADAS:** Obligaciones 2, 4 y 7 (Seguimiento SSI, Validación de Seriales e Inventarios)

---

### 1. OBJETO Y ALCANCE
El presente informe brinda a la Supervisión Técnica un análisis técnico y preventivo previo a la diligencia programada para la recepción física de los elementos e insumos semafóricos ubicados en la bodega del contratista **Unión Temporal SCC SITS 2023** (Lote 2 del Sistema de Semaforización Inteligente - SSI).

Se contrastó la declaración unilateral de inventario suministrada por el contratista en el archivo oficial `BODEGA.xlsx` frente a la base de datos maestra y consolidada de peritaje técnico levantada por la **Corporación Colombia Digital (CCD)** con el código de ubicación `BODEGA-CALI` (1.095 registros individualizados).

---

### 2. RESUMEN DE HALLAZGOS CRÍTICOS Y DISCREPANCIAS DE ALTO IMPACTO

#### 🚨 1. Faltante de 1 Cámara ANPR (Detección de Placas - Ítem 4.1.6.4 / Ref: ITS-ENFORC-0001)
* **Declaración Contratista:** 20 unidades.
* **Peritaje Oficial CCD:** **21 unidades** (todas con serial de fabricante Vivotek IP9165LPCV2).
* **Dictamen:** Existe un faltante de 1 cámara de alto costo en el reporte del contratista. Además, CCD certificó que los equipos fueron energizados pero **no se pudo validar su operación integral por ausencia de accesorios complementarios**.
* **Acción:** Exigir la entrega de las 21 cámaras completas con sus cables y soportes.

#### 🚨 2. Faltante de 1 Gabinete de Acero Inoxidable (Ítem 4.1.3.3 / Ref: SSI-GB-0001)
* **Declaración Contratista:** 2 gabinetes.
* **Peritaje Oficial CCD:** **3 gabinetes** en `BODEGA-CALI`.
* **Dictamen:** Falta 1 gabinete físico en la entrega del contratista o se debe aportar soporte de su destino.

#### 🚨 3. Daño Severo en Controlador de Tráfico 16 Grupos OCIT (Ítem 4.1.3.1 / Serial: 4383)
* **Declaración Contratista:** Reportado como disponible.
* **Peritaje Oficial CCD:** *«Incompleto: El equipo cuenta con la fuente de poder dañada debido a corto eléctrico, se hizo la prueba de encendido con una fuente alterna»*.
* **Acción:** **No recibir a satisfacción.** Exigir prueba de banco y reemplazo de la fuente original por garantía del fabricante Cross.

#### ⚠️ 4. Discrepancia en Postes T2 con Ménsula (Ítems 4.1.4.4, 4.1.4.5 y 4.1.4.6)
* **Declaración Contratista:** 26 postes T2 (9 de 4.5m, 13 de 5.5m y 4 de 6.5m).
* **Peritaje Oficial CCD:** **10 postes T2** en `BODEGA-CALI` (4 de 4.5m, 3 de 5.5m y 3 de 6.5m).
* **Dictamen:** El contratista pretende entregar 16 postes adicionales a los censados por CCD en ese recinto. Se debe verificar si cuentan con certificados de galvanizado que acrediten que son insumos nuevos y no remanentes de otros proyectos.

#### ⚠️ 5. Mástil T1 con Daño por Siniestro Vial (Ítem 4.1.4.1)
* **Declaración Contratista:** *«20 unidades (1 dañado por siniestro vial, en total serían 21)»*. CCD censó 21.
* **Acción:** Verificar deformación física y condicionar recibo al peritaje de aseguradora.

---

### 3. CUADRO RESUMEN DE CONCILIACIÓN (26 ÍTEMS)

| Ítem | Descripción | Cant. Contr. | Cant. CCD | Dif. | Estado / Alerta | Detalle Técnico |
| :---: | :--- | :---: | :---: | :---: | :---: | :--- |
| **4.1.3.1** | Controlador 16 Grupos OCIT | 1 | 1 | 0 | 🚨 ALERTA | Fuente dañada por corto eléctrico (Serial 4383) |
| **4.1.3.2** | Controlador 32 Grupos OCIT | 1 | 1 | 0 | ✅ OK | Serial 4428 (Cross RS4S) |
| **4.1.3.3** | Gabinete Acero Inoxidable | 2 | 3 | **-1** | 🚨 FALTANTE | CCD censó 3 en bodega |
| **4.1.3.4** | UPS Online 1 KVA | 4 | 4 | 0 | ✅ OK | 4 seriales APC verificados |
| **4.1.3.5** | Switch Industrial Gestionable | 1 | 1 | 0 | ✅ OK | Serial Kma8516155 (Advantech) |
| **4.1.3.6** | Wireless LTE Digi | 1 | 1 | 0 | ✅ OK | Serial Ix20100908012363 |
| **4.1.4.1** | Postes Mástil T1 3.8m | 20 | 21 | **-1** | ⚠️ ALERTA | 1 poste dañado por siniestro vial |
| **4.1.4.4** | Postes T2 Ménsula 4.5m | 9 | 4 | **+5** | ⚠️ DISCREP. | Excedente en reporte contratista |
| **4.1.4.5** | Postes T2 Ménsula 5.5m | 13 | 3 | **+10** | ⚠️ DISCREP. | Excedente en reporte contratista |
| **4.1.4.6** | Postes T2 Ménsula 6.5m | 4 | 3 | **+1** | ⚠️ DISCREP. | Excedente en reporte contratista |
| **4.1.4.8** | Semáforos S1 Vehicular 200mm | 252 | 252 | 0 | ✅ OK | Reflex OD4162 con seriales |
| **4.1.4.9** | Semáforos S1 Vehicular 300mm | 20 | 20 | 0 | ✅ OK | Completo |
| **4.1.4.10**| Semáforos S3 Peatonal 200mm | 249 | 249 | 0 | ✅ OK | Reflex OD4162 |
| **4.1.4.11**| Semáforos S4 Bici 200mm | 38 | 38 | 0 | ✅ OK | Reflex OD4162 |
| **4.1.4.12**| Mascarillas Módulos 200mm | 179 | 179 | 0 | ✅ OK | Completo |
| **4.1.5.2** | Cámaras Monitoreo FLIR | 66 | 66 | 0 | ✅ OK | 66 cámaras FLIR |
| **4.1.6.3** | Sensores Bluetooth / WiFi | 10 | 10 | 0 | ✅ OK | 10 seriales Deepblue V2T |
| **4.1.6.4** | Cámaras ANPR (Placas) | 20 | 21 | **-1** | 🚨 FALTANTE | Exigir entrega de 21 unidades |
| **4.1.6.5** | Cámaras Robotizadas PTZ | 25 | 25 | 0 | ✅ OK | 25 seriales Vivotek SD9368EHL |
| **4.1.7.1** | Transceivers SFP Monomodo | 14 | 14 | 0 | ✅ OK | Completo |
| **4.1.7.2** | Pigtails de Fibra LCS | 153 | 153 | 0 | ✅ OK | Completo |
| **4.1.7.4** | Fibra Óptica OM4 (Carrete) | 1 | 1 | 0 | ✅ OK | 6.000 metros conectorizados |

---

### 4. RECOMENDACIONES TÁCTICAS PARA LA DILIGENCIA
1. **Acta con Salvedades:** No firmar recibo a satisfacción total sin incluir la salvedad expresa sobre el controlador 4.1.3.1 (fuente dañada), exigiendo prueba de banco y reposición por garantía.
2. **Exigencia de Faltantes:** Exigir en sitio la entrega de la cámara ANPR número 21 y el tercer gabinete registrado por CCD.
3. **Pistoleo de Seriales:** Cotejar presencialmente los seriales de los equipos críticos con la Hoja 2 de la matriz de conciliación.
4. **Registro Fotográfico:** Tomar evidencia fotográfica de alta resolución de números de serie, placas y estado de embalajes para adjuntar al informe mensual de supervisión.

---
**Ing. JIMMY RICARDO OPAYOME ALVARADO**  
Contratista de Apoyo Técnico a la Supervisión  
C.C. 94.381.543 de Cali | Contrato No. 4152.010.26.1.946-2026
"""
    os.makedirs(os.path.dirname(MD_OUTPUT), exist_ok=True)
    with open(MD_OUTPUT, "w", encoding="utf-8") as f:
        f.write(md)
    print(f"✅ Informe Markdown generado con éxito en: {MD_OUTPUT}")

if __name__ == "__main__":
    construir_docx()
    construir_markdown()
