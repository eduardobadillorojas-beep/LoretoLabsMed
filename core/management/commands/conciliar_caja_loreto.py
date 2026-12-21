from decimal import Decimal
from django.apps import apps
from django.core.management.base import BaseCommand
from core.services_caja_real import calcular_esperado_corte


class Command(BaseCommand):
    help = "Concilia cortes de caja contra Cobro, PagoCobro y CargoPaciente (solo lectura por defecto)."

    def add_arguments(self, parser):
        parser.add_argument("--aplicar", action="store_true", help="Actualiza efectivo_esperado y diferencia.")

    def handle(self, *args, **options):
        CorteCaja = apps.get_model("core", "CorteCaja")
        Cobro = apps.get_model("core", "Cobro")
        PagoCobro = apps.get_model("core", "PagoCobro")
        CargoPaciente = apps.get_model("core", "CargoPaciente")

        self.stdout.write(
            f"Totales globales -> Cobro={Cobro.objects.count()} "
            f"PagoCobro={PagoCobro.objects.count()} CargoPaciente={CargoPaciente.objects.count()}"
        )

        for corte in CorteCaja.objects.order_by("id"):
            esperado = calcular_esperado_corte(corte)
            contado = corte.efectivo_contado if corte.efectivo_contado is not None else esperado
            diff = contado - esperado
            self.stdout.write(
                f"Corte id={corte.id} folio={corte.folio} estado={corte.estado} "
                f"esperado={esperado:.2f} contado={contado:.2f} diff_calc={diff:.2f} diff_db={corte.diferencia:.2f}"
            )
            if options["aplicar"] and corte.estado == "ABIERTA":
                corte.efectivo_esperado = esperado
                corte.diferencia = Decimal("0.00")
                corte.save(update_fields=["efectivo_esperado", "diferencia"])
