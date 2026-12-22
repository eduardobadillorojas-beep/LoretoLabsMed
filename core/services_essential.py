from decimal import Decimal
from django.apps import apps
from django.db.models import Q, Sum


def buscar_tipos_estudio(query="", solo_activos=True, limite=50):
    TipoEstudio = apps.get_model("core", "TipoEstudio")
    qs = TipoEstudio.objects.all()
    campos = {f.name for f in TipoEstudio._meta.fields}

    if solo_activos and "activo" in campos:
        qs = qs.filter(activo=True)

    if query:
        q = query.strip()
        filtro = Q(nombre__icontains=q)
        for campo in ("codigo", "clave", "categoria", "modalidad"):
            if campo in campos:
                filtro |= Q(**{f"{campo}__icontains": q})
        qs = qs.filter(filtro)

    orden = ["nombre"] if "nombre" in campos else ["pk"]
    return qs.order_by(*orden)[:limite]


def resumen_financiero_core(institucion=None):
    Cobro = apps.get_model("core", "Cobro")
    PagoCobro = apps.get_model("core", "PagoCobro")
    CargoPaciente = apps.get_model("core", "CargoPaciente")
    CorteCaja = apps.get_model("core", "CorteCaja")
    MovimientoCaja = apps.get_model("core", "MovimientoCaja")

    def aplicar_inst(qs):
        if institucion is not None and hasattr(qs.model, "institucion"):
            return qs.filter(institucion=institucion)
        return qs

    def sumar_primer_campo(qs, candidatos):
        campos = {f.name for f in qs.model._meta.fields}
        for campo in candidatos:
            if campo in campos:
                val = qs.aggregate(total=Sum(campo))["total"]
                return val if val is not None else Decimal("0.00")
        return Decimal("0.00")

    cobros_qs = aplicar_inst(Cobro.objects.all())
    pagos_qs = aplicar_inst(PagoCobro.objects.all())
    cargos_qs = aplicar_inst(CargoPaciente.objects.all())
    cortes_qs = aplicar_inst(CorteCaja.objects.all())
    movs_qs = aplicar_inst(MovimientoCaja.objects.all())

    return {
        "cobros_count": cobros_qs.count(),
        "pagos_count": pagos_qs.count(),
        "cargos_count": cargos_qs.count(),
        "cortes_count": cortes_qs.count(),
        "movimientos_count": movs_qs.count(),
        "total_cobros": str(sumar_primer_campo(cobros_qs, ("total", "monto", "importe", "monto_total"))),
        "total_pagos": str(sumar_primer_campo(pagos_qs, ("monto", "importe", "total"))),
        "total_cargos": str(sumar_primer_campo(cargos_qs, ("total", "monto", "importe", "subtotal"))),
        "total_movimientos": str(sumar_primer_campo(movs_qs, ("monto_neto", "monto", "importe"))),
    }
