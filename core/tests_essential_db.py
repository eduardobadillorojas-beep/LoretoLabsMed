from django.test import TestCase
from .services_essential import buscar_tipos_estudio, resumen_financiero_core


class EssentialDbTests(TestCase):
    def test_resumen_financiero_retorna_claves(self):
        res = resumen_financiero_core()
        for clave in ("cobros_count", "pagos_count", "cargos_count", "cortes_count", "movimientos_count"):
            self.assertIn(clave, res)

    def test_buscar_tipos_estudio_sin_error(self):
        qs = buscar_tipos_estudio(query="", solo_activos=False, limite=10)
        self.assertLessEqual(qs.count(), 10)
