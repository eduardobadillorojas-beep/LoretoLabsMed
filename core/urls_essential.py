from django.urls import path
from .views_caja_html import cierre_caja_html, cobro_caja_html, panel_caja_html, retiro_caja_html, ticket_corte_pdf
from .views_catalogo_html import catalogo_essential_html
from .views_caja_real import api_catalogo_real, api_cortes_real
from .views_essential import api_resumen_essential, exportar_cortes_csv

urlpatterns = [
    path("catalogo/", catalogo_essential_html, name="essential_catalogo"),
    path("caja/", panel_caja_html, name="essential_panel_caja"),
    path("caja/cobro/", cobro_caja_html, name="essential_cobro_caja"),
    path("caja/retiro/", retiro_caja_html, name="essential_retiro_caja"),
    path("caja/cierre/", cierre_caja_html, name="essential_cierre_caja"),
    path("caja/<int:corte_id>/ticket.pdf", ticket_corte_pdf, name="essential_ticket_corte_pdf"),
    path("api/resumen/", api_resumen_essential, name="essential_api_resumen"),
    path("api/cortes/", api_cortes_real, name="essential_api_cortes"),
    path("api/catalogo/", api_catalogo_real, name="essential_api_catalogo"),
    path("api/cortes.csv", exportar_cortes_csv, name="essential_cortes_csv"),
]
