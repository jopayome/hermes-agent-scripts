import os, sys
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfgen import canvas
from PIL import Image as PILImage

# Page geometry
PAGE_WIDTH, PAGE_HEIGHT = letter
MARGIN = 36 # 0.5 in

class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count):
        self.saveState()
        # Top bar
        self.setFillColor(colors.HexColor("#1A365D")) # Deep Navy
        self.rect(MARGIN, PAGE_HEIGHT - 28, PAGE_WIDTH - 2*MARGIN, 3, fill=True, stroke=False)
        
        # Footer
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#718096"))
        self.drawString(MARGIN, 22, "Secretaría de Movilidad Distrital — Subsecretaría de Servicios Técnicos | Área de Semaforización")
        page_str = f"Página {self._pageNumber} de {page_count}"
        self.drawRightString(PAGE_WIDTH - MARGIN, 22, page_str)
        self.setStrokeColor(colors.HexColor("#E2E8F0"))
        self.setLineWidth(0.5)
        self.line(MARGIN, 32, PAGE_WIDTH - MARGIN, 32)
        self.restoreState()

def build_pdf():
    out_dir = "/root/hermes-agent/entregables_binarios"
    os.makedirs(out_dir, exist_ok=True)
    pdf_path = os.path.join(out_dir, "Informe_Ejecutivo_Jornada_1_Auditoria_SSI.pdf")
    
    doc = SimpleDocTemplate(
        pdf_path,
        pagesize=letter,
        leftMargin=MARGIN,
        rightMargin=MARGIN,
        topMargin=MARGIN + 6,
        bottomMargin=MARGIN + 6
    )

    styles = getSampleStyleSheet()
    
    primary_color = colors.HexColor("#1A365D")
    dark_text = colors.HexColor("#2D3748")
    
    style_header_dept = ParagraphStyle("HDept", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=9, leading=11, textColor=primary_color, alignment=1)
    style_header_sub = ParagraphStyle("HSub", parent=styles["Normal"], fontName="Helvetica", fontSize=8, leading=10, textColor=colors.HexColor("#4A5568"), alignment=1)
    style_title = ParagraphStyle("DocTitle", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=13, leading=16, textColor=primary_color, alignment=1, spaceAfter=8)
    
    style_meta_label = ParagraphStyle("MetaL", fontName="Helvetica-Bold", fontSize=8.5, leading=11, textColor=primary_color)
    style_meta_val = ParagraphStyle("MetaV", fontName="Helvetica", fontSize=8.5, leading=11, textColor=dark_text)
    
    style_card_title = ParagraphStyle("CardT", fontName="Helvetica-Bold", fontSize=8, leading=10, textColor=colors.HexColor("#4A5568"), alignment=1)
    style_card_val = ParagraphStyle("CardV", fontName="Helvetica-Bold", fontSize=15, leading=18, textColor=colors.HexColor("#2F855A"), alignment=1)
    style_card_sub = ParagraphStyle("CardS", fontName="Helvetica", fontSize=7, leading=9, textColor=colors.HexColor("#718096"), alignment=1)

    style_sec_title = ParagraphStyle("SecTitle", fontName="Helvetica-Bold", fontSize=10, leading=12, textColor=primary_color, spaceBefore=8, spaceAfter=4)
    style_body = ParagraphStyle("Body", fontName="Helvetica", fontSize=8.5, leading=11.5, textColor=dark_text)
    style_body_bold = ParagraphStyle("BodyB", fontName="Helvetica-Bold", fontSize=8.5, leading=11.5, textColor=dark_text)
    
    style_tbl_head = ParagraphStyle("TblH", fontName="Helvetica-Bold", fontSize=7.5, leading=9, textColor=colors.white, alignment=1)
    style_tbl_cell = ParagraphStyle("TblC", fontName="Helvetica", fontSize=7.5, leading=9.5, textColor=dark_text)
    style_tbl_cell_center = ParagraphStyle("TblCC", fontName="Helvetica", fontSize=7.5, leading=9.5, textColor=dark_text, alignment=1)
    style_tbl_cell_bold = ParagraphStyle("TblCB", fontName="Helvetica-Bold", fontSize=7.5, leading=9.5, textColor=primary_color, alignment=1)
    style_cap = ParagraphStyle("Cap", fontName="Helvetica-Bold", fontSize=7, leading=8.5, textColor=primary_color, alignment=1)
    style_cap_sub = ParagraphStyle("CapS", fontName="Helvetica", fontSize=6.5, leading=8, textColor=colors.HexColor("#4A5568"), alignment=1)

    story = []

    # 1. Header institucional
    story.append(Paragraph("ALCALDÍA DE SANTIAGO DE CALI — SECRETARÍA DE MOVILIDAD DISTRITAL", style_header_dept))
    story.append(Paragraph("Subsecretaría de Servicios Técnicos y Movilidad Sostenible | Área de Semaforización", style_header_sub))
    story.append(Spacer(1, 6))
    story.append(Paragraph("INFORME EJECUTIVO DE AVANCE — VERIFICACIÓN FÍSICA INVENTARIO SSI", style_title))

    # 2. Metadata Box
    meta_data = [
        [
            Paragraph("PARA:", style_meta_label), Paragraph("Ing. Eduardo Londoño (Líder de Semaforización Electrónica)", style_meta_val),
            Paragraph("FECHA:", style_meta_label), Paragraph("20 de Octubre de 2026", style_meta_val)
        ],
        [
            Paragraph("DE:", style_meta_label), Paragraph("Ing. Jimmy Ricardo Opayome Alvarado", style_meta_val),
            Paragraph("CORREDOR:", style_meta_label), Paragraph("Corredor 1 — Calle 16 (Sur)", style_meta_val)
        ]
    ]
    meta_table = Table(meta_data, colWidths=[1.1*inch, 2.6*inch, 1.1*inch, 2.6*inch])
    meta_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F7FAFC")),
        ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#CBD5E0")),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(meta_table)
    story.append(Spacer(1, 6))

    # 3. KPI Cards (Sobrias y técnicas)
    card1 = [
        [Paragraph("AVANCE ACUMULADO", style_card_title)],
        [Paragraph("12.7%", style_card_val)],
        [Paragraph("7 de 55 cruces verificados", style_card_sub)]
    ]
    card2 = [
        [Paragraph("JORNADA DE CAMPO", style_card_title)],
        [Paragraph("7 CRUCES", ParagraphStyle("C2V", parent=style_card_val, fontSize=14, leading=17, textColor=primary_color))],
        [Paragraph("Corredor 1 Calle 16", style_card_sub)]
    ]
    card3 = [
        [Paragraph("COMISIÓN TÉCNICA", style_card_title)],
        [Paragraph("5 INTEGRANTES", ParagraphStyle("C3V", parent=style_card_val, fontSize=11, leading=14, textColor=primary_color))],
        [Paragraph("3 Movilidad Cali + 2 UT", style_card_sub)]
    ]

    t_card1 = Table(card1, colWidths=[2.38*inch])
    t_card2 = Table(card2, colWidths=[2.38*inch])
    t_card3 = Table(card3, colWidths=[2.38*inch])
    for tc in [t_card1, t_card2, t_card3]:
        tc.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FFFFFF")),
            ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#E2E8F0")),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
    kpi_wrapper = Table([[t_card1, t_card2, t_card3]], colWidths=[2.46*inch, 2.46*inch, 2.46*inch])
    kpi_wrapper.setStyle(TableStyle([
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ("ALIGN", (0,0), (-1,-1), "CENTER"),
        ("LEFTPADDING", (0,0), (-1,-1), 0),
        ("RIGHTPADDING", (0,0), (-1,-1), 0),
    ]))
    story.append(kpi_wrapper)
    story.append(Spacer(1, 6))

    # 4. Breve resumen ejecutivo y participantes
    story.append(Paragraph("1. RESUMEN EJECUTIVO Y COMISIÓN TÉCNICA", style_sec_title))
    p_desc = ("En el marco del seguimiento técnico a la infraestructura del Sistema Inteligente de Transporte y Red Semafórica "
              "(SIT / SSI), se ejecutó la primera jornada de verificación física en terreno en el Corredor Calle 16, inspeccionando "
              "la presencia y correspondencia de componentes frente al inventario base elaborado por la Corporación Colombia Digital (CCD) y los registros "
              "del contratista de obra Unión Temporal UT-SCC-SITS-2023. La diligencia contó con la participación presencial de:")
    story.append(Paragraph(p_desc, style_body))
    story.append(Spacer(1, 3))
    
    comision_data = [
        [Paragraph("Secretaría de Movilidad Distrital:", style_body_bold), Paragraph("Téc. Jorge Valencia, Téc. Natier Rodríguez, Ing. Jimmy Opayome", style_body)],
        [Paragraph("Unión Temporal UT-SCC-SITS-2023:", style_body_bold), Paragraph("Juan José Moreno, Luis Mendoza", style_body)],
        [Paragraph("Repositorio Digital de Evidencias:", style_body_bold), Paragraph("Google Drive: Carpeta Verificación Campo 20-Oct-2026 (7 subcarpetas organizadas)", style_body)]
    ]
    t_comision = Table(comision_data, colWidths=[2.2*inch, 5.2*inch])
    t_comision.setStyle(TableStyle([
        ("VALIGN", (0,0), (-1,-1), "TOP"),
        ("TOPPADDING", (0,0), (-1,-1), 1),
        ("BOTTOMPADDING", (0,0), (-1,-1), 1),
    ]))
    story.append(t_comision)
    story.append(Spacer(1, 6))

    # 5. Tabla de las 7 intersecciones verificadas
    story.append(Paragraph("2. CONSOLIDADO DE INTERSECCIONES AUDITADAS (JORNADA 20-OCT-2026)", style_sec_title))
    
    tbl_data = [
        [
            Paragraph("Ítem", style_tbl_head),
            Paragraph("Dirección Intersección", style_tbl_head),
            Paragraph("Tipo", style_tbl_head),
            Paragraph("Estado Operativo", style_tbl_head),
            Paragraph("Controlador Verificado", style_tbl_head),
            Paragraph("Serial", style_tbl_head),
            Paragraph("Insumos", style_tbl_head),
            Paragraph("Resultado", style_tbl_head)
        ],
        [
            Paragraph("01", style_tbl_cell_center),
            Paragraph("Calle 16 con Carrera 105", style_tbl_cell),
            Paragraph("Repotenciada", style_tbl_cell),
            Paragraph("Instalada", style_tbl_cell),
            Paragraph("Cross Rs4s", style_tbl_cell),
            Paragraph("4444", style_tbl_cell_center),
            Paragraph("37", style_tbl_cell_center),
            Paragraph("Conforme", style_tbl_cell_bold)
        ],
        [
            Paragraph("02", style_tbl_cell_center),
            Paragraph("Calle 16 con Carrera 100", style_tbl_cell),
            Paragraph("Repotenciada", style_tbl_cell),
            Paragraph("Solo Controlador", style_tbl_cell),
            Paragraph("Cross Rs4s", style_tbl_cell),
            Paragraph("4449", style_tbl_cell_center),
            Paragraph("7", style_tbl_cell_center),
            Paragraph("Conforme", style_tbl_cell_bold)
        ],
        [
            Paragraph("03", style_tbl_cell_center),
            Paragraph("Calle 19 con Carrera 100", style_tbl_cell),
            Paragraph("Complementaria", style_tbl_cell),
            Paragraph("Solo Controlador", style_tbl_cell),
            Paragraph("Cross Rs4s", style_tbl_cell),
            Paragraph("4384", style_tbl_cell_center),
            Paragraph("4", style_tbl_cell_center),
            Paragraph("Conforme", style_tbl_cell_bold)
        ],
        [
            Paragraph("04", style_tbl_cell_center),
            Paragraph("Calle 16 con Carrera 98", style_tbl_cell),
            Paragraph("Repotenciada", style_tbl_cell),
            Paragraph("Operando", style_tbl_cell),
            Paragraph("Cross Rs4s", style_tbl_cell),
            Paragraph("4446", style_tbl_cell_center),
            Paragraph("34", style_tbl_cell_center),
            Paragraph("Conforme", style_tbl_cell_bold)
        ],
        [
            Paragraph("05", style_tbl_cell_center),
            Paragraph("Calle 16 con Carrera 86", style_tbl_cell),
            Paragraph("Repotenciada", style_tbl_cell),
            Paragraph("Operando", style_tbl_cell),
            Paragraph("Cross Rs4s", style_tbl_cell),
            Paragraph("4430", style_tbl_cell_center),
            Paragraph("43", style_tbl_cell_center),
            Paragraph("Conforme", style_tbl_cell_bold)
        ],
        [
            Paragraph("06", style_tbl_cell_center),
            Paragraph("Calle 16 con Carrera 85C", style_tbl_cell),
            Paragraph("Repotenciada", style_tbl_cell),
            Paragraph("Operando", style_tbl_cell),
            Paragraph("Cross Rs4s", style_tbl_cell),
            Paragraph("4432", style_tbl_cell_center),
            Paragraph("43", style_tbl_cell_center),
            Paragraph("Conforme", style_tbl_cell_bold)
        ],
        [
            Paragraph("07", style_tbl_cell_center),
            Paragraph("Calle 16 con Carrera 83", style_tbl_cell),
            Paragraph("Repotenciada", style_tbl_cell),
            Paragraph("Operando", style_tbl_cell),
            Paragraph("Cross Rs4s", style_tbl_cell),
            Paragraph("4425", style_tbl_cell_center),
            Paragraph("60", style_tbl_cell_center),
            Paragraph("Conforme", style_tbl_cell_bold)
        ],
    ]
    t_inter = Table(tbl_data, colWidths=[0.35*inch, 1.95*inch, 0.95*inch, 1.05*inch, 1.05*inch, 0.6*inch, 0.65*inch, 0.8*inch])
    t_inter.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), primary_color),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E0")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F7FAFC")]),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    story.append(t_inter)

    # PAGE BREAK FOR PHOTO GALLERY
    story.append(PageBreak())

    # PAGE 2: MUESTRARIO FOTOGRÁFICO DE CAMPO
    story.append(Paragraph("3. MUESTRARIO FOTOGRÁFICO DE VERIFICACIÓN EN TERRENO", style_sec_title))
    story.append(Paragraph("Registro fotográfico tomado en sitio durante la inspección técnica por la comisión conjunta:", style_body))
    story.append(Spacer(1, 6))

    def make_img(path, max_w=2.2*inch, max_h=1.45*inch):
        try:
            with PILImage.open(path) as im:
                w, h = im.size
                ratio = min(max_w / w, max_h / h)
                return Image(path, width=w*ratio, height=h*ratio)
        except Exception as e:
            return Paragraph(f"Error imagen: {e}", style_cap_sub)

    img_dir = "/tmp/report_photos"
    im1 = make_img(os.path.join(img_dir, "item1_c16k105.jpg"))
    im2 = make_img(os.path.join(img_dir, "item2_c16k100.jpg"))
    im3 = make_img(os.path.join(img_dir, "item3_c19k100.jpg"))
    im4 = make_img(os.path.join(img_dir, "item4_c16k98.jpg"))
    im5 = make_img(os.path.join(img_dir, "item5_c16k86.jpg"))
    im6 = make_img(os.path.join(img_dir, "item6_c16k85c.jpg"))
    im7 = make_img(os.path.join(img_dir, "item7_c16k83.jpg"))

    card_p1 = [[im1], [Paragraph("Ítem 01: C16 con Cra 105", style_cap)], [Paragraph("Gabinete, regleteros y protecciones", style_cap_sub)]]
    card_p2 = [[im2], [Paragraph("Ítem 02: C16 con Cra 100", style_cap)], [Paragraph("Controlador Cross Rs4s (SN: 4449)", style_cap_sub)]]
    card_p3 = [[im3], [Paragraph("Ítem 03: C19 con Cra 100", style_cap)], [Paragraph("Gabinete y Controlador (SN: 4384)", style_cap_sub)]]
    card_p4 = [[im4], [Paragraph("Ítem 04: C16 con Cra 98", style_cap)], [Paragraph("Cámara FLIR de video detección vehicular", style_cap_sub)]]
    card_p5 = [[im5], [Paragraph("Ítem 05: C16 con Cra 86", style_cap)], [Paragraph("Controlador Cross Rs4s (SN: 4430)", style_cap_sub)]]
    card_p6 = [[im6], [Paragraph("Ítem 06: C16 con Cra 85C", style_cap)], [Paragraph("Controlador Cross Rs4s (SN: 4432)", style_cap_sub)]]

    t_p1 = Table(card_p1, colWidths=[3.55*inch])
    t_p2 = Table(card_p2, colWidths=[3.55*inch])
    t_p3 = Table(card_p3, colWidths=[3.55*inch])
    t_p4 = Table(card_p4, colWidths=[3.55*inch])
    t_p5 = Table(card_p5, colWidths=[3.55*inch])
    t_p6 = Table(card_p6, colWidths=[3.55*inch])

    for tp in [t_p1, t_p2, t_p3, t_p4, t_p5, t_p6]:
        tp.setStyle(TableStyle([
            ("ALIGN", (0,0), (-1,-1), "CENTER"),
            ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
            ("BOX", (0,0), (-1,-1), 0.5, colors.HexColor("#CBD5E0")),
            ("BACKGROUND", (0,0), (-1,-1), colors.HexColor("#FAFAFA")),
            ("TOPPADDING", (0,0), (-1,-1), 3),
            ("BOTTOMPADDING", (0,0), (-1,-1), 3),
        ]))

    grid_photos = [
        [t_p1, t_p2],
        [t_p3, t_p4],
        [t_p5, t_p6]
    ]
    t_grid = Table(grid_photos, colWidths=[3.7*inch, 3.7*inch])
    t_grid.setStyle(TableStyle([
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ("ALIGN", (0,0), (-1,-1), "CENTER"),
        ("LEFTPADDING", (0,0), (-1,-1), 0),
        ("RIGHTPADDING", (0,0), (-1,-1), 0),
        ("BOTTOMPADDING", (0,0), (-1,-1), 4),
    ]))
    story.append(t_grid)
    story.append(Spacer(1, 4))

    card_p7 = [
        [im7],
        [Paragraph("Ítem 07: C16 con Cra 83", style_cap)],
        [Paragraph("Controlador Cross Rs4s (SN: 4425) y regleteros de campo", style_cap_sub)]
    ]
    t_p7 = Table(card_p7, colWidths=[3.55*inch])
    t_p7.setStyle(TableStyle([
        ("ALIGN", (0,0), (-1,-1), "CENTER"),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ("BOX", (0,0), (-1,-1), 0.5, colors.HexColor("#CBD5E0")),
        ("BACKGROUND", (0,0), (-1,-1), colors.HexColor("#FAFAFA")),
        ("TOPPADDING", (0,0), (-1,-1), 3),
        ("BOTTOMPADDING", (0,0), (-1,-1), 3),
    ]))
    wrapper_p7 = Table([[t_p7]], colWidths=[7.4*inch])
    wrapper_p7.setStyle(TableStyle([("ALIGN", (0,0), (-1,-1), "CENTER")]))
    story.append(wrapper_p7)

    # PAGE BREAK FOR GANTT & CONCLUSIONS
    story.append(PageBreak())

    # PAGE 3: PANTALLAZO DEL CRONOGRAMA GANTT + CONCLUSIONES
    story.append(Paragraph("4. SEGUIMIENTO VISUAL DE LÍNEA BASE (CARTA GANTT DE AVANCE)", style_sec_title))
    story.append(Paragraph("Estado del cronograma operativo en Google Sheets (Verde: Ejecutado en Terreno al 20/10/2026 | Negro: Línea Base Programada):", style_body))
    story.append(Spacer(1, 6))

    gantt_path = "/tmp/report_photos/cronograma_gantt.png"
    if os.path.exists(gantt_path):
        with PILImage.open(gantt_path) as gim:
            gw, gh = gim.size
            target_w = 7.4 * inch
            target_h = target_w * (gh / gw)
            img_gantt = Image(gantt_path, width=target_w, height=target_h)
            story.append(img_gantt)
    else:
        story.append(Paragraph("Captura de cronograma no disponible", style_body))

    story.append(Spacer(1, 10))

    # Conclusiones sobrias y técnicas (sin arrogancia)
    story.append(Paragraph("5. CONCLUSIONES Y PROGRAMACIÓN SIGUIENTE JORNADA", style_sec_title))
    concl_items = [
        "<b>1. Verificación de presencia en vía:</b> Se completó la revisión física de los primeros siete (7) cruces correspondientes al Corredor Calle 16, registrando un avance satisfactorio en la programación prevista.",
        "<b>2. Conformidad técnica de insumos:</b> En los cruces inspeccionados se constató plena concordancia física de tarjetas de control Cross Rs4s, gabinetes, módulos de potencia, sensores Bluetooth y cámaras FLIR frente al inventario contractual.",
        "<b>3. Trazabilidad documental:</b> Cada punto auditado cuenta con su respectiva planilla técnica física suscrita en sitio por los delegados de Movilidad y la Unión Temporal, junto con su soporte fotográfico archivado en Google Drive.",
        "<b>4. Plan de acción para el 21 de octubre de 2026:</b> La comisión técnica continuará el recorrido en sentido oriente-occidente sobre el Corredor 1, iniciando a primera hora en el <b>Ítem 8: Calle 16 con Carrera 80 (C16XK80)</b>."
    ]
    for ci in concl_items:
        story.append(Paragraph(f"• {ci}", style_body))
        story.append(Spacer(1, 4))

    doc.build(story, canvasmaker=NumberedCanvas)
    print(f"PDF successfully rebuilt: {pdf_path} ({os.path.getsize(pdf_path)} bytes)")

if __name__ == "__main__":
    build_pdf()
