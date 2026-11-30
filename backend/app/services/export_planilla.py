"""Planilla mensual de sueldos y viáticos en PDF y Excel, con el mismo diseño que la vista previa del frontend:
logo en la esquina, título centrado, recuadro de datos, tabla de pagos, total y espacio para firmas."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from io import BytesIO
from pathlib import Path

from openpyxl import Workbook
from openpyxl.drawing.image import Image as XlImage
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import HRFlowable, Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.services.export_service import _fmt

LOGO = Path(__file__).resolve().parent.parent / "assets" / "logo-planilla.png"
MESES = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre",
         "Noviembre", "Diciembre"]

# Paleta de la vista previa (frontend/src/styles/global.css)
AZUL, TEXTO, TEXTO_2, MUTED, SUBTLE = "2563EB", "0F172A", "334155", "64748B", "94A3B8"
FONDO, AZUL_50, BORDE = "F8FAFC", "EFF6FF", "CBD5E1"

# (clave, título, ancho PDF en cm, ancho Excel en caracteres, es_numero)
COLUMNAS = [
    ("conductor_nombre", "Conductor", 3.9, 26, False),
    ("conductor_ci", "CI", 2.2, 13, False),
    ("cantidad_viajes", "Viajes", 1.3, 8, True),
    ("total_flete_neto", "Flete neto", 2.2, 14, True),
    ("sueldo_base", "Sueldo base", 2.3, 14, True),
    ("comisiones", "Comisiones", 2.4, 13, True),
    ("bonificaciones", "Bonificaciones", 2.8, 14, True),
    ("descuentos", "Descuentos", 2.2, 13, True),
    ("ajuste_viaticos", "Ajuste viáticos", 2.2, 14, True),
    ("liquido_pagable", "Líquido pagable", 2.4, 15, True),
    ("observaciones", "Observaciones", 2.6, 30, False),
]


@dataclass
class DatosPlanilla:
    empresa: str
    nit: str
    mes: int
    anio: int
    estado: str             # valor de EstadoPlanilla
    responsable: str
    emision: date
    filas: list[dict]
    total: Decimal

    @property
    def periodo(self) -> str:
        return f"{MESES[self.mes - 1]} {self.anio}"

    @property
    def titulo(self) -> str:
        return f"Planilla Mensual de Sueldos y Viáticos · {self.periodo}"

    @property
    def estado_texto(self) -> str:
        return {"PENDIENTE_PAGO": "APROBADO", "PAGADA": "PAGADA"}.get(self.estado, self.estado)


# ---------------------------------------------------------------- PDF
def _estilo(nombre, **kw) -> ParagraphStyle:
    base = {"fontName": "Helvetica", "fontSize": 9, "leading": 11, "textColor": colors.HexColor(f"#{TEXTO}")}
    base.update(kw)
    return ParagraphStyle(nombre, **base)


_KICKER = _estilo("kicker", fontSize=7.5, textColor=colors.HexColor(f"#{SUBTLE}"), alignment=TA_CENTER)
_TITULO = _estilo("titulo", fontName="Helvetica-Bold", fontSize=15, leading=19, alignment=TA_CENTER)
_SUB = _estilo("sub", fontSize=8, textColor=colors.HexColor(f"#{SUBTLE}"), alignment=TA_CENTER)
_META_L = _estilo("metal", fontSize=7.5, textColor=colors.HexColor(f"#{MUTED}"))
_META_V = _estilo("metav", fontName="Helvetica-Bold", fontSize=9.5)
_CELDA = _estilo("celda", fontSize=8.5, textColor=colors.HexColor(f"#{TEXTO_2}"))
_CELDA_NUM = _estilo("celdan", fontSize=8.5, textColor=colors.HexColor(f"#{TEXTO_2}"), alignment=TA_RIGHT)
_CAB = _estilo("cab", fontName="Helvetica-Bold", fontSize=8.5)
_CAB_NUM = _estilo("cabn", fontName="Helvetica-Bold", fontSize=8.5, alignment=TA_RIGHT)
_EMPRESA = _estilo("emp", fontName="Helvetica-Bold", fontSize=12, leading=14)
_TAG = _estilo("tag", fontSize=7, textColor=colors.HexColor(f"#{SUBTLE}"))
_NIT = _estilo("nit", fontSize=8, textColor=colors.HexColor(f"#{MUTED}"), alignment=TA_RIGHT)
_FIRMA = _estilo("firma", fontSize=8, textColor=colors.HexColor(f"#{SUBTLE}"), alignment=TA_CENTER)


def _logo_pdf(alto_cm: float) -> Image:
    img = Image(str(LOGO))
    img.drawWidth, img.drawHeight = img.imageWidth * alto_cm * cm / img.imageHeight, alto_cm * cm
    return img


def pdf(d: DatosPlanilla) -> bytes:
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=1.5 * cm, rightMargin=1.5 * cm,
                            topMargin=1.2 * cm, bottomMargin=1.4 * cm, title=d.titulo, author=d.empresa)
    ancho = doc.width

    # Membrete: logo en la esquina, nombre de la empresa y NIT; línea azul debajo
    membrete = Table([[_logo_pdf(2.1),
                       [Paragraph(d.empresa.upper(), _EMPRESA), Paragraph("TRANSPORTE PESADO", _TAG)],
                       Paragraph(f"NIT: {d.nit}" if d.nit else "", _NIT)]],
                     colWidths=[3.8 * cm, ancho - 3.8 * cm - 6 * cm, 6 * cm])
    membrete.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (0, 0), 0),
                                  ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    story = [membrete, HRFlowable(width="100%", thickness=1.5, color=colors.HexColor(f"#{AZUL}"), spaceAfter=12),
             Paragraph("DOCUMENTO CONTABLE", _KICKER), Spacer(1, 4),
             Paragraph(d.titulo, _TITULO), Spacer(1, 2),
             Paragraph("Periodo consolidado · Documento para revisión", _SUB), Spacer(1, 12)]

    meta = Table([[Paragraph("Fecha de emisión", _META_L), Paragraph("Responsable", _META_L), Paragraph("Estado", _META_L)],
                  [Paragraph(_fmt(d.emision), _META_V), Paragraph(d.responsable or "—", _META_V),
                   Paragraph(d.estado_texto, _META_V)]], colWidths=[ancho / 3] * 3)
    meta.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(f"#{FONDO}")),
                              ("LEFTPADDING", (0, 0), (-1, -1), 10), ("TOPPADDING", (0, 0), (-1, 0), 8),
                              ("BOTTOMPADDING", (0, -1), (-1, -1), 8)]))
    story += [meta, Spacer(1, 12)]

    # Tabla de pagos: el ancho sobrante se le da a "Observaciones"
    anchos = [c[2] * cm for c in COLUMNAS]
    anchos[-1] += ancho - sum(anchos)
    data = [[Paragraph(t, _CAB_NUM if num else _CAB) for _, t, _, _, num in COLUMNAS]]
    for f in d.filas:
        data.append([Paragraph(_fmt(f.get(k)) or ("—" if k == "observaciones" else ""), _CELDA_NUM if num else _CELDA)
                     for k, _, _, _, num in COLUMNAS])
    tabla = Table(data, colWidths=anchos, repeatRows=1)
    tabla.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(f"#{FONDO}")),
        ("BOX", (0, 0), (-1, -1), 1, colors.HexColor(f"#{BORDE}")),
        ("INNERGRID", (0, 0), (-1, -1), 0.6, colors.HexColor(f"#{BORDE}")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]))
    story += [tabla, Spacer(1, 8)]

    total = Table([["Total documento", f"Bs. {_fmt(d.total)}"]], colWidths=[ancho - 4.5 * cm, 4.5 * cm])
    total.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(f"#{AZUL_50}")),
                               ("ALIGN", (0, 0), (-1, -1), "RIGHT"), ("FONTSIZE", (0, 0), (-1, -1), 9.5),
                               ("TEXTCOLOR", (0, 0), (0, 0), colors.HexColor(f"#{TEXTO_2}")),
                               ("FONTNAME", (1, 0), (1, 0), "Helvetica-Bold"),
                               ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                               ("RIGHTPADDING", (0, 0), (-1, -1), 10)]))
    story += [total, Spacer(1, 1.6 * cm)]

    linea = ancho * 0.32
    firmas = Table([["", "", ""], [Paragraph("Firma responsable", _FIRMA), "", Paragraph("Sello de conformidad", _FIRMA)]],
                   colWidths=[linea, ancho - 2 * linea, linea])
    firmas.setStyle(TableStyle([("LINEABOVE", (0, 1), (0, 1), 1, colors.HexColor(f"#{BORDE}")),
                                ("LINEABOVE", (2, 1), (2, 1), 1, colors.HexColor(f"#{BORDE}"))]))
    story.append(firmas)

    def pie(canvas, doc_):
        canvas.saveState()
        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(colors.HexColor(f"#{SUBTLE}"))
        canvas.drawString(doc_.leftMargin, 0.8 * cm, f"{d.empresa} · {d.titulo}")
        canvas.drawRightString(doc_.leftMargin + doc_.width, 0.8 * cm, f"Página {doc_.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=pie, onLaterPages=pie)
    return buf.getvalue()


# ---------------------------------------------------------------- Excel
def _relleno(color: str) -> PatternFill:
    return PatternFill("solid", fgColor=color)


def excel(d: DatosPlanilla) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = f"Planilla {d.mes:02d}-{d.anio}"
    ws.sheet_view.showGridLines = False
    n = len(COLUMNAS)
    ultima = get_column_letter(n)
    for i, c in enumerate(COLUMNAS, start=1):
        ws.column_dimensions[get_column_letter(i)].width = c[3]
    centrado = Alignment(horizontal="center", vertical="center")

    # Membrete: logo en la esquina (filas 1-4), empresa a su lado, NIT a la derecha y línea azul debajo
    for fila in range(1, 5):
        ws.row_dimensions[fila].height = 20
    logo = XlImage(str(LOGO))
    logo.width, logo.height = round(78 * logo.width / logo.height), 78  # 78 px de alto, proporción original
    ws.add_image(logo, "A1")
    ws["B2"] = d.empresa.upper()
    ws["B2"].font = Font(bold=True, size=13, color=TEXTO)
    ws["B3"] = "TRANSPORTE PESADO"
    ws["B3"].font = Font(size=8, color=SUBTLE)
    ws[f"{ultima}2"] = f"NIT: {d.nit}" if d.nit else ""
    ws[f"{ultima}2"].font = Font(size=9, color=MUTED)
    ws[f"{ultima}2"].alignment = Alignment(horizontal="right")
    azul = Side(style="medium", color=AZUL)
    for i in range(1, n + 1):
        ws.cell(row=4, column=i).border = Border(bottom=azul)

    # Título centrado
    for fila, texto, fuente in [(6, "DOCUMENTO CONTABLE", Font(size=8, color=SUBTLE)),
                                (7, d.titulo, Font(bold=True, size=15, color=TEXTO)),
                                (8, "Periodo consolidado · Documento para revisión", Font(size=9, color=SUBTLE))]:
        ws.merge_cells(f"A{fila}:{ultima}{fila}")
        celda = ws[f"A{fila}"]
        celda.value, celda.font, celda.alignment = texto, fuente, centrado
    ws.row_dimensions[7].height = 24

    # Recuadro de datos (fecha, responsable, estado)
    tercio = n // 3
    bloques = [(1, "Fecha de emisión", d.emision), (1 + tercio, "Responsable", d.responsable or "—"),
               (1 + 2 * tercio, "Estado", d.estado_texto)]
    for i in range(1, n + 1):
        ws.cell(row=10, column=i).fill = ws.cell(row=11, column=i).fill = _relleno(FONDO)
    for col, etiqueta, valor in bloques:
        ws.cell(row=10, column=col, value=etiqueta).font = Font(size=8, color=MUTED)
        v = ws.cell(row=11, column=col, value=valor)
        v.font = Font(bold=True, size=10, color=TEXTO)
        v.alignment = Alignment(horizontal="left")
        if isinstance(valor, date):
            v.number_format = "DD/MM/YYYY"

    # Tabla de pagos
    borde_l = Side(style="thin", color=BORDE)
    borde = Border(left=borde_l, right=borde_l, top=borde_l, bottom=borde_l)
    cab = 13
    for i, (_, titulo, _, _, num) in enumerate(COLUMNAS, start=1):
        c = ws.cell(row=cab, column=i, value=titulo)
        c.font, c.fill, c.border = Font(bold=True, size=10, color=TEXTO), _relleno(FONDO), borde
        c.alignment = Alignment(horizontal="right" if num else "left", vertical="center")
    ws.row_dimensions[cab].height = 22
    fila = cab
    for f in d.filas:
        fila += 1
        ws.row_dimensions[fila].height = 20
        for i, (k, _, _, _, num) in enumerate(COLUMNAS, start=1):
            v = f.get(k)
            c = ws.cell(row=fila, column=i, value=float(v) if isinstance(v, Decimal) else v)
            c.font, c.border = Font(size=10, color=TEXTO_2), borde
            c.alignment = Alignment(horizontal="right" if num else "left", vertical="center", wrap_text=not num)
            if isinstance(c.value, float):
                c.number_format = "#,##0.00"

    # Total del documento (fórmula, para que se recalcule si editan el libro)
    fila += 1
    col_liq = next(i for i, c in enumerate(COLUMNAS, start=1) if c[0] == "liquido_pagable")
    letra = get_column_letter(col_liq)
    for i in range(1, n + 1):
        ws.cell(row=fila, column=i).fill = _relleno(AZUL_50)
    etiqueta = ws.cell(row=fila, column=col_liq - 1, value="Total documento")
    etiqueta.font, etiqueta.alignment = Font(size=10, color=TEXTO_2), Alignment(horizontal="right")
    total = ws.cell(row=fila, column=col_liq, value=f"=SUM({letra}{cab + 1}:{letra}{fila - 1})" if d.filas else 0)
    total.font, total.number_format = Font(bold=True, size=11, color=TEXTO), '"Bs." #,##0.00'
    ws.row_dimensions[fila].height = 24

    # Firmas
    fila += 4
    gris = Side(style="thin", color=BORDE)
    for desde, hasta, texto in [(1, 2, "Firma responsable"), (n - 2, n, "Sello de conformidad")]:
        ws.merge_cells(start_row=fila, start_column=desde, end_row=fila, end_column=hasta)
        for i in range(desde, hasta + 1):
            ws.cell(row=fila, column=i).border = Border(top=gris)
        c = ws.cell(row=fila, column=desde, value=texto)
        c.font, c.alignment = Font(size=9, color=SUBTLE), Alignment(horizontal="center")

    # Impresión: A4 horizontal, una página de ancho, cabecera de tabla repetida
    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_title_rows = f"{cab}:{cab}"
    ws.freeze_panes = f"A{cab + 1}"

    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()
