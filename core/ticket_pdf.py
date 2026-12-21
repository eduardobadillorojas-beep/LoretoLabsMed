from io import BytesIO
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas


def generar_ticket_termico_pdf(ticket_data: dict) -> bytes:
    """
    ticket_data esperado:
      institucion, folio, fecha_str, cajero, paciente,
      items: list[tuple[str, int, str]],
      subtotal_str, recibido_str, cambio_str, metodo_pago, estado_caja
    """
    ancho = 80 * mm
    items = ticket_data.get("items", [])
    alto = max(140 * mm, (95 + len(items) * 7) * mm)

    buf = BytesIO()
    c = canvas.Canvas(buf, pagesize=(ancho, alto))
    y = alto - 8 * mm

    def linea(texto, size=8, bold=False, step=4.2):
        nonlocal y
        c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        c.drawString(4 * mm, y, str(texto)[:44])
        y -= step * mm

    linea(ticket_data.get("institucion", "LORETO ONE"), size=10, bold=True, step=5)
    linea(f"Folio: {ticket_data.get('folio', '-')}", size=8)
    linea(f"Fecha: {ticket_data.get('fecha_str', '-')}", size=7.5)
    linea(f"Cajero: {ticket_data.get('cajero', '-')}", size=7.5)
    linea(f"Paciente: {ticket_data.get('paciente', '-')}", size=7.5)
    linea("-" * 42, size=7, step=3.5)

    for nombre, cant, subtotal in items:
        linea(f"{cant}x {nombre}", size=7.5, bold=True, step=3.6)
        c.setFont("Helvetica", 7.5)
        c.drawRightString(ancho - 4 * mm, y + 3.6 * mm, f"${subtotal}")

    linea("-" * 42, size=7, step=3.5)
    linea(f"Total:    ${ticket_data.get('subtotal_str', '0.00')}", size=8.5, bold=True)
    linea(f"Recibido: ${ticket_data.get('recibido_str', '0.00')}", size=8)
    linea(f"Cambio:   ${ticket_data.get('cambio_str', '0.00')}", size=8, bold=True)
    linea(f"Metodo:   {ticket_data.get('metodo_pago', 'efectivo')}", size=7.5)
    linea(f"Corte:    {ticket_data.get('estado_caja', 'abierta')}", size=7.5)

    c.showPage()
    c.save()
    return buf.getvalue()
