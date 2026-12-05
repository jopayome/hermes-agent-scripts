#!/usr/bin/env python3
import os, json
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfgen import canvas
from reportlab.graphics.shapes import Drawing, Rect, String
from PIL import Image as PILImage, ImageOps

PAGE_WIDTH, PAGE_HEIGHT = letter
MARGIN = 36
BASE = "/tmp/jornada2"
RPT = f"{BASE}/rpt"
os.makedirs(RPT, exist_ok=True)

NAVY = colors.HexColor("#1A365D")
DARK = colors.HexColor("#2D3748")
GREEN = colors.HexColor("#2F855A")
GREY = colors.HexColor("#CBD5E0")


class NumberedCanvas(canvas.Canvas):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self._saved = []

    def showPage(self):
        self._saved.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        n = len(self._saved)
        for st in self._saved:
            self.__dict__.update(st)
            self.saveState()
            self.setFillColor(NAVY)
            self.rect(MARGIN, PAGE_HEIGHT - 28, PAGE_WIDTH - 2 * MARGIN, 3, fill=True, stroke=False)
            self.setFont("Helvetica", 8)
            self.setFillColor(colors.HexColor("#718096"))
            self.drawString(MARGIN, 22, "Secretaría de Movilidad Distrital — Subsecretaría de Servicios Técnicos | Área de Semaforización")
            self.drawRightString(PAGE_WIDTH - MARGIN, 22, f"Página {self._pageNumber} de {n}")
            self.setStrokeColor(colors.HexColor("#E2E8F0"))
            self.setLineWidth(0.5)
            self.line(MARGIN, 32, PAGE_WIDTH - MARGIN, 32)
            self.restoreState()
            super().showPage()
        super().save()


def prep(folder, idx, tag):
    """Redimensiona la foto (respetando EXIF) y devuelve (ruta, ancho, alto)."""
    src = f"{BASE}/{folder}/img_{idx:02d}.jpg"
    dst = f"{RPT}/{folder}_{tag}.jpg"
    im = ImageOps.exif_transpose(PILImage.open(src)).convert("RGB")
    im.thumbnail((900, 900))
    im.save(dst, quality=78)
    return dst, im.size


def make_img(folder, idx, tag, max_w=1.95 * inch, max_h=1.3 * inch):
    p, (w, h) = prep(folder, idx, tag)
    r = min(max_w / w, max_h / h)
    return Image(p, width=w * r, height=h * r)


