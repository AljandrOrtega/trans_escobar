"""UC-16 Exportar e imprimir comprobantes (PDF con membrete) y reportes (Excel)."""
from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.core.config import settings
from app.core.timeutils import ahora

Columna = tuple[str, str]  # (clave en el dict, título)

XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
PDF = "application/pdf"


def _valor(v):
    if isinstance(v, Decimal):
        return float(v)
    if isinstance(v, Enum):
        return v.value
    return v


def _fmt(v) -> str:
    v = _valor(v)
    if v is None:
        return ""
    if isinstance(v, float):
        return f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    if isinstance(v, datetime):
        return v.astimezone(settings.tz).strftime("%d/%m/%Y %H:%M")
    if isinstance(v, date):
        return v.strftime("%d/%m/%Y")
    return str(v)


# ---------------- Excel ----------------
def excel(titulo: str, columnas: list[Columna], filas: list[dict], subtitulo: str | None = None) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = titulo[:31]
    ws.append([titulo])
    ws["A1"].font = Font(bold=True, size=14)
    ws.append([subtitulo or f"Generado: {_fmt(ahora())}"])
    ws.append([])
    ws.append([t for _, t in columnas])
    head = PatternFill("solid", fgColor="1F3A5F")
    for i in range(1, len(columnas) + 1):
        c = ws.cell(row=4, column=i)
        c.font, c.fill, c.alignment = Font(bold=True, color="FFFFFF"), head, Alignment(horizontal="center")
    for f in filas:
        ws.append([_valor(f.get(k)) for k, _ in columnas])
    for i, (k, t) in enumerate(columnas, start=1):
        largo = max([len(t)] + [len(_fmt(f.get(k))) for f in filas[:200]])
        ws.column_dimensions[get_column_letter(i)].width = min(max(10, largo + 2), 50)
        for row in ws.iter_rows(min_row=5, min_col=i, max_col=i):
            for cell in row:
                if isinstance(cell.value, float):
                    cell.number_format = "#,##0.00"
                elif isinstance(cell.value, (date, datetime)):
                    cell.number_format = "DD/MM/YYYY"
                    if isinstance(cell.value, datetime) and cell.value.tzinfo:
                        cell.value = cell.value.astimezone(settings.tz).replace(tzinfo=None)
    ws.freeze_panes = "A5"
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


# ---------------- PDF ----------------
_styles = getSampleStyleSheet()


def _membrete(empresa: str, nit: str, titulo: str) -> list:
    return [Paragraph(f"<b>{empresa}</b>", _styles["Title"]),
            Paragraph(f"NIT: {nit}" if nit else "", _styles["Normal"]),
            Spacer(1, 6),
            Paragraph(f"<b>{titulo}</b>", _styles["Heading2"]),
            Paragraph(f"Emitido: {_fmt(ahora())}", _styles["Normal"]),
            Spacer(1, 10)]


def _tabla(data: list[list], anchos=None, cabecera=True) -> Table:
    t = Table(data, colWidths=anchos, hAlign="LEFT")
    estilo = [("GRID", (0, 0), (-1, -1), 0.4, colors.grey), ("FONTSIZE", (0, 0), (-1, -1), 9),
              ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]
    if cabecera:
        estilo += [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F3A5F")),
                   ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold")]
    t.setStyle(TableStyle(estilo))
    return t


def pdf_tabla(empresa: str, nit: str, titulo: str, columnas: list[Columna], filas: list[dict],
              subtitulo: str | None = None) -> bytes:
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=1.5 * cm, rightMargin=1.5 * cm,
                            topMargin=1.5 * cm, bottomMargin=1.5 * cm, title=titulo)
    story = _membrete(empresa, nit, titulo)
    if subtitulo:
        story += [Paragraph(subtitulo, _styles["Normal"]), Spacer(1, 6)]
    data = [[t for _, t in columnas]] + [[_fmt(f.get(k)) for k, _ in columnas] for f in filas]
    story.append(_tabla(data))
    doc.build(story)
    return buf.getvalue()


