from decimal import Decimal
from django.apps import apps
from django.db import transaction
from django.utils import timezone
from .services_caja_real import calcular_esperado_corte


@transaction.atomic
def registrar_cobro_en_corte(
    *,
    institucion_id,
    usuario_id,
    monto_total,
    paciente_id=None,
    monto_recibido=None,
    forma_pago="EFECTIVO",
    referencia="",
):
    CorteCaja = apps.get_model("core", "CorteCaja")
    Cobro = apps.get_model("core", "Cobro")
    PagoCobro = apps.get_model("core", "PagoCobro")
    Paciente = apps.get_model("core", "Paciente")

    corte = (
        CorteCaja.objects.select_for_update()
        .filter(institucion_id=institucion_id, estado="ABIERTA")
        .order_by("-id")
        .first()
    )
    if corte is None:
        raise ValueError("No hay una CorteCaja ABIERTA para la institucion.")

    if paciente_id is None:
        qs_pac = Paciente.objects.all()
        if hasattr(Paciente, "institucion_id"):
            qs_pac = qs_pac.filter(institucion_id=institucion_id)
        pac = qs_pac.order_by("id").first()
        if pac is None:
            raise ValueError("Se requiere paciente_id para registrar el cobro.")
        paciente_id = pac.pk

    total = Decimal(str(monto_total))
    if total <= Decimal("0.00"):
        raise ValueError("El monto del cobro debe ser mayor a 0.00.")

    recibido = Decimal(str(monto_recibido)) if monto_recibido is not None else total
    forma = (forma_pago or "EFECTIVO").upper().strip()
    if forma == "EFECTIVO" and recibido < total:
        raise ValueError("El monto recibido en efectivo no puede ser menor al total.")

    cambio = (recibido - total) if forma == "EFECTIVO" else Decimal("0.00")
    ahora = timezone.now()
    folio = f"CB-{ahora.strftime('%Y%m%d')}-{int(ahora.timestamp())}"

    cobro_kwargs = {
        "folio": folio,
        "institucion_id": institucion_id,
        "paciente_id": paciente_id,
        "forma_pago": forma,
        "total": total,
        "monto_recibido": recibido,
        "cambio": cambio,
        "estado": "PAGADO",
    }
    campos_cobro = {f.name for f in Cobro._meta.fields}
    if "creado_por_id" in campos_cobro:
        cobro_kwargs["creado_por_id"] = usuario_id
    if "creado_el" in campos_cobro:
        cobro_kwargs["creado_el"] = ahora

    cobro = Cobro.objects.create(**cobro_kwargs)

    pago_kwargs = {
        "cobro": cobro,
        "forma_pago": forma,
        "monto": total,
    }
    campos_pago = {f.name for f in PagoCobro._meta.fields}
    if "referencia" in campos_pago and referencia:
        pago_kwargs["referencia"] = referencia
    if "creado_el" in campos_pago:
        pago_kwargs["creado_el"] = ahora
    PagoCobro.objects.create(**pago_kwargs)

    corte.total_cobros = (corte.total_cobros or Decimal("0.00")) + total
    corte.total_neto = (corte.total_neto or Decimal("0.00")) + total
    corte.numero_cobros = (corte.numero_cobros or 0) + 1

    if forma == "EFECTIVO":
        corte.total_efectivo = (corte.total_efectivo or Decimal("0.00")) + total
    elif forma == "TARJETA":
        corte.total_tarjeta = (corte.total_tarjeta or Decimal("0.00")) + total
    elif forma == "TRANSFERENCIA":
        corte.total_transferencia = (corte.total_transferencia or Decimal("0.00")) + total
    else:
        corte.total_otro = (corte.total_otro or Decimal("0.00")) + total

    corte.efectivo_esperado = calcular_esperado_corte(corte)
    corte.save(
        update_fields=[
            "total_cobros",
            "total_neto",
            "numero_cobros",
            "total_efectivo",
            "total_tarjeta",
            "total_transferencia",
            "total_otro",
            "efectivo_esperado",
        ]
    )
    return cobro, corte
