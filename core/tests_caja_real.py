from decimal import Decimal
from django.test import TestCase
from core.services_caja_real import buscar_catalogo_real, calcular_esperado_corte


class FakeCorte:
    fondo_inicial = Decimal("1000.00")
    total_cobros = Decimal("300.00")
    total_efectivo = Decimal("300.00")
    total_entradas_efectivo = Decimal("0.00")
    total_retiros_efectivo = Decimal("50.00")
    reembolso_efectivo = Decimal("0.00")


class CajaRealTests(TestCase):
    def test_esperado_resta_retiros(self):
        esperado = calcular_esperado_corte(FakeCorte())
        self.assertEqual(esperado, Decimal("1250.00"))

    def test_catalogo_real_filtra_sin_campo_precio(self):
        items = buscar_catalogo_real(query="muñeca", solo_activos=False, limite=10)
        self.assertGreaterEqual(len(items), 1)
        self.assertNotIn("precio", items[0])