def pdf_liquidacion(empresa: str, nit: str, liq: dict, viaje) -> bytes:
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.5 * cm,
                            bottomMargin=1.5 * cm, title=f"Liquidación {viaje.codigo}")
    story = _membrete(empresa, nit, f"HOJA DE LIQUIDACIÓN FINAL DE FLETE — {viaje.codigo}")
    b = viaje.boleta
    datos = [
        ["Cliente", viaje.cliente.razon_social, "NIT", viaje.cliente.nit],
        ["Producto", viaje.producto.nombre, "Ruta", viaje.ruta.nombre],
        ["Tractocamión", viaje.tractocamion.placa, "Semirremolque", viaje.semirremolque_placa or "—"],
        ["Conductor", viaje.conductor.nombre_completo, "CI", viaje.conductor.ci],
        ["Boleta N°", b.numero_boleta if b else "", "Fecha boleta", _fmt(b.fecha_emision) if b else ""],
        ["Peso bruto (kg)", _fmt(b.peso_bruto_kg) if b else "", "Tara (kg)", _fmt(b.tara_kg) if b else ""],
        ["Peso neto (kg)", _fmt(b.peso_neto_kg) if b else "", "Distancia (km)", _fmt(viaje.distancia_km)],
    ]
    story += [_tabla(datos, [3.2 * cm, 5.3 * cm, 3.2 * cm, 5.3 * cm], cabecera=False), Spacer(1, 12)]
    moneda = liq["moneda_tarifa"].value if hasattr(liq["moneda_tarifa"], "value") else liq["moneda_tarifa"]
    flete = [["Concepto", "Monto (Bs)"],
             [f"Toneladas netas × tarifa ({_fmt(liq['toneladas_netas'])} t × {moneda} {_fmt(liq['precio_tonelada'])}"
              + (f" × TC {_fmt(liq['tipo_cambio'])}" if liq.get("tipo_cambio") else "") + ")", _fmt(liq["subtotal_flete"])],
             ["(−) Descuento por merma", _fmt(liq["descuento_merma"])],
             [f"(−) Retenciones {liq.get('detalle_retenciones') or ''}".strip(), _fmt(liq["retenciones"])],
             ["TOTAL FLETE NETO A COBRAR", _fmt(liq["total_flete_neto"])]]
    story += [Paragraph("<b>Liquidación del flete</b>", _styles["Heading3"]), _tabla(flete, [12 * cm, 5 * cm]),
              Spacer(1, 12)]
    saldo = liq["saldo_conductor"]
    texto_saldo = ("El conductor devuelve" if saldo > 0 else "La empresa reembolsa al conductor" if saldo < 0
                   else "Sin saldo pendiente")
    regul = liq["regularizacion_saldo"].value if hasattr(liq["regularizacion_saldo"], "value") else liq["regularizacion_saldo"]
    conc = [["Conciliación de viáticos", "Monto (Bs)"],
            ["Fondos entregados (viáticos, peajes, combustible)", _fmt(liq["total_fondos_entregados"])],
            ["Gastos rendidos en ruta", _fmt(liq["total_gastos_rendidos"])],
            [f"{texto_saldo} — regularización: {regul}", _fmt(abs(saldo))]]
    story += [Paragraph("<b>Conciliación de viáticos</b>", _styles["Heading3"]), _tabla(conc, [12 * cm, 5 * cm]),
              Spacer(1, 30)]
    estado = liq["estado"].value if hasattr(liq.get("estado"), "value") else liq.get("estado")
    story.append(Paragraph(f"Estado: <b>{estado}</b>" + (f" — cerrada el {_fmt(liq['cerrado_en'])}"
                                                          if liq.get("cerrado_en") else ""), _styles["Normal"]))
    story += [Spacer(1, 40), _tabla([["_______________________", "_______________________"],
                                     ["Contador", "Conductor"]], [8.5 * cm, 8.5 * cm], cabecera=False)]
    doc.build(story)
    return buf.getvalue()


def pdf_ejecutivo(empresa: str, nit: str, periodo: str, filtros: str, kpis: dict, unidades: list[dict],
                  clientes: list[dict]) -> bytes:
    """UC-22 'Exportar Reporte PDF': resumen ejecutivo de rentabilidad."""
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.5 * cm,
                            bottomMargin=1.5 * cm, title="Dashboard ejecutivo de rentabilidad")
    story = _membrete(empresa, nit, "DASHBOARD EJECUTIVO DE RENTABILIDAD")
    story += [Paragraph(periodo, _styles["Normal"]), Paragraph(filtros, _styles["Normal"]), Spacer(1, 10)]
    res = [["Concepto", "Monto (Bs)"],
           [f"Ingresos brutos por fletes ({kpis['viajes_liquidados']} operaciones)", _fmt(kpis["ingresos"])],
           ["(−) Gastos de ruta y diésel", _fmt(kpis["gastos_ruta"])],
           ["(−) Sueldos y comisiones", _fmt(kpis["costo_personal"])],
           ["(−) Mantenimiento", _fmt(kpis["mantenimiento"])],
           ["UTILIDAD NETA REAL", _fmt(kpis["utilidad_neta"])],
           ["Margen de rentabilidad", f"{_fmt(kpis['margen_porcentaje'])} %"]]
    story += [Paragraph("<b>Consolidado del periodo</b>", _styles["Heading3"]), _tabla(res, [12 * cm, 5 * cm]),
              Spacer(1, 12)]
    if unidades:
        data = [["Placa", "Viajes", "Ingreso", "Costos", "Utilidad", "Margen %"]] + [
            [u["placa"], u["viajes"], _fmt(u["ingreso"]), _fmt(u["ingreso"] - u["utilidad"]), _fmt(u["utilidad"]),
             _fmt(u["margen_porcentaje"])] for u in unidades]
        story += [Paragraph("<b>Ganancia neta por tractocamión</b>", _styles["Heading3"]), _tabla(data), Spacer(1, 12)]
    if clientes:
        data = [["Cliente", "Viajes", "Toneladas", "Ingreso", "Utilidad", "Margen %"]] + [
            [c["cliente"], c["viajes"], _fmt(c["toneladas"]), _fmt(c["ingreso"]), _fmt(c["utilidad"]),
             _fmt(c["margen_porcentaje"])] for c in clientes]
        story += [Paragraph("<b>Rentabilidad por cliente</b>", _styles["Heading3"]), _tabla(data)]
    doc.build(story)
    return buf.getvalue()
