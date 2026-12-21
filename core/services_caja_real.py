from decimal import Decimal
from django.apps import apps
from django.db import transaction
from django.utils import timezone


def resolver_membresia_activa(user):
    if not user or not user.is_authenticated:
        return None
    Membresia = apps.get_model("core", "MembresiaInstitucion")
    return (
        Membresia.objects.filter(usuario=user, activa=True)
        .select_related("institucion", "area")
        .order_by("id")
        .first()
    )


def calcular_esperado_corte(corte):
    fondo = corte.fondo_inicial or Decimal("0.00")
    entradas = corte.total_entradas_efectivo or Decimal("0.00")
    retiros = corte.total_retiros_efectivo or Decimal("0.00")
    reembolsos = corte.reembolso_efectivo or Decimal("0.00")
    cobros_ef = corte.total_efectivo or Decimal("0.00")
    # Si total_efectivo ya viene consolidado en el corte, se usa; si no, queda en 0.00
    base_cobros = cobros_ef if (corte.total_cobros or Decimal("0.00")) > 0 else Decimal("0.00")
    return fondo + base_cobros + entradas - retiros - reembolsos


@transaction.atomic
def registrar_retiro_efectivo_corte(*, corte_id, monto, motivo=""):
    CorteCaja = apps.get_model("core", "CorteCaja")
    corte = CorteCaja.objects.select_for_update().get(pk=corte_id, estado="ABIERTA")
    retiro = Decimal(str(monto))
    if retiro <= Decimal("0.00"):
        raise ValueError("El retiro debe ser mayor a 0.00.")

    corte.total_retiros_efectivo = (corte.total_retiros_efectivo or Decimal("0.00")) + retiro
    corte.numero_movimientos = (corte.numero_movimientos or 0) + 1
    corte.efectivo_esperado = calcular_esperado_corte(corte)
    if motivo:
        prev = corte.observaciones_cierre or ""
        nota = f"[RETIRO {retiro:.2f}] {motivo}"
        corte.observaciones_cierre = f"{prev}\n{nota}".strip()

    corte.save(
        update_fields=[
            "total_retiros_efectivo",
            "numero_movimientos",
            "efectivo_esperado",
            "observaciones_cierre",
        ]
    )
    return corte


@transaction.atomic
def cerrar_corte_caja_real(*, corte_id, efectivo_contado, observaciones="", doble_confirmacion=True):
    CorteCaja = apps.get_model("core", "CorteCaja")
    corte = CorteCaja.objects.select_for_update().get(pk=corte_id, estado="ABIERTA")
    contado = Decimal(str(efectivo_contado))
    esperado = calcular_esperado_corte(corte)

    corte.efectivo_esperado = esperado
    corte.efectivo_contado = contado
    corte.diferencia = contado - esperado
    corte.estado = "CERRADA"
    corte.cerrado_el = timezone.now()
    corte.confirmacion_primera = True
    corte.confirmacion_segunda = bool(doble_confirmacion)
    if observaciones:
        corte.observaciones_cierre = observaciones

    corte.save(
        update_fields=[
            "efectivo_esperado",
            "efectivo_contado",
            "diferencia",
            "estado",
            "cerrado_el",
            "confirmacion_primera",
            "confirmacion_segunda",
            "observaciones_cierre",
        ]
    )
    return corte


def buscar_catalogo_real(query="", modalidad="", solo_activos=True, limite=50):
    TipoEstudio = apps.get_model("core", "TipoEstudio")
    qs = TipoEstudio.objects.all()
    if solo_activos:
        qs = qs.filter(activo=True)
    if modalidad:
        qs = qs.filter(modalidad__iexact=modalidad.strip())
    if query:
        q = query.strip()
        qs = qs.filter(nombre__icontains=q) | qs.filter(codigo__icontains=q)
    return list(
        qs.order_by("codigo", "nombre").values(
            "id",
            "codigo",
            "nombre",
            "modalidad",
            "activo",
            "tiempo_estimado",
        )[:limite]
    )
