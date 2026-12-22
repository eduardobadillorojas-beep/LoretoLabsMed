from decimal import Decimal
from django.apps import apps
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST
from .services_caja_real import (
    calcular_esperado_corte,
    cerrar_corte_caja_real,
    registrar_retiro_efectivo_corte,
    resolver_membresia_activa,
)
from .services_cobros_corte import registrar_cobro_en_corte
from .ticket_pdf import generar_ticket_termico_pdf


@login_required
@require_GET
def panel_caja_html(request):
    memb = resolver_membresia_activa(request.user)
    if memb is None and not request.user.is_superuser:
        return HttpResponse("Usuario sin membresia activa.", status=403)

    CorteCaja = apps.get_model("core", "CorteCaja")
    qs = CorteCaja.objects.order_by("-id")
    if memb is not None and not request.user.is_superuser:
        qs = qs.filter(institucion=memb.institucion)

    cortes = list(qs[:20])
    corte_abierta = next((c for c in cortes if c.estado == "ABIERTA"), None)
    esperado_abierta = calcular_esperado_corte(corte_abierta) if corte_abierta else Decimal("0.00")

    return render(
        request,
        "core/panel_caja.html",
        {
            "membresia": memb,
            "cortes": cortes,
            "corte_abierta": corte_abierta,
            "esperado_abierta": f"{esperado_abierta:.2f}",
        },
    )


@login_required
@require_POST
def retiro_caja_html(request):
    memb = resolver_membresia_activa(request.user)
    if memb is None and not request.user.is_superuser:
        return HttpResponse("Usuario sin membresia activa.", status=403)

    corte_id = int(request.POST.get("corte_id", "0") or "0")
    monto = request.POST.get("monto", "0")
    motivo = request.POST.get("motivo", "").strip()
    try:
        registrar_retiro_efectivo_corte(corte_id=corte_id, monto=monto, motivo=motivo)
        messages.success(request, "Retiro registrado en el corte abierto.")
    except Exception as exc:
        messages.error(request, f"No se pudo registrar el retiro: {exc}")
    return redirect("essential_panel_caja")


@login_required
@require_POST
def cierre_caja_html(request):
    memb = resolver_membresia_activa(request.user)
    if memb is None and not request.user.is_superuser:
        return HttpResponse("Usuario sin membresia activa.", status=403)

    corte_id = int(request.POST.get("corte_id", "0") or "0")
    efectivo_contado = request.POST.get("efectivo_contado", "0")
    observaciones = request.POST.get("observaciones", "").strip()
    doble = request.POST.get("doble_confirmacion") == "on"
    try:
        corte = cerrar_corte_caja_real(
            corte_id=corte_id,
            efectivo_contado=efectivo_contado,
            observaciones=observaciones,
            doble_confirmacion=doble,
        )
        messages.success(request, f"Corte {corte.folio} cerrado. Diferencia: {corte.diferencia:.2f}")
    except Exception as exc:
        messages.error(request, f"No se pudo cerrar el corte: {exc}")
    return redirect("essential_panel_caja")


@login_required
@require_GET
def ticket_corte_pdf(request, corte_id):
    CorteCaja = apps.get_model("core", "CorteCaja")
    corte = CorteCaja.objects.select_related("institucion").get(pk=corte_id)
    memb = resolver_membresia_activa(request.user)
    if memb is None and not request.user.is_superuser:
        return HttpResponse("Usuario sin membresia activa.", status=403)
    if memb is not None and not request.user.is_superuser and corte.institucion_id != memb.institucion_id:
        return HttpResponse("Corte fuera de la institucion activa.", status=403)

    esperado = calcular_esperado_corte(corte)
    contado = corte.efectivo_contado if corte.efectivo_contado is not None else esperado
    pdf_bytes = generar_ticket_termico_pdf({
        "institucion": str(corte.institucion),
        "folio": corte.folio,
        "fecha_str": timezone.localtime().strftime("%Y-%m-%d %H:%M"),
        "cajero": request.user.get_username(),
        "paciente": "Corte de Caja",
        "items": [
            ("Fondo inicial", 1, f"{corte.fondo_inicial:.2f}"),
            ("Total cobros", int(corte.numero_cobros or 0), f"{corte.total_cobros:.2f}"),
            ("Retiros efectivo", int(corte.numero_movimientos or 0), f"{corte.total_retiros_efectivo:.2f}"),
        ],
        "subtotal_str": f"{esperado:.2f}",
        "recibido_str": f"{contado:.2f}",
        "cambio_str": f"{corte.diferencia:.2f}",
        "metodo_pago": "efectivo",
        "estado_caja": corte.estado,
    })
    resp = HttpResponse(pdf_bytes, content_type="application/pdf")
    resp["Content-Disposition"] = f'inline; filename="{corte.folio}.pdf"'
    return resp


@login_required
@require_POST
def cobro_caja_html(request):
    memb = resolver_membresia_activa(request.user)
    if memb is None and not request.user.is_superuser:
        return HttpResponse("Usuario sin membresia activa.", status=403)

    institucion_id = memb.institucion_id if memb is not None else int(request.POST.get("institucion_id", "1") or "1")
    paciente_raw = request.POST.get("paciente_id", "").strip()
    paciente_id = int(paciente_raw) if paciente_raw else None
    monto_total = request.POST.get("monto_total", "0")
    recibido_raw = request.POST.get("monto_recibido", "").strip()
    monto_recibido = recibido_raw if recibido_raw else None
    forma_pago = request.POST.get("forma_pago", "EFECTIVO").strip()
    referencia = request.POST.get("referencia", "").strip()

    try:
        cobro, corte = registrar_cobro_en_corte(
            institucion_id=institucion_id,
            usuario_id=request.user.pk,
            paciente_id=paciente_id,
            monto_total=monto_total,
            monto_recibido=monto_recibido,
            forma_pago=forma_pago,
            referencia=referencia,
        )
        messages.success(
            request,
            f"Cobro {cobro.folio} registrado en {corte.folio}. Cambio: {cobro.cambio:.2f}",
        )
    except Exception as exc:
        messages.error(request, f"No se pudo registrar el cobro: {exc}")
    return redirect("essential_panel_caja")
