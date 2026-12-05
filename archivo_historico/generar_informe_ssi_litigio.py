#!/usr/bin/env python3
"""
Genera el informe ejecutivo de 1 página en formato Word (.docx):
ESTADO DEL PROCESO SSI, LITIGIO JUDICIAL Y CONDICIONAMIENTO PARA NUEVAS INTERSECCIONES INTELIGENTES (2024-2027).
Destino: /root/hermes-agent/entregables_binarios/
"""

import os
import docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

def create_document():
    doc = Document()
    
    # Page setup - Letter, compact margins for strictly 1 single page
    section = doc.sections[0]
    section.page_width = Inches(8.5)
    section.page_height = Inches(11.0)
    section.top_margin = Inches(0.55)
    section.bottom_margin = Inches(0.55)
    section.left_margin = Inches(0.7)
    section.right_margin = Inches(0.7)
    
    # Configure base style
    normal_style = doc.styles['Normal']
    normal_style.font.name = 'Calibri'
    normal_style.font.size = Pt(9.0)
    normal_style.font.color.rgb = RGBColor(0x22, 0x22, 0x22)
    normal_style.paragraph_format.line_spacing = 1.08
    normal_style.paragraph_format.space_after = Pt(2.5)
    normal_style.paragraph_format.space_before = Pt(0)
    
    def set_cell_background(cell, fill_hex):
        tcPr = cell._tc.get_or_add_tcPr()
        shd = parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="{fill_hex}"/>')
        tcPr.append(shd)

    def set_cell_margins(cell, top=60, bottom=60, left=100, right=100):
        tcPr = cell._tc.get_or_add_tcPr()
        tcMar = parse_xml(
            f'<w:tcMar {nsdecls("w")}>'
            f'<w:top w:w="{top}" w:type="dxa"/>'
            f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
            f'<w:left w:w="{left}" w:type="dxa"/>'
            f'<w:right w:w="{right}" w:type="dxa"/>'
            f'</w:tcMar>'
        )
        tcPr.append(tcMar)

    def set_cell_border(cell, **kwargs):
        """
        kwargs: top, bottom, left, right
        values: dict(val='single', sz='12', color='1B365D')
        """
        tcPr = cell._tc.get_or_add_tcPr()
        tcBorders = parse_xml(f'<w:tcBorders {nsdecls("w")}/>')
        for edge in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
            edge_data = kwargs.get(edge)
            if edge_data:
                tag = f'<w:{edge} {nsdecls("w")} w:val="{edge_data.get("val","single")}" w:sz="{edge_data.get("sz","4")}" w:space="0" w:color="{edge_data.get("color","auto")}"/>'
                tcBorders.append(parse_xml(tag))
            else:
                tag = f'<w:{edge} {nsdecls("w")} w:val="none"/>'
                tcBorders.append(parse_xml(tag))
        tcPr.append(tcBorders)

    # 1. HEADER BANNER TABLE
    header_table = doc.add_table(rows=1, cols=1)
    header_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    header_table.autofit = False
    
    cell_hdr = header_table.cell(0, 0)
    cell_hdr.width = Inches(7.1)
    set_cell_background(cell_hdr, "1B365D")  # Dark Institutional Navy
    set_cell_margins(cell_hdr, top=100, bottom=100, left=150, right=150)
    
    p_hdr = cell_hdr.paragraphs[0]
    p_hdr.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_hdr.paragraph_format.space_before = Pt(0)
    p_hdr.paragraph_format.space_after = Pt(1)
    r_hdr1 = p_hdr.add_run("ALCALDÍA DE SANTIAGO DE CALI | SECRETARÍA DE MOVILIDAD DISTRITAL\n")
    r_hdr1.bold = True
    r_hdr1.font.size = Pt(9.5)
    r_hdr1.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    
    r_hdr2 = p_hdr.add_run("SUBSECRETARÍA DE SERVICIOS DE MOVILIDAD — SUPERVISIÓN TÉCNICA DE SEMAFORIZACIÓN\n")
    r_hdr2.bold = True
    r_hdr2.font.size = Pt(8.5)
    r_hdr2.font.color.rgb = RGBColor(0xE2, 0xE8, 0xF0)

    r_hdr3 = p_hdr.add_run("MEMORANDO TÉCNICO-JURÍDICO INFORMATIVO — INFORME EJECUTIVO DE VIABILIDAD")
    r_hdr3.bold = False
    r_hdr3.font.size = Pt(8.0)
    r_hdr3.font.color.rgb = RGBColor(0x94, 0xA3, 0xB8)

    # Space after header table
    p_spacer = doc.add_paragraph()
    p_spacer.paragraph_format.space_before = Pt(3)
    p_spacer.paragraph_format.space_after = Pt(3)
    p_spacer.paragraph_format.line_spacing = 1.0

    # 2. METADATA TABLE
    meta_table = doc.add_table(rows=4, cols=2)
    meta_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    meta_table.autofit = False
    
    meta_data = [
        ("FECHA:", "27 de noviembre de 2026"),
        ("PARA:", "Equipo Directivo y Técnico — Secretaría de Movilidad Distrital"),
        ("DE:", "Jimmy Opayome — Apoyo a la Supervisión Técnica (Contrato No. 4152.010.26.1.2042-2026)"),
        ("ASUNTO:", "ESTADO LITIGIOSO DEL SISTEMA DE SEMAFORIZACIÓN INTELIGENTE (SSI) Y CONDICIONAMIENTO INELUDIBLE PARA NUEVAS INTERSECCIONES (2024–2027)")
    ]
    
    col_widths = [Inches(1.0), Inches(6.1)]
    for i, (label, val) in enumerate(meta_data):
        row = meta_table.rows[i]
        
        c0 = row.cells[0]
        c0.width = col_widths[0]
        set_cell_background(c0, "F1F5F9")
        set_cell_margins(c0, top=30, bottom=30, left=60, right=60)
        p0 = c0.paragraphs[0]
        p0.paragraph_format.space_after = Pt(0)
        p0.paragraph_format.space_before = Pt(0)
        r0 = p0.add_run(label)
        r0.bold = True
        r0.font.size = Pt(8.5)
        r0.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)
        
        c1 = row.cells[1]
        c1.width = col_widths[1]
        set_cell_background(c1, "FFFFFF" if i%2==0 else "F8FAFC")
        set_cell_margins(c1, top=30, bottom=30, left=60, right=60)
        p1 = c1.paragraphs[0]
        p1.paragraph_format.space_after = Pt(0)
        p1.paragraph_format.space_before = Pt(0)
        r1 = p1.add_run(val)
        if i == 3:
            r1.bold = True
            r1.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)
        else:
            r1.font.color.rgb = RGBColor(0x33, 0x41, 0x55)
        r1.font.size = Pt(8.5)
        
        border_cfg = dict(val='single', sz='2', color='CBD5E1')
        set_cell_border(c0, bottom=border_cfg, top=border_cfg, left=border_cfg, right=border_cfg)
        set_cell_border(c1, bottom=border_cfg, top=border_cfg, left=border_cfg, right=border_cfg)

    # Helper for Section Titles
    def add_section_header(title):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(5)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(title)
        run.bold = True
        run.font.size = Pt(9.5)
        run.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)

    # 3. SECTIONS
    
    # SECTION 1
    add_section_header("1. ANTECEDENTES Y ESTADO CRÍTICO DE LOS CONTRATOS SSI (2023)")
    p_sec1 = doc.add_paragraph()
    p_sec1.paragraph_format.space_after = Pt(3)
    p_sec1.paragraph_format.line_spacing = 1.08
    r_sec1 = p_sec1.add_run(
        "El proyecto del Sistema de Semaforización Inteligente (SSI) fue contratado en 2023 a través de dos componentes interdependientes: "
        "el Lote 1 (Contrato No. 4152.010.26.1.002.2023 con UT Andina Cali, por $5.697 millones) para la solución de control adaptativo (SCA), y "
        "el Lote 2 (Contrato No. 4152.010.26.1.003.2023 con UT SCC-SITS 2023, por $38.063 millones) para el suministro e instalación de infraestructura física y lógica en 50 intersecciones. "
        "Pese a que el Distrito desembolsó $4.991 millones (>85%) en el Lote 1 y $30.693 millones (80,64%) en el Lote 2, al vencimiento definitivo del plazo de ejecución contractual (abril de 2025) "
    )
    r_sec1_bold = p_sec1.add_run("ninguno de los dos contratos cuenta con recibo a satisfacción (0% recibido formalmente). ")
    r_sec1_bold.bold = True
    p_sec1.add_run(
        "El colapso técnico derivó de la incompatibilidad insalvable bajo protocolo OCIT-C con la central maestra SCALA (Yunex), "
        "incompatibilidades de hardware en nodos de fibra óptica y fallas graves de integración intercontractual asignadas como riesgo contractual exclusivo a los proponentes."
    )

    # SECTION 2
    add_section_header("2. CONTROVERSIA JUDICIAL EN CURSO ANTE EL TRIBUNAL ADMINISTRATIVO")
    p_sec2 = doc.add_paragraph()
    p_sec2.paragraph_format.space_after = Pt(3)
    p_sec2.paragraph_format.line_spacing = 1.08
    p_sec2.add_run(
        "Ante la imposibilidad de recibir a satisfacción y el fracaso de los acuerdos de liquidación bilateral, el Distrito de Santiago de Cali radicó demandas contencioso-administrativas de "
    )
    r_sec2_dem = p_sec2.add_run("Controversias Contractuales el 10 de diciembre de 2025 ante el Tribunal Administrativo del Valle del Cauca: ")
    r_sec2_dem.bold = True
    p_sec2.add_run(
        "(i) Radicado 76001-2333-000-2025-00859-00 contra UT Andina Cali (con reforma de demanda admitida y dictamen pericial de la Corporación Colombia Digital aportado); y "
        "(ii) Radicado 76001-2333-000-2025-00858-00 contra UT SCC-SITS 2023 (en trámite procesal de excepciones y reposición). "
        "En este marco litigioso, el contratista del Lote 2 pretende el reconocimiento de sobrecostos por "
    )
    r_sec2_pret = p_sec2.add_run("$3.918.394.037 ")
    r_sec2_pret.bold = True
    p_sec2.add_run(
        "por supuesta mayor permanencia en obra, pretensión rechazada por el Distrito al fundamentarse la no recepción en incumplimientos técnicos probados y no en mora administrativa."
    )

    # SECTION 3 - CALLOUT / HIGHLIGHT BOX
    add_section_header("3. IMPEDIMENTO JURÍDICO Y TÉCNICO PARA NUEVAS INTERSECCIONES INTELIGENTES (2024–2027)")
    
    callout_table = doc.add_table(rows=1, cols=1)
    callout_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    callout_table.autofit = False
    c_box = callout_table.cell(0, 0)
    c_box.width = Inches(7.1)
    set_cell_background(c_box, "FEF2F2")  # Light Red / Amber Warning tint
    set_cell_margins(c_box, top=60, bottom=60, left=100, right=100)
    border_alert = dict(val='single', sz='8', color='DC2626')
    set_cell_border(c_box, left=border_alert, top=dict(val='none'), right=dict(val='none'), bottom=dict(val='none'))
    
    p_box = c_box.paragraphs[0]
    p_box.paragraph_format.space_before = Pt(0)
    p_box.paragraph_format.space_after = Pt(0)
    p_box.paragraph_format.line_spacing = 1.05
    r_box_t = p_box.add_run("RESTRICCIÓN LEGAL Y FISCAL PERENTORIA:\n")
    r_box_t.bold = True
    r_box_t.font.size = Pt(8.5)
    r_box_t.font.color.rgb = RGBColor(0x99, 0x1B, 0x1B)
    
    r_box_b = p_box.add_run(
        "Mientras subsistan los procesos judiciales en el Tribunal y no se haya liquidado formalmente la relación jurídica y patrimonial "
        "de los contratos de 2023 (art. 11 Ley 1150 de 2007), la Secretaría de Movilidad se encuentra legal, técnica y financieramente impedida "
        "para contratar, instalar o desplegar nuevas fases de semaforización inteligente durante la vigencia del Plan de Desarrollo 2024–2027, "
        "en virtud de los siguientes principios de derecho público y gestión fiscal:"
    )
    r_box_b.font.size = Pt(8.2)
    r_box_b.font.color.rgb = RGBColor(0x7F, 0x1D, 0x1D)

    # Bullet points of impediment
    bullets = [
        ("Preservación de la Cadena de Custodia y Acervo Probatorio Judicial: ",
         "Los elementos físicos y tecnológicos instalados en vía pública (controladores Cross/Swarco, cámaras FLIR, canalizaciones y enlaces de fibra) constituyen evidencia pericial directa 'sub iudice'. Cualquier intervención técnica, desmonte, sustitución o empalme tecnológico alteraría las condiciones materiales objeto de litigio, generando la pérdida de prueba judicial y afectando la defensa patrimonial del Distrito."),
        
        ("Riesgo Fiscal por Doble Imputación Presupuestal y Vicio de Garantías: ",
         "Comprometer recursos de la vigencia 2024–2027 sobre nodos semafóricos que ya cuentan con pagos certificados del erario por más de $35.685 millones sin haber sido liquidados configuraría presunta duplicidad presupuestal y detrimento patrimonial. Asimismo, superponer tecnologías de terceros extinguiría de inmediato las pólizas de estabilidad y cumplimiento amparadas judicialmente."),
         
        ("Falta de Titularidad Patrimonial Saneada de los Bienes: ",
         "Al no existir acta de recibo final ni acto administrativo de liquidación ejecutoriado, el Distrito no ostenta la titularidad física ni jurídica plena sobre los sistemas, imposibilitando la expedición de certificados de viabilidad técnica para nuevas contrataciones de igual objeto en dichos corredores.")
    ]
    
    for b_title, b_desc in bullets:
        bp = doc.add_paragraph()
        bp.paragraph_format.space_before = Pt(1.5)
        bp.paragraph_format.space_after = Pt(1.5)
        bp.paragraph_format.left_indent = Inches(0.2)
        bp.paragraph_format.line_spacing = 1.05
        
        r_bullet = bp.add_run("• ")
        r_bullet.bold = True
        r_bullet.font.size = Pt(8.5)
        r_bullet.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)
        
        r_btitle = bp.add_run(b_title)
        r_btitle.bold = True
        r_btitle.font.size = Pt(8.2)
        r_btitle.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)
        
        r_bdesc = bp.add_run(b_desc)
        r_bdesc.font.size = Pt(8.2)
        r_bdesc.font.color.rgb = RGBColor(0x33, 0x41, 0x55)

    # SECTION 4
    add_section_header("4. ESTRATEGIA INSTITUCIONAL VIGENTE Y CONCLUSIÓN")
    p_sec4 = doc.add_paragraph()
    p_sec4.paragraph_format.space_after = Pt(4)
    p_sec4.paragraph_format.line_spacing = 1.08
    p_sec4.add_run(
        "En estricta observancia de los principios de responsabilidad, legalidad y planeación, la directriz institucional de la Secretaría de Movilidad para el cuatrienio 2024–2027 consiste en: "
        "(1) Culminar la verificación técnica en campo (conforme al Oficio Rector No. 202641520200032371 y Actas Consolidadas 086 y 095) para establecer el inventario físico real y soportar la liquidación en derecho; "
        "(2) Blindar la defensa jurídica distrital ante el Tribunal para salvaguardar los recursos públicos y rechazar pretensiones de sobrecostos infundadas; y "
        "(3) Garantizar la continuidad operativa de los 523 cruces semafóricos de la ciudad mediante el esquema integral de mantenimiento preventivo y correctivo con el operador de servicios públicos "
    )
    r_sec4_enruta = p_sec4.add_run("EnRuta SAS ESP (Contrato No. 4152.010.26.1.1668-2026), ")
    r_sec4_enruta.bold = True
    p_sec4.add_run(
        "el cual preserva el servicio de movilidad sin asumir riesgos litigiosos del SSI 2023. "
    )
    r_concl_bold = p_sec4.add_run(
        "En conclusión: el avance hacia nuevas intersecciones inteligentes queda jurídicamente suspendido y condicionado a la terminación judicial o saneamiento liquidatorio pleno del litigio actual."
    )
    r_concl_bold.bold = True

    # 4. SIGNATURE BLOCK
    p_sig = doc.add_paragraph()
    p_sig.paragraph_format.space_before = Pt(8)
    p_sig.paragraph_format.space_after = Pt(0)
    p_sig.paragraph_format.line_spacing = 1.05
    p_sig.paragraph_format.keep_with_next = True
    
    r_sig1 = p_sig.add_run("JIMMY OPAYOME\n")
    r_sig1.bold = True
    r_sig1.font.size = Pt(8.5)
    r_sig1.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)
    
    r_sig2 = p_sig.add_run(
        "Contratista de Apoyo a la Supervisión Técnica — Contrato No. 4152.010.26.1.2042-2026\n"
        "Subsecretaría de Servicios de Movilidad | Secretaría de Movilidad Distrital de Santiago de Cali"
    )
    r_sig2.font.size = Pt(7.8)
    r_sig2.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)

    # Save to binary output dir
    output_dir = "/root/hermes-agent/entregables_binarios"
    os.makedirs(output_dir, exist_ok=True)
    filename = "Informe_Ejecutivo_Estado_Litigioso_SSI_2024_2027.docx"
    output_path = os.path.join(output_dir, filename)
    doc.save(output_path)
    print(f"Documento generado exitosamente en: {output_path}")
    return output_path

if __name__ == "__main__":
    create_document()
