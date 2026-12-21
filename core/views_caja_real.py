from django.apps import apps
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_GET
from .services_caja_real import buscar_catalogo_real, calcular_esperado_corte, resolver_membresia_activa


@login_required
@require_GET
def api_cortes_real(request):
    CorteCaja = apps.get_model("core", "CorteCaja")
    memb = resolver_membresia_activa(request.user)
    if memb is None and not request.user.is_superuser:
        return JsonResponse({"ok": False, "error": "Usuario sin membresia activa"}, status=403)

    qs = CorteCaja.objects.order_by("-id")
    if memb is not None and not (request.user.is_superuser and request.GET.get("all") == "1"):
        qs = qs.filter(institucion=memb.institucion)

    cortes = []
    for c in qs[:50]:
        cortes.append({
            "id": c.id,
            "folio": c.folio,
            "institucion_id": c.institucion_id,
            "estado": c.estado,
            "fondo_inicial": str(c.fondo_inicial),
            "total_cobros": str(c.total_cobros),
            "total_retiros_efectivo": str(c.total_retiros_efectivo),
            "efectivo_esperado_calc": str(calcular_esperado_corte(c)),
            "efectivo_contado": None if c.efectivo_contado is None else str(c.efectivo_contado),
            "diferencia": str(c.diferencia),
        })
    return JsonResponse({"ok": True, "cortes": cortes})


@login_required
@require_GET
def api_catalogo_real(request):
    q = request.GET.get("q", "")
    modalidad = request.GET.get("modalidad", "")
    limite = min(max(int(request.GET.get("limit", "40") or "40"), 1), 200)
    items = buscar_catalogo_real(
        query=q,
        modalidad=modalidad,
        solo_activos=request.GET.get("todos") != "1",
        limite=limite,
    )
    return JsonResponse({"ok": True, "count": len(items), "items": items})
