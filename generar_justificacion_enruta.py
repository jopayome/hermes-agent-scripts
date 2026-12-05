#!/usr/bin/env python3
"""
Genera el documento Word (.docx):
JUSTIFICACIÓN TÉCNICA ROBUSTA PARA LA CONTRATACIÓN DE ENRUTA (CONTRATO NO. 4152.010.26.1.1668-2026)
Modelo de Gerencia Integral frente al modelo previo fragmentado, obsolescencia, base de datos unificada,
laboratorio electrónico y capacidad de reacción 24/7.
Destino: /root/hermes-agent/entregables_binarios/Justificacion_Tecnica_Contrato_Enruta_1668.docx
"""

import os
import docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import parse_xml, OxmlElement
from docx.oxml.ns import qn, nsdecls

def create_justificacion_enruta():
    doc = Document()
    
    # Page setup - Standard Letter (8.5 x 11 in) with 1 inch (2.54 cm) margins
    for section in doc.sections:
        section.page_width = Inches(8.5)
        section.page_height = Inches(11.0)
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)
        
        # Add footer with page numbering and institutional text
        footer = section.footer
        p_foot = footer.paragraphs[0]
        p_foot.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        r_foot = p_foot.add_run(
            "Secretaría de Movilidad Distrital de Santiago de Cali | Justificación Técnica Contrato No. 4152.010.26.1.1668-2026 (ENRUTA)"
        )
        r_foot.font.name = 'Calibri'
        r_foot.font.size = Pt(8.0)
        r_foot.font.color.rgb = RGBColor(0x94, 0xA3, 0xB8)
        
    # Styles configuration
    styles = doc.styles
    normal_style = styles['Normal']
    normal_style.font.name = 'Calibri'
    normal_style.font.size = Pt(10.0)
    normal_style.font.color.rgb = RGBColor(0x22, 0x22, 0x22)
    normal_style.paragraph_format.line_spacing = 1.15
    normal_style.paragraph_format.space_after = Pt(4.0)
    normal_style.paragraph_format.space_before = Pt(0)
    
    def set_cell_background(cell, fill_hex):
        tcPr = cell._tc.get_or_add_tcPr()
        shd = parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="{fill_hex}"/>')
        tcPr.append(shd)

    def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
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

    def set_cell_borders(cell, top=None, bottom=None, left=None, right=None):
        tcPr = cell._tc.get_or_add_tcPr()
        tcBorders = parse_xml(f'<w:tcBorders {nsdecls("w")}/>')
        for edge, data in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
            if data:
                tag = f'<w:{edge} {nsdecls("w")} w:val="{data.get("val","single")}" w:sz="{data.get("sz","4")}" w:space="0" w:color="{data.get("color","auto")}"/>'
                tcBorders.append(parse_xml(tag))
            else:
                tag = f'<w:{edge} {nsdecls("w")} w:val="none"/>'
                tcBorders.append(parse_xml(tag))
        tcPr.append(tcBorders)

    def add_callout(text, bold_prefix="", alert_type="info"):
        tbl = doc.add_table(rows=1, cols=1)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        tbl.autofit = False
        c = tbl.cell(0, 0)
        c.width = Inches(6.5)
        
        bg_color = "F8FAFC" if alert_type == "info" else ("FEF2F2" if alert_type == "danger" else "F0FDF4")
        border_color = "1B365D" if alert_type == "info" else ("DC2626" if alert_type == "danger" else "16A34A")
        
        set_cell_background(c, bg_color)
        set_cell_margins(c, top=100, bottom=100, left=150, right=150)
        set_cell_borders(c, left=dict(val='single', sz='16', color=border_color))
        
        p = c.paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.12
        if bold_prefix:
            r_b = p.add_run(bold_prefix + " ")
            r_b.bold = True
            r_b.font.size = Pt(9.5)
            r_b.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D) if alert_type == "info" else (RGBColor(0x99, 0x1B, 0x1B) if alert_type == "danger" else RGBColor(0x16, 0x65, 0x34))
        r_t = p.add_run(text)
        r_t.font.size = Pt(9.5)
        r_t.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)
        
        p_sp = doc.add_paragraph()
        p_sp.paragraph_format.space_before = Pt(3)
        p_sp.paragraph_format.space_after = Pt(3)

    def add_heading_1(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(14)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(text)
        r.bold = True
        r.font.size = Pt(13.0)
        r.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)

    def add_heading_2(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(text)
        r.bold = True
        r.font.size = Pt(11.0)
        r.font.color.rgb = RGBColor(0x25, 0x63, 0xEB)

    def add_bullet(title, desc):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.25)
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing = 1.12
        
        r_mark = p.add_run("▪  ")
        r_mark.bold = True
        r_mark.font.size = Pt(9.5)
        r_mark.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)
        
        r_title = p.add_run(title + ": ")
        r_title.bold = True
        r_title.font.size = Pt(10.0)
        r_title.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)
        
        r_desc = p.add_run(desc)
        r_desc.font.size = Pt(10.0)
        r_desc.font.color.rgb = RGBColor(0x33, 0x41, 0x55)

    # ==================== 1. INSTITUTIONAL HEADER TABLE ====================
    hdr_table = doc.add_table(rows=1, cols=1)
    hdr_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr_table.autofit = False
    c_hdr = hdr_table.cell(0, 0)
    c_hdr.width = Inches(6.5)
    set_cell_background(c_hdr, "1B365D")
    set_cell_margins(c_hdr, top=140, bottom=140, left=180, right=180)
    
    p_h = c_hdr.paragraphs[0]
    p_h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_h.paragraph_format.space_before = Pt(0)
    p_h.paragraph_format.space_after = Pt(2)
    r_h1 = p_h.add_run("ALCALDÍA DE SANTIAGO DE CALI | SECRETARÍA DE MOVILIDAD DISTRITAL\n")
    r_h1.bold = True
    r_h1.font.size = Pt(11.0)
    r_h1.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    
    r_h2 = p_h.add_run("SUBSECRETARÍA DE SERVICIOS DE MOVILIDAD — SUPERVISIÓN TÉCNICA DE SEMAFORIZACIÓN\n")
    r_h2.bold = True
    r_h2.font.size = Pt(9.5)
    r_h2.font.color.rgb = RGBColor(0xE2, 0xE8, 0xF0)
    
    r_h3 = p_h.add_run("DOCUMENTO TÉCNICO DE JUSTIFICACIÓN, CONVENIENCIA Y NECESIDAD INSTITUCIONAL")
    r_h3.bold = False
    r_h3.font.size = Pt(8.5)
    r_h3.font.color.rgb = RGBColor(0x94, 0xA3, 0xB8)
    
    p_sp = doc.add_paragraph()
    p_sp.paragraph_format.space_before = Pt(4)
    p_sp.paragraph_format.space_after = Pt(4)

    # ==================== 2. METADATA IDENTIFICATION TABLE ====================
    meta_table = doc.add_table(rows=6, cols=2)
    meta_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    meta_table.autofit = False
    
    meta_rows = [
        ("REFERENCIA CONTRACTUAL:", "Contrato Interadministrativo No. 4152.010.26.1.1668-2026 (Proceso No. 4152.010.32.1.1668-2026)"),
        ("ACTO ADMINISTRATIVO:", "Resolución de Justificación No. 4152.010.21.0.4353 del 23 de septiembre de 2026"),
        ("PARTES INTERVINIENTES:", "Distrito Especial de Santiago de Cali (Secretaría de Movilidad) y Centro de Diagnóstico Automotor del Valle Ltda. (CDAV / ENRUTA SAS ESP — Aliado Operativo ESU)"),
        ("VALOR TOTAL:", "$23.743.672.363 COP (Recursos Administrados: $22.110.992.363 | Cuota de Gerencia: $1.632.680.000)"),
        ("FECHA Y LUGAR:", "Santiago de Cali, 27 de noviembre de 2026"),
        ("ELABORADO POR:", "Jimmy Opayome — Apoyo Técnico Especializado a la Supervisión (Contrato No. 4152.010.26.1.2042-2026)")
    ]
    
    col_w = [Inches(1.8), Inches(4.7)]
    for idx, (label, val) in enumerate(meta_rows):
        row = meta_table.rows[idx]
        c0, c1 = row.cells[0], row.cells[1]
        c0.width, c1.width = col_w[0], col_w[1]
        
        set_cell_background(c0, "F1F5F9")
        set_cell_background(c1, "FFFFFF" if idx % 2 == 0 else "F8FAFC")
        set_cell_margins(c0, top=40, bottom=40, left=80, right=80)
        set_cell_margins(c1, top=40, bottom=40, left=80, right=80)
        
        p0 = c0.paragraphs[0]
        p0.paragraph_format.space_before = Pt(0)
        p0.paragraph_format.space_after = Pt(0)
        r0 = p0.add_run(label)
        r0.bold = True
        r0.font.size = Pt(8.5)
        r0.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)
        
        p1 = c1.paragraphs[0]
        p1.paragraph_format.space_before = Pt(0)
        p1.paragraph_format.space_after = Pt(0)
        r1 = p1.add_run(val)
        r1.font.size = Pt(8.5)
        r1.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)
        if idx in (0, 3):
            r1.bold = True
            
        b_cfg = dict(val='single', sz='2', color='CBD5E1')
        set_cell_borders(c0, top=b_cfg, bottom=b_cfg, left=b_cfg, right=b_cfg)
        set_cell_borders(c1, top=b_cfg, bottom=b_cfg, left=b_cfg, right=b_cfg)

    # Document Title
    p_t = doc.add_paragraph()
    p_t.paragraph_format.space_before = Pt(12)
    p_t.paragraph_format.space_after = Pt(6)
    p_t.paragraph_format.keep_with_next = True
    r_t = p_t.add_run("JUSTIFICACIÓN TÉCNICA ROBUSTA PARA EL MODELO DE GERENCIA INTEGRAL DE LA RED SEMAFÓRICA DE SANTIAGO DE CALI")
    r_t.bold = True
    r_t.font.size = Pt(12.5)
    r_t.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)

    # ==================== 1. INTRODUCCIÓN Y OBJETO ====================
    add_heading_1("1. INTRODUCCIÓN, OBJETO Y CONTEXTO DISTRITAL")
    
    p = doc.add_paragraph()
    p.add_run(
        "El presente documento técnico expone y fundamenta la justificación técnica, operativa y de conveniencia pública que sustenta "
        "la estructuración y ejecución del Contrato Interadministrativo No. 4152.010.26.1.1668-2026, suscrito entre la Secretaría de Movilidad "
        "Distrital y el Centro de Diagnóstico Automotor del Valle Ltda. (CDAV / ENRUTA SAS ESP, en articulación con la Empresa para la Seguridad y "
        "Soluciones Urbanas - ESU). El objeto contractual consiste en aunar esfuerzos técnicos, administrativos y financieros para ejecutar la "
        "gerencia integral, administración, operación y mantenimiento correctivo, preventivo y recuperativo del sistema de semaforización del "
        "Distrito Especial de Santiago de Cali."
    )
    
    p2 = doc.add_paragraph()
    p2.add_run(
        "La semaforización electrónica en un distrito de más de 2,3 millones de habitantes y un parque automotor superior a 800.000 vehículos "
        "no constituye una simple infraestructura electrotécnica de soporte, sino un servicio público esencial directamente vinculado a la "
        "preservación de la vida, la integridad física de los actores viales y la eficiencia socioeconómica del transporte urbano. La decisión de "
        "abandonar el esquema histórico de contratación fragmentada y transitar hacia un Modelo de Gerencia Integral responde a un imperativo "
        "técnico insoslayable: superar la vulnerabilidad crítica de una red semafórica con más de 30 años de obsolescencia acumulada, mitigar el "
        "impacto de recurrentes contingencias climáticas y actos de vandalismo, y dotar a la ciudad de una estructura operativa capaz de responder "
        "las 24 horas del día, los 365 días del año."
    )

    add_callout(
        "La Gerencia Integral adoptada mediante el Contrato No. 1668-2026 unifica en un solo operador público especializado la responsabilidad "
        "técnica de punta a punta (AOM: Administración, Operación y Mantenimiento) sobre las 523 intersecciones de la ciudad, separando tajantemente "
        "los recursos administrados de inversión de la cuota fija de gestión atada a estrictos Acuerdos de Nivel de Servicio (ANS).",
        "PRINCIPIO RECTOR:",
        "info"
    )

    # ==================== 2. MODELO FRAGMENTADO VS GERENCIA INTEGRAL ====================
    add_heading_1("2. ANÁLISIS CRÍTICO: MODELO PREVIO FRAGMENTADO VS. MODELO DE GERENCIA INTEGRAL")
    
    p = doc.add_paragraph()
    p.add_run(
        "Durante décadas, la gestión semafórica en Santiago de Cali operó bajo un esquema atomizado y fragmentado, caracterizado por la "
        "coexistencia de múltiples contratos aislados, intervenciones descoordinadas y una dispersión administrativa que colapsaba la efectividad "
        "de la autoridad de tránsito. El diagnóstico riguroso de este esquema previo evidencia sus fallas estructurales:"
    )

    add_bullet(
        "Dispersión y Desarticulación Contractual",
        "El Distrito suscribía contratos separados para el suministro de materiales (cables, postes, lámparas), contratos por horas para alquiler "
        "de camiones canasta, contratos independientes para licencias y soporte de software de centrales (SCALA, RTS), y contratos de obra civil "
        "menor. La falta de alineación entre estas piezas impedía sincronizar oportunamente la solución de una avería: se disponía de cuadrillas "
        "pero faltaban repuestos, o se tenían suministros pero no se contaba con equipo de alturas o personal de ingeniería."
    )
    add_bullet(
        "Dilución de Responsabilidades ('Síndrome de la Culpa Compartida')",
        "Ante la caída recurrente de intersecciones críticas, los diferentes contratistas eludían sus garantías atribuyendo la falla al eslabón "
        "vecino: el proveedor de software culpaba a los enlaces de telecomunicaciones, el contratista de comunicaciones responsabilizaba al "
        "cableado eléctrico o a las acometidas de EMCALI, el instalador de campo alegaba mala calidad de los componentes suministrados, y el "
        "fabricante rechazaba reclamos aduciendo perturbaciones de voltaje o manipulación de terceros. Esta fragmentación dejaba a la Secretaría "
        "sin un responsable jurídico directo y a la ciudadanía sumida en el caos vial."
    )
    add_bullet(
        "Ventana Horaria Restringida e Inexistencia de Reacción 24/7",
        "Las cuadrillas operativas dependían de jornadas administrativas rígidas de lunes a viernes en horario diurno (8:00 a 17:00). Las averías "
        "ocurridas en horarios nocturnos, fines de semana, festivos o durante aguaceros torrenciales permanecían desatendidas durante 12, 24 y "
        "hasta 72 horas continuas, obligando a destinar al cuerpo de Agentes de Tránsito a tareas de regulación manual en lugar de fiscalización "
        "y control preventivo."
    )
    add_bullet(
        "Cultura de Reposición Ciega y Destrucción de Valor",
        "Al carecer de un laboratorio electrónico formal y con tecnología homologada, cualquier módulo, tarjeta electrónica de potencia o CPU que "
        "presentara un fallo leve era desechada o confinada indefinidamente en bodegas. Esto forzaba al Distrito a incurrir en la compra "
        "permanente de gabinetes o componentes completos a precios desorbitados de importación, generando sobrecostos y desperdicio presupuestal."
    )

    # Comparative Table
    p_t_intro = doc.add_paragraph()
    p_t_intro.paragraph_format.space_before = Pt(6)
    p_t_intro.paragraph_format.space_after = Pt(2)
    p_t_intro.paragraph_format.keep_with_next = True
    r_ti = p_t_intro.add_run("Tabla 1: Comparativo Estructural — Modelo Previo Fragmentado vs. Modelo de Gerencia Integral (Contrato 1668)")
    r_ti.bold = True
    r_ti.font.size = Pt(9.5)
    r_ti.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)

    comp_table = doc.add_table(rows=7, cols=3)
    comp_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    comp_table.autofit = False
    
    headers = ["Criterio Operativo / Técnico", "Modelo Previo Fragmentado", "Modelo Gerencia Integral (EnRuta 1668)"]
    widths = [Inches(1.8), Inches(2.3), Inches(2.4)]
    
    # Header row
    for j, h in enumerate(headers):
        c = comp_table.rows[0].cells[j]
        c.width = widths[j]
        set_cell_background(c, "1B365D")
        set_cell_margins(c, top=60, bottom=60, left=80, right=80)
        p = c.paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(h)
        r.bold = True
        r.font.size = Pt(8.5)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        
    comp_data = [
        ("Responsabilidad Contractual", "Diluida entre 4 o más proveedores y contratistas inconexos.", "Punto Único de Responsabilidad (Single Point of Accountability) de punta a punta."),
        ("Cobertura y Régimen de Turnos", "Jornada laboral diurna hábil (8h/día, L-V). Sin cobertura nocturna ni festiva.", "Operación 24/7/365 en Centro de Control, duplas motorizadas y cuadrillas especializadas."),
        ("Diagnóstico e Intervención Electrónica", "Inexistente. Desecho de tarjetas averiadas y compra forzada de equipos nuevos.", "Laboratorio especializado in situ con bancos de prueba para 10 familias de controladores."),
        ("Control y Trazabilidad de Inventario", "Hojas de cálculo dispersas, cuadernos de mano y descontrol de seriales instalados.", "Base de datos digital unificada, inventario 100% georreferenciado y serializado por OT."),
        ("Esquema de Remuneración y Control", "Facturación por actas de avance genéricas con riesgo de doble cobro de personal.", "Facturación dual: Tarifa mensual fija integral (Ítem 3.1) vs. Bolsa de repuestos LPU (Ítem 4.1)."),
        ("Régimen Sancionatorio y Calidad", "Sanciones complejas de individualizar por culpas compartidas.", "Multas automáticas directas ($8.163.400/día) por disponibilidad < 70% o mora en ANS.")
    ]
    
    for i, row_data in enumerate(comp_data):
        row = comp_table.rows[i+1]
        for j, val in enumerate(row_data):
            c = row.cells[j]
            c.width = widths[j]
            set_cell_background(c, "FFFFFF" if i % 2 == 0 else "F8FAFC")
            set_cell_margins(c, top=40, bottom=40, left=60, right=60)
            p = c.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(val)
            r.font.size = Pt(8.0)
            if j == 0:
                r.bold = True
                r.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)
            elif j == 1:
                r.font.color.rgb = RGBColor(0x99, 0x1B, 0x1B)
            else:
                r.font.color.rgb = RGBColor(0x16, 0x65, 0x34)
                
            b_border = dict(val='single', sz='2', color='CBD5E1')
            set_cell_borders(c, top=b_border, bottom=b_border, left=b_border, right=b_border)

    # ==================== 3. OBSOLESCENCIA Y HETEROGENEIDAD ====================
    add_heading_1("3. DIAGNÓSTICO DE LA RED DE CALI: OBSOLESCENCIA CRÍTICA Y HETEROGENEIDAD MULTIMARCA")
    
    p = doc.add_paragraph()
    p.add_run(
        "La red semafórica de Santiago de Cali está conformada por exactamente 523 intersecciones físicas en vía pública y aproximadamente "
        "483 controladores (considerando cruces satélites o pares viales acoplados). El análisis técnico revela una condición de extrema complejidad "
        "y vulnerabilidad fisiológica que ningún esquema tradicional podría gestionar eficazmente:"
    )

    add_bullet(
        "Parque Tecnológico Multimarca y Multigeneracional (10 Familias de Controladores)",
        "A diferencia de ciudades con redes homogéneas, en Cali coexisten más de diez (10) referencias tecnológicas de controladores semafóricos "
        "fabricados en distintas épocas por Siemens/Yunex (familias SX, C800V, C900V, ST800, ST950), Solutraffic, Cross Zlin (RS4S), Swarco (Actros), "
        "junto a reguladores electromecánicos y electrónicos locales. Cada marca utiliza arquitecturas de hardware disímiles, firmwares propietarios, "
        "matrices de conflicto particulares y protocolos de comunicación heterogéneos."
    )
    add_bullet(
        "Fragmentación de Plataformas Centrales (SCALA vs. RTS vs. Autónomos)",
        "La ciudad cuenta con 327 cruces centralizados distribuidos entre dos plataformas incompatibles entre sí: la central SCALA (Siemens/Yunex) "
        "y la central RTS (Sistra/Imatic). Adicionalmente, 190 intersecciones operan de forma aislada (modo local), sin enlace de datos ni telemetría, "
        "lo que impide conocer su estado operativo en tiempo real a menos que un ciudadano o agente reporte la falla."
    )
    add_bullet(
        "Deterioro Físico, Corrosión y Vulnerabilidad Eléctrica",
        "Gran parte de la red de cables subterráneos data de hace más de dos décadas, presentando pérdidas de aislamiento, empalmes sulfatados y "
        "cajas de paso anegadas. La red carece de sistemas estandarizados de puesta a tierra (SPT) y descargadores de sobretensiones (DPS), "
        "lo que convierte a los gabinetes en receptores directos de descargas transitorias durante tormentas eléctricas, destruyendo fuentes y CPUs."
    )
    add_bullet(
        "Flagelo Endémico de Vandalismo y Hurto Calificado",
        "La red es blanco sistemático de hurto de cableado de cobre, sustracción de acometidas eléctricas, robo de tarjetas de triacs y baterías "
        "de respaldo (UPS). Este fenómeno exige no solo cuadrillas de reemplazo, sino la implementación técnica de blindajes mecánicos, tapas soldadas, "
        "ductos embebidos y cajas de inspección con candados antivandálicos incorporados a la rutina diaria de mantenimiento."
    )

    # ==================== 4. PILAR 1: REACCIÓN 24/7 ====================
    add_heading_1("4. PILAR TÉCNICO 1: CAPACIDAD DE REACCIÓN OPERATIVA 24/7/365 Y GESTIÓN DE INCIDENTES")
    
    p = doc.add_paragraph()
    p.add_run(
        "El primer eje fundamental que justifica el modelo de Gerencia Integral con EnRuta es la articulación de una fuerza de despliegue "
        "ininterrumpida que opera los 365 días del año en tres niveles operativos coordinados:"
    )

    add_bullet(
        "Centro de Control Semafórico Operativo 24/7 (Nivel 2)",
        "Garantiza el monitoreo continuo en turnos rotativos de las plataformas SCALA y RTS. Los operadores detectan al instante alarmas críticas "
        "(apagado de lámparas, intermitencias forzadas, fallas de comunicación, conflictos de verdes) y despachan en tiempo real las cuadrillas a "
        "terreno. Asimismo, antes de que el personal de campo cierre una Orden de Trabajo, el Centro de Control verifica remotamente que la intersección "
        "quede 100% sincronizada y reportando telemetría normal."
    )
    add_bullet(
        "Duplas de Diagnóstico Prioritario en Motocicleta (Numeral 3.19)",
        "Para responder a la congestión de la malla vial caleña, el contrato implementa duplas técnicas motorizadas de reacción ágil. Su misión es "
        "arribar en minutos a incidentes de Prioridad 1 (P1) y Prioridad 2 (P2), verificar la veracidad del reporte (descartando falsas alarmas), "
        "poner la intersección en 'Estado Seguro' (aislando riesgos eléctricos o activando intermitencia) y ejecutar reparaciones inmediatas de baja "
        "complejidad (rearme de protecciones, sustitución de fusibles, reinicio local o desacople manual para apoyo de Agentes de Tránsito)."
    )
    add_bullet(
        "Cuadrillas de Especialidad N1 y Vehículos Canasta de Alturas (Numerales 3.14 a 3.18)",
        "Cuadrillas de campo dotadas con camionetas taller, soldadura y herramientas para intervenir obra civil, cableado y gabinetes. El contrato "
        "incluye en su tarifa mensual fija hasta 42 horas semanales de operación de vehículo con brazo hidráulico y canasta certificado para trabajo "
        "en alturas, asegurando la inmediata reposición de viseras, módulos LED y caras semafóricas derribadas por colisiones vehiculares."
    )
    add_bullet(
        "Régimen de Acuerdos de Nivel de Servicio (ANS) y Presión Contractual",
        "A diferencia del pasado, el ejecutor está sujeto a tiempos máximos de respuesta y restablecimiento estrictamente auditados. Si la disponibilidad "
        "funcional de la red cae por debajo del 70%, o si se incurre en mora injustificada en los ANS, la Secretaría aplica multas diarias de "
        "$8.163.400 COP directamente deducibles de la liquidación mensual de la cuota de gerencia."
    )

    # ==================== 5. PILAR 2: LABORATORIO ELECTRÓNICO ====================
    add_heading_1("5. PILAR TÉCNICO 2: LABORATORIO ELECTRÓNICO ESPECIALIZADO Y BANCOS DE PRUEBA")
    
    p = doc.add_paragraph()
    p.add_run(
        "El segundo pilar diferenciador del Contrato No. 1668-2026 radica en la dotación, acreditación y puesta en marcha de un Laboratorio "
        "Electrónico Especializado de Nivel 2 (Numerales 3.8 y 3.13 del Anexo Técnico No. 1), el cual rompe definitivamente con el paradigma de "
        "dependencia de importaciones y reposición forzada de equipos completos:"
    )

    add_bullet(
        "Intervención y Reparación a Nivel de Componente Electrónico",
        "El laboratorio cuenta con estaciones de microsoldadura y retrabajo SMD con control de temperatura, osciloscopios digitales con análisis "
        "de protocolo, multímetros True-RMS calibrados, fuentes de poder de laboratorio y medidores de aislamiento. El equipo de ingenieros "
        "electrónicos diagnostica y repara fallas en componentes individuales (triacs, optoacopladores, condensadores secos, reguladores de tensión, "
        "microprocesadores y puertos de comunicación), devolviendo la vida útil a tarjetas cuyo reemplazo unitario en el mercado internacional "
        "supera los $15 a $35 millones de pesos."
    )
    add_bullet(
        "Bancos de Prueba Funcional para las 10 Referencias de Controladores",
        "Se disponen simuladores de carga y bancadas específicas configuradas para reproducir fielmente las condiciones de operación de campo para "
        "controladores Siemens SX, C900V, Solutraffic, Cross RS4S y Swarco Actros. Toda tarjeta reparada es sometida a pruebas de estrés eléctrico y "
        "térmico (burn-in testing) durante ciclos de 24 a 48 horas continuas para certificar que no presentará fallas intermitentes al ser reinstalada."
    )
    add_bullet(
        "Custodia de Matrices de Seguridad y Tiempos de Conflicto",
        "En el laboratorio se parametrizan y prueban en banco las memorias EPROM y tablas de asignación de tiempos de seguridad vial (rojos totales, "
        "mínimos peatonales, entreverdes y matrices de no conflicto). Esto garantiza que ningún controlador salga a vía pública con riesgo de "
        "proyectar fases verdes contradictorias simultáneas."
    )
    add_bullet(
        "Integración y Saneamiento del Pasivo Tecnológico SSI (Lotes 1 y 2)",
        "El laboratorio de EnRuta es el instrumento técnico idóneo para auditar, diagnosticar, calibrar e incorporar a la operación regular los "
        "cientos de equipos y repuestos de alta tecnología (controladores Cross, switches industriales Advantech, UPS de 1 kVA y cámaras FLIR) que "
        "fueron suministrados en el fallido proyecto SSI de 2023 y que permanecían inmovilizados en bodega. Esto permite rescatar inversión "
        "pública previa sin generar nuevos costos de adquisición para la ciudad."
    )

    # ==================== 6. PILAR 3: BASE DE DATOS E INVENTARIO ====================
    add_heading_1("6. PILAR TÉCNICO 3: BASE DE DATOS UNIFICADA, INVENTARIO GEORREFERENCIADO Y CONTROL FISCAL")
    
    p = doc.add_paragraph()
    p.add_run(
        "El tercer pilar indispensable es la digitalización, centralización y control exhaustivo del inventario físico y operativo de la red. "
        "Históricamente, la falta de información fidedigna generó vacíos de control fiscal y pérdida de activos públicos. El nuevo modelo soluciona "
        "esta debilidad estructural a través de herramientas de estricto rigor técnico:"
    )

    add_bullet(
        "Censo e Inventario Georreferenciado del 100% de la Red (523 Intersecciones)",
        "Durante los dos primeros meses de ejecución, EnRuta realiza el levantamiento integral y georreferenciado de cada cruce semafórico: estado "
        "estructural de postes y ménsulas, cantidad de caras semafóricas, tipo y potencia de módulos LED, modelo y firmware del controlador, "
        "trayectorias de canalización, estado de acometida eléctrica (monofásica/bifásica), resistencia del SPT (ohmios) y topología de comunicaciones."
    )
    add_bullet(
        "Trazabilidad por Serial Único Asociado a la Orden de Trabajo (OT)",
        "Se prohíbe la entrada o salida de componentes sin identificación serializada. Cada Orden de Trabajo registra obligatoriamente en el sistema "
        "el número de serie del componente averiado retirado y el número de serie del componente reparado o nuevo instalado. Esto erradica las "
        "'cajas negras' de almacén y asegura que el Distrito conozca en todo momento la ubicación física exacta de cada activo público."
    )
    add_bullet(
        "Flujo Preclusivo de 6 Pasos para la Bolsa de Recursos Administrados (Ítem 4.1)",
        "Para la provisión de materiales, repuestos y obra civil con cargo a los $22.110 millones de recursos administrados, no existe discrecionalidad "
        "unilateral del ejecutor. Se aplica estrictamente el protocolo de seis (6) pasos: (1) Diagnóstico documentado en sitio; (2) Solicitud formal "
        "con código LPU, metrado y registro fotográfico inicial; (3) Verificación técnica y aprobación previa escrita de la Supervisión; (4) Ejecución "
        "de los trabajos; (5) Inspección de calidad con foto final; y (6) Cierre documental de la OT con seriales y disposición de residuos."
    )
    add_bullet(
        "Principio de Exclusión Mutua (Cero Doble Cobro)",
        "El contrato blinda los recursos públicos estipulando que los 19 subservicios del Capítulo 3 (personal de ingeniería, centro de control, "
        "técnicos de campo, duplas en moto, laboratorio, almacén y hasta 42 h/semana de camión canasta) se remuneran exclusivamente mediante la "
        "tarifa fija mensual del Ítem 3.1. Está prohibido cobrar mano de obra, herramientas o diagnósticos por la bolsa del Capítulo 4."
    )

    # ==================== 7. ARQUITECTURA FINANCIERA ====================
    add_heading_1("7. ARQUITECTURA FINANCIERA Y BLINDAJE JURÍDICO-ADMINISTRATIVO")
    
    p = doc.add_paragraph()
    p.add_run(
        "La viabilidad de este modelo descansa en una arquitectura financiera perfectamente blindada y diseñada para proteger el patrimonio del Distrito:"
    )

    add_bullet(
        "Manejo en Cuenta de Ahorros Exclusiva y Rendimientos para el Distrito",
        "Los $22.110.992.363 de recursos administrados se depositan en una cuenta de ahorros exclusiva abierta únicamente para el proyecto. El contrato "
        "prohíbe expresamente que EnRuta reinvierta o utilice los rendimientos financieros generados, los cuales son de propiedad exclusiva de la "
        "Secretaría de Hacienda del Distrito de Santiago de Cali."
    )
    add_bullet(
        "Límite Legal de Adición del 50% Aplicado a la Cuota de Gerencia",
        "De conformidad con la jurisprudencia unificada de la Sala de Consulta y Servicio Civil del Consejo de Estado sobre administración delegada, "
        "el tope legal de adición contractual de hasta el 50% (Parágrafo del Art. 40 Ley 80 de 1993) se computa exclusivamente sobre el valor de la "
        "Cuota de Gerencia ($1.632.680.000) y no sobre el valor de los recursos administrados, garantizando la estabilidad y prudencia presupuestal."
    )
    add_bullet(
        "Listado de Precios Unitarios Oficial (LPU)",
        "Todos los suministros, postes, cables y obras civiles ejecutados por demanda se liquidan con base en precios unitarios techo previamente "
        "estructurados mediante estudios comparativos de mercado, impidiendo sobrecostos o dispersión de tarifas en la ejecución física."
    )

    # ==================== 8. CONCLUSIONES Y DICTAMEN ====================
    add_heading_1("8. CONCLUSIONES TÉCNICAS Y DICTAMEN DE CONVENIENCIA INSTITUCIONAL")
    
    p_c1 = doc.add_paragraph()
    p_c1.add_run(
        "1. Necesidad Técnica Irremplazable: La contratación de EnRuta bajo el modelo de Gerencia Integral representa la única respuesta técnica "
        "efectiva y proporcional a la crisis de obsolescencia acumulada y dispersión que aqueja a la red semafórica de Cali. La fragmentación previa "
        "demostró ser inviable, onerosa e ineficaz para garantizar la seguridad vial de la ciudadanía."
    )
    
    p_c2 = doc.add_paragraph()
    p_c2.add_run(
        "2. Integralidad Operativa Demostrada: La integración de un Centro de Control 24/7, duplas ágiles motorizadas, cuadrillas con canasta "
        "hidráulica permanente, un laboratorio electrónico con capacidad de reparación a nivel de componente para 10 familias de controladores y "
        "una base de datos única georreferenciada dota a la Secretaría de Movilidad de un brazo ejecutor de alto estándar tecnológico."
    )

    p_c3 = doc.add_paragraph()
    p_c3.add_run(
        "3. Salvaguarda del Interés Público y Recursos del Distrito: El esquema de remuneración dual, el principio de exclusión mutua, la aplicación "
        "del flujo preclusivo de 6 pasos para repuestos, la propiedad distrital sobre los rendimientos financieros y el severo régimen sancionatorio "
        "por indisponibilidad garantizan que cada peso del presupuesto distrital se traduzca directamente en semáforos encendidos, intersecciones "
        "seguras y fluidez en las vías de Santiago de Cali."
    )

    add_callout(
        "Se emite concepto técnico plenamente favorable y vinculante respecto a la conveniencia, oportunidad y necesidad técnica de la contratación "
        "de CDAV / ENRUTA SAS ESP (Contrato No. 4152.010.26.1.1668-2026), ratificando que el modelo de Gerencia Integral es el único esquema "
        "capaz de garantizar la estabilidad operativa de los 523 cruces de la ciudad y salvaguardar la movilidad urbana de Santiago de Cali.",
        "DICTAMEN TÉCNICO CONCLUSIVO:",
        "success"
    )

    # ==================== 9. SIGNATURE BLOCK ====================
    p_sig = doc.add_paragraph()
    p_sig.paragraph_format.space_before = Pt(25)
    p_sig.paragraph_format.space_after = Pt(2)
    p_sig.paragraph_format.keep_with_next = True
    
    r_s1 = p_sig.add_run("JIMMY OPAYOME\n")
    r_s1.bold = True
    r_s1.font.size = Pt(10.5)
    r_s1.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)
    
    r_s2 = p_sig.add_run(
        "Contratista de Apoyo Técnico Especializado a la Supervisión\n"
        "Contrato de Prestación de Servicios Profesionales No. 4152.010.26.1.2042-2026\n"
        "Subsecretaría de Servicios de Movilidad | Secretaría de Movilidad Distrital\n"
        "Distrito Especial, Deportivo, Cultural, Turístico, Empresarial y de Servicios de Santiago de Cali"
    )
    r_s2.font.size = Pt(9.0)
    r_s2.font.color.rgb = RGBColor(0x47, 0x55, 0x69)

    # Save document
    out_dir = "/root/hermes-agent/entregables_binarios"
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "Justificacion_Tecnica_Contrato_Enruta_1668.docx")
    doc.save(out_path)
    print(f"Documento generado exitosamente en: {out_path}")
    return out_path

if __name__ == "__main__":
    create_justificacion_enruta()