def build():
    out_dir = "/root/hermes-agent/entregables_binarios"
    os.makedirs(out_dir, exist_ok=True)
    pdf_path = f"{out_dir}/Informe_Ejecutivo_Jornada_2_Auditoria_SSI.pdf"
    doc = SimpleDocTemplate(pdf_path, pagesize=letter, leftMargin=MARGIN, rightMargin=MARGIN,
                            topMargin=MARGIN + 6, bottomMargin=MARGIN + 6)
    ss = getSampleStyleSheet()
    P = lambda name, **kw: ParagraphStyle(name, parent=ss["Normal"], **kw)
    s_dept = P("d", fontName="Helvetica-Bold", fontSize=9, leading=11, textColor=NAVY, alignment=1)
    s_sub = P("s", fontSize=8, leading=10, textColor=colors.HexColor("#4A5568"), alignment=1)
    s_title = P("t", fontName="Helvetica-Bold", fontSize=13, leading=16, textColor=NAVY, alignment=1, spaceAfter=8)
    s_ml = P("ml", fontName="Helvetica-Bold", fontSize=8.5, leading=11, textColor=NAVY)
    s_mv = P("mv", fontSize=8.5, leading=11, textColor=DARK)
    s_ct = P("ct", fontName="Helvetica-Bold", fontSize=8, leading=10, textColor=colors.HexColor("#4A5568"), alignment=1)
    s_cv = P("cv", fontName="Helvetica-Bold", fontSize=15, leading=18, textColor=GREEN, alignment=1)
    s_cs = P("cs", fontSize=7, leading=9, textColor=colors.HexColor("#718096"), alignment=1)
    s_sec = P("sec", fontName="Helvetica-Bold", fontSize=10, leading=12, textColor=NAVY, spaceBefore=8, spaceAfter=4)
    s_body = P("b", fontSize=8.5, leading=11.5, textColor=DARK, alignment=4)
    s_bold = P("bb", fontName="Helvetica-Bold", fontSize=8.5, leading=11.5, textColor=DARK)
    s_th = P("th", fontName="Helvetica-Bold", fontSize=7.5, leading=9, textColor=colors.white, alignment=1)
    s_tc = P("tc", fontSize=7.5, leading=9.5, textColor=DARK)
    s_tcc = P("tcc", fontSize=7.5, leading=9.5, textColor=DARK, alignment=1)
    s_tcb = P("tcb", fontName="Helvetica-Bold", fontSize=7.5, leading=9.5, textColor=NAVY, alignment=1)
    s_cap = P("cap", fontName="Helvetica-Bold", fontSize=6.5, leading=8, textColor=NAVY, alignment=1)
    s_lab = P("lab", fontName="Helvetica-Bold", fontSize=8, leading=10, textColor=NAVY)
    s_lab2 = P("lab2", fontSize=7, leading=9, textColor=colors.HexColor("#4A5568"))

    st = []
    st.append(Paragraph("ALCALDÍA DE SANTIAGO DE CALI — SECRETARÍA DE MOVILIDAD DISTRITAL", s_dept))
    st.append(Paragraph("Subsecretaría de Servicios Técnicos y Movilidad Sostenible | Área de Semaforización", s_sub))
    st.append(Spacer(1, 6))
    st.append(Paragraph("INFORME EJECUTIVO DE AVANCE No. 2 — VERIFICACIÓN FÍSICA INVENTARIO SSI", s_title))

    meta = [
        [Paragraph("PARA:", s_ml), Paragraph("Ing. Eduardo Londoño (Líder de Semaforización Electrónica)", s_mv),
         Paragraph("FECHA:", s_ml), Paragraph("21 de Octubre de 2026", s_mv)],
        [Paragraph("DE:", s_ml), Paragraph("Ing. Jimmy Ricardo Opayome Alvarado", s_mv),
         Paragraph("CORREDOR:", s_ml), Paragraph("Corredor 1 — Calle 16 (Sur)", s_mv)],
    ]
    mt = Table(meta, colWidths=[1.1 * inch, 2.6 * inch, 1.1 * inch, 2.6 * inch])
    mt.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F7FAFC")),
        ("BOX", (0, 0), (-1, -1), 0.75, GREY),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    st.append(mt)
    st.append(Spacer(1, 6))

    def card(title, val, sub, vsize=15, vcolor=GREEN):
        t = Table([[Paragraph(title, s_ct)],
                   [Paragraph(val, ParagraphStyle("v", parent=s_cv, fontSize=vsize, leading=vsize + 3, textColor=vcolor))],
                   [Paragraph(sub, s_cs)]], colWidths=[2.38 * inch])
        t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#E2E8F0")),
                               ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
        return t
    kpi = Table([[card("AVANCE ACUMULADO", "21.8%", "12 de 55 cruces verificados"),
                  card("JORNADA DE CAMPO", "5 CRUCES", "Ítems 8 al 12 — Corredor 1", 14, NAVY),
                  card("INSUMOS VERIFICADOS", "282 de 283", "Contabilizados por CCD en la jornada", 14, NAVY)]],
                colWidths=[2.46 * inch] * 3)
    kpi.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                             ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
    st.append(kpi)
    st.append(Spacer(1, 6))

    st.append(Paragraph("1. RESUMEN EJECUTIVO Y COMISIÓN TÉCNICA", s_sec))
    st.append(Paragraph(
        "En el marco del seguimiento técnico a la infraestructura del Sistema Inteligente de Transporte y Red Semafórica "
        "(SIT / SSI), se ejecutó la segunda jornada de verificación física en terreno sobre el Corredor Calle 16, "
        "inspeccionando la presencia de los componentes frente al inventario base elaborado por la Corporación Colombia "
        "Digital (CCD) y los registros del contratista de obra Unión Temporal UT-SCC-SITS-2023. La diligencia contó con "
        "la participación presencial de:", s_body))
    st.append(Spacer(1, 3))
    com = [
        [Paragraph("Secretaría de Movilidad Distrital:", s_bold),
         Paragraph("Téc. Jorge Valencia, Téc. Natier Rodríguez, Ever Guerrero, Ing. Jimmy Opayome", s_body)],
        [Paragraph("Unión Temporal UT-SCC-SITS-2023:", s_bold), Paragraph("Juan José Moreno, Luis Mendoza", s_body)],
        [Paragraph("Repositorio Digital de Evidencias:", s_bold),
         Paragraph("Google Drive: Carpeta Verificación Campo (subcarpetas por cruce y fichas de inspección firmadas)", s_body)],
    ]
    ct = Table(com, colWidths=[2.2 * inch, 5.2 * inch])
    ct.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"),
                            ("TOPPADDING", (0, 0), (-1, -1), 1), ("BOTTOMPADDING", (0, 0), (-1, -1), 1)]))
    st.append(ct)
    st.append(Spacer(1, 6))

    st.append(Paragraph("2. CONSOLIDADO DE INTERSECCIONES VERIFICADAS (JORNADA 21-OCT-2026)", s_sec))
    rows = [
        ("08", "Calle 16 con Carrera 80", "10:00", "4427", "67 / 68", "Diferencia: 1"),
        ("09", "Calle 16 con Carrera 70", "11:07", "4442", "60 / 60", "Completo"),
        ("10", "Calle 16 con Carrera 66", "11:20", "4433", "65 / 65", "Completo"),
        ("11", "Calle 16 con Carrera 56", "11:45", "4438", "31 / 31", "Completo"),
        ("12", "Calle 16 con Carrera 50", "12:05", "4448", "59 / 59", "Completo"),
    ]
    data = [[Paragraph(h, s_th) for h in
             ["Ítem", "Dirección Intersección", "Tipo", "Hora inicio", "Estado del cruce", "Controlador Cross Rs4s (serial en placa)",
              "Insumos (campo / CCD)", "Resultado"]]]
    for r in rows:
        data.append([Paragraph(r[0], s_tcc), Paragraph(r[1], s_tc), Paragraph("Repotenciada", s_tc),
                     Paragraph(r[2], s_tcc), Paragraph("Operativo", s_tc), Paragraph(r[3], s_tcc),
                     Paragraph(r[4], s_tcc), Paragraph(r[5], s_tcb)])
    data.append([Paragraph("", s_tc), Paragraph("<b>TOTAL JORNADA</b>", s_tc), "", "", "", "",
                 Paragraph("<b>282 / 283</b>", s_tcc), Paragraph("", s_tc)])
    t = Table(data, colWidths=[0.45 * inch, 1.5 * inch, 0.85 * inch, 0.55 * inch, 0.75 * inch, 1.25 * inch, 1.0 * inch, 1.05 * inch])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.5, GREY),
        ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, colors.HexColor("#F7FAFC")]),
        ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#EDF2F7")),
        ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    st.append(t)
    st.append(Spacer(1, 4))
    st.append(Paragraph("Nota: los insumos de campo corresponden a las cantidades contabilizadas en cada ficha de inspección técnica "
                        "(verificación de presencia). La diferencia del Ítem 08 corresponde al equipo Wireless LTE Digi (0 de 1).", s_cs))
    st.append(PageBreak())

    # ---------- Página 2: registro fotográfico ----------
    st.append(Paragraph("3. REGISTRO FOTOGRÁFICO DE PRESENCIA POR INTERSECCIÓN", s_sec))
    st.append(Paragraph("Fotografías tomadas en sitio durante la inspección: gabinete, equipo controlador y vista del mobiliario semafórico.", s_body))
    st.append(Spacer(1, 4))
    spec = [
        ("08", "Calle 16 con Carrera 80", "C16_K80", (3, 2, 5), "Vista del cruce y mobiliario"),
        ("09", "Calle 16 con Carrera 70", "C16_K70", (2, 1, 6), "Vista del cruce y mobiliario"),
        ("10", "Calle 16 con Carrera 66", "C16_K66", (2, 1, 3), "Visibilidad disminuida por follaje"),
        ("11", "Calle 16 con Carrera 56", "C16_K56", (2, 1, 6), "Vista del cruce y mobiliario"),
        ("12", "Calle 16 con Carrera 50", "C16_K50", (3, 2, 5), "Vista del cruce y mobiliario"),
    ]
    grid = []
    for item, addr, folder, (g, c, v), vcap in spec:
        cells = [[Paragraph(f"Ítem {item}", s_lab)], [Paragraph(addr, s_lab2)]]
        label = Table(cells, colWidths=[1.0 * inch])
        label.setStyle(TableStyle([("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 1)]))
        row = [label]
        for tag, idx, cap in (("gab", g, "Gabinete"), ("ctr", c, "Equipo controlador"), ("vis", v, vcap)):
            cell = Table([[make_img(folder, idx, tag)], [Paragraph(cap, s_cap)]], colWidths=[2.15 * inch])
            cell.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                                      ("BOX", (0, 0), (-1, -1), 0.5, GREY),
                                      ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FAFAFA")),
                                      ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
            row.append(cell)
        grid.append(row)
    gt = Table(grid, colWidths=[1.0 * inch, 2.15 * inch, 2.15 * inch, 2.15 * inch])
    gt.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("ALIGN", (1, 0), (-1, -1), "CENTER"),
                            ("LEFTPADDING", (0, 0), (-1, -1), 1), ("RIGHTPADDING", (0, 0), (-1, -1), 1),
                            ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    st.append(gt)
    st.append(PageBreak())

    # ---------- Página 3: novedades, avance, conclusiones ----------
    st.append(Paragraph("4. NOVEDADES REGISTRADAS EN LAS FICHAS DE INSPECCIÓN", s_sec))
    nov = [
        ("08", "C16 con Cra 80", "Wireless LTE Digi: 0 de 1 en campo (ver anotación en ficha). Dos cajas de paso vandalizadas. "
                                 "Módulos rojos muy tenues; se recomienda mantenimiento. UPS funcionando con un banco de baterías; "
                                 "el otro banco está sin conectar y no se puede conectar por cables."),
        ("09", "C16 con Cra 70", "Módulos tenues; se recomienda mantenimiento preventivo."),
        ("10", "C16 con Cra 66", "Varias ramas de árboles tapan los módulos y dificultan la visibilidad. Módulos tenues; "
                                 "se recomienda mantenimiento preventivo."),
        ("11", "C16 con Cra 56", "Intersección operativa con equipo controlador de la Secretaría de Movilidad."),
        ("12", "C16 con Cra 50", "Módulos tenues; se recomienda mantenimiento preventivo."),
    ]
    nd = [[Paragraph(h, s_th) for h in ["Ítem", "Intersección", "Observación manuscrita en la ficha de campo"]]]
    for a, b, c in nov:
        nd.append([Paragraph(a, s_tcc), Paragraph(b, s_tc), Paragraph(c, s_tc)])
    nt = Table(nd, colWidths=[0.45 * inch, 1.2 * inch, 5.75 * inch])
    nt.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), NAVY), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                            ("GRID", (0, 0), (-1, -1), 0.5, GREY),
                            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F7FAFC")]),
                            ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    st.append(nt)

    st.append(Paragraph("5. AVANCE DEL CRONOGRAMA DE VERIFICACIÓN (55 INTERSECCIONES)", s_sec))
    corr = [("Corredor 1 — Calle 16", 15, 12), ("Corredor 2 — Calle 13", 19, 0), ("Corredor 3 — Calle 14", 4, 0),
            ("Corredor 4 — Calle 10", 4, 0), ("Corredor 5 — Calle 25 y 26", 4, 0), ("Corredor 6 — Transversal 25 y Carrera 23", 9, 0)]
    cell_w, gap = 11, 3
    d = Drawing(7.4 * inch, len(corr) * 17 + 34)
    y = len(corr) * 17 + 34
    for name, tot, done in corr:
        y -= 17
        d.add(String(0, y + 2, name, fontName="Helvetica", fontSize=7.5, fillColor=DARK))
        x0 = 175
        for i in range(tot):
            d.add(Rect(x0 + i * (cell_w + gap), y, cell_w, 11, strokeColor=GREY, strokeWidth=0.4,
                       fillColor=GREEN if i < done else colors.HexColor("#EDF2F7")))
        d.add(String(x0 + tot * (cell_w + gap) + 6, y + 2, f"{done} / {tot}", fontName="Helvetica-Bold", fontSize=7.5, fillColor=NAVY))
    d.add(Rect(0, 0, 9, 9, fillColor=GREEN, strokeColor=GREEN))
    d.add(String(13, 1, "Verificado en campo", fontName="Helvetica", fontSize=7, fillColor=DARK))
    d.add(Rect(100, 0, 9, 9, fillColor=colors.HexColor("#EDF2F7"), strokeColor=GREY))
    d.add(String(113, 1, "Pendiente", fontName="Helvetica", fontSize=7, fillColor=DARK))
    st.append(d)

    st.append(Paragraph("6. CONCLUSIONES Y PROGRAMACIÓN SIGUIENTE JORNADA", s_sec))
    for c in [
        "<b>1. Verificación de presencia en vía:</b> Se completó la revisión física de cinco (5) cruces del Corredor Calle 16 (Ítems 8 al 12). "
        "Con la jornada anterior, el avance acumulado es de 12 de 55 intersecciones.",
        "<b>2. Concordancia con el inventario base:</b> De los 283 insumos contabilizados por CCD en estos cruces se verificó la presencia de 282. "
        "La única diferencia corresponde al equipo Wireless LTE Digi del Ítem 08.",
        "<b>3. Mantenimiento recomendado:</b> En los cruces de las carreras 80, 70, 66 y 50 se observaron módulos semafóricos con luminosidad tenue, "
        "por lo que se recomienda mantenimiento preventivo. En la Carrera 66 el follaje reduce la visibilidad de los módulos.",
        "<b>4. Otras novedades:</b> En la Carrera 80 se observaron dos cajas de paso vandalizadas y la UPS operando con un solo banco de baterías conectado.",
        "<b>5. Trazabilidad documental:</b> Cada cruce cuenta con su ficha de inspección técnica suscrita en sitio y su registro fotográfico en Google Drive.",
        "<b>6. Próxima jornada:</b> La comisión continuará el Corredor 1 con el <b>Ítem 13: Calle 16 con Carrera 44 (C16XK44)</b>, seguido de los Ítems 14 y 15.",
    ]:
        st.append(Paragraph(f"• {c}", s_body))
        st.append(Spacer(1, 3))

    doc.build(st, canvasmaker=NumberedCanvas)
    print("OK", pdf_path, os.path.getsize(pdf_path))


if __name__ == "__main__":
    build()
