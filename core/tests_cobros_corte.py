import datetime
from decimal import Decimal
from django.apps import apps
from django.contrib.auth import get_user_model
from django.test import TestCase
from .services_cobros_corte import registrar_cobro_en_corte


class CobrosCorteTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(username="cajero_test", password="pw")
        Institucion = apps.get_model("core", "Institucion")
        Paciente = apps.get_model("core", "Paciente")
        CorteCaja = apps.get_model("core", "CorteCaja")

        self.inst = Institucion.objects.create(nombre="Clinica Test")
        pac_kwargs = {
            "nombre": "Paciente Test",
            "fecha_nacimiento": datetime.date(1990, 1, 1),
        }
        campos_pac = {f.name for f in Paciente._meta.fields}
        if "apellidos" in campos_pac:
            pac_kwargs["apellidos"] = "Prueba"
        if "institucion" in campos_pac:
            pac_kwargs["institucion"] = self.inst
        self.paciente = Paciente.objects.create(**pac_kwargs)

        self.corte = CorteCaja.objects.create(
            folio="CC-TEST-001",
            institucion=self.inst,
            responsable=self.user,
            estado="ABIERTA",
            fondo_inicial=Decimal("1000.00"),
        )

    def test_cobro_efectivo_actualiza_corte_y_cambio(self):
        cobro, corte = registrar_cobro_en_corte(
            institucion_id=self.inst.pk,
            usuario_id=self.user.pk,
            paciente_id=self.paciente.pk,
            monto_total=Decimal("300.00"),
            monto_recibido=Decimal("500.00"),
            forma_pago="EFECTIVO",
        )
        self.assertEqual(cobro.cambio, Decimal("200.00"))
        self.assertEqual(corte.total_cobros, Decimal("300.00"))
        self.assertEqual(corte.numero_cobros, 1)
        self.assertEqual(corte.efectivo_esperado, Decimal("1300.00"))

    def test_sin_corte_abierta_lanza_error(self):
        self.corte.estado = "CERRADA"
        self.corte.save(update_fields=["estado"])
        with self.assertRaises(ValueError):
            registrar_cobro_en_corte(
                institucion_id=self.inst.pk,
                usuario_id=self.user.pk,
                paciente_id=self.paciente.pk,
                monto_total=Decimal("100.00"),
            )
