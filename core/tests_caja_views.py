from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


class CajaViewsIsolationTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user_sin_memb = User.objects.create_user(username="sin_memb_test", password="pw")

    def test_usuario_sin_membresia_recibe_403_en_panel_y_api(self):
        self.client.force_login(self.user_sin_memb)
        r_panel = self.client.get(reverse("essential_panel_caja"))
        r_api = self.client.get(reverse("essential_api_cortes"))
        self.assertEqual(r_panel.status_code, 403)
        self.assertEqual(r_api.status_code, 403)
