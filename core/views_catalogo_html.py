from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET
from .services_caja_real import buscar_catalogo_real, resolver_membresia_activa


@login_required
@require_GET
def catalogo_essential_html(request):
    memb = resolver_membresia_activa(request.user)
    if memb is None and not request.user.is_superuser:
        return HttpResponse("Usuario sin membresia activa.", status=403)

    q = request.GET.get("q", "").strip()
    modalidad = request.GET.get("modalidad", "").strip()
    solo_activos = request.GET.get("todos") != "1"
    items = buscar_catalogo_real(query=q, modalidad=modalidad, solo_activos=solo_activos, limite=100)

    return render(
        request,
        "core/catalogo_essential.html",
        {
            "q": q,
            "modalidad": modalidad,
            "solo_activos": solo_activos,
            "items": items,
            "total_mostrados": len(items),
        },
    )
