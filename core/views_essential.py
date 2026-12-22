import csv
from io import StringIO
from django.apps import apps
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
from django.views.decorators.http import require_GET
from .services_essential import buscar_tipos_estudio, resumen_financiero_core


def _obtener_institucion_usuario(user):
    inst = getattr(user, "institucion_activa", None) or getattr(user, "institucion", None)
    if inst is not None:
        return inst
    Membresia = apps.get_model("core", "MembresiaInstitucion")
    campos = {f.name for f in Membresia._meta.fields}
    if "usuario" in campos and "institucion" in campos:
        filtro = {"usuario": user}
        if "activa" in campos:
            filtro["activa"] = True
        memb = Membresia.objects.filter(**filtro).select_related("institucion").first()
        if memb:
            return memb.institucion
    return None


@login_required
@require_GET
def api_resumen_essential(request):
    inst = _obtener_institucion_usuario(request.user)
    if inst is None and not request.user.is_superuser:
        return JsonResponse({"ok": False, "error": "Sin institucion asociada"}, status=403)
    data = resumen_financiero_core(institucion=None if request.user.is_superuser and request.GET.get("all") == "1" else inst)
    return JsonResponse({"ok": True, "institucion_id": getattr(inst, "pk", None), "resumen": data})


@login_required
@require_GET
def api_catalogo_buscar(request):
    q = request.GET.get("q", "")
    limite = min(max(int(request.GET.get("limit", "30") or "30"), 1), 100)
    qs = buscar_tipos_estudio(query=q, solo_activos=request.GET.get("todos") != "1", limite=limite)
    items = list(qs.values()[:limite])
    return JsonResponse({"ok": True, "count": len(items), "items": items})


@login_required
@require_GET
def exportar_cortes_csv(request):
    CorteCaja = apps.get_model("core", "CorteCaja")
    inst = _obtener_institucion_usuario(request.user)
    qs = CorteCaja.objects.all().order_by("-pk")
    if inst is not None and not request.user.is_superuser and hasattr(CorteCaja, "institucion"):
        qs = qs.filter(institucion=inst)
    elif inst is None and not request.user.is_superuser:
        return HttpResponse("Sin institucion asociada", status=403)

    campos = [f.name for f in CorteCaja._meta.fields]
    buf = StringIO()
    writer = csv.writer(buf)
    writer.writerow(campos)
    for obj in qs[:500]:
        writer.writerow([getattr(obj, c, "") for c in campos])

    resp = HttpResponse(buf.getvalue(), content_type="text/csv; charset=utf-8")
    resp["Content-Disposition"] = 'attachment; filename="cortes_caja_loreto.csv"'
    return resp
