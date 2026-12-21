from collections import Counter
from django.apps import apps
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Audita conteos de tablas, catalogo de estudios y asignacion de institucion."

    def handle(self, *args, **options):
        User = get_user_model()
        total_users = User.objects.count()
        sin_inst = 0
        for u in User.objects.all().only("id", "username", "is_superuser"):
            inst = getattr(u, "institucion_activa", None) or getattr(u, "institucion", None)
            if inst is None and not u.is_superuser:
                sin_inst += 1

        self.stdout.write(f"Usuarios: {total_users} (no-superuser sin institucion: {sin_inst})")

        for model in apps.get_models():
            meta = model._meta
            if meta.app_label in ("contenttypes", "auth", "sessions", "admin"):
                continue
            try:
                cnt = model.objects.count()
            except Exception as exc:
                self.stdout.write(f"  [ERROR] {meta.label}: {exc}")
                continue
            if cnt > 0 or meta.app_label in ("core", "pacientes", "recepcion", "api"):
                self.stdout.write(f"  {meta.label}: {cnt}")

            if meta.model_name in ("tipoestudio", "estudio", "servicio", "catalogoestudio"):
                campos = {f.name for f in meta.fields}
                if "nombre" in campos:
                    nombres = list(model.objects.values_list("nombre", flat=True))
                    dupes = [k for k, v in Counter((n or "").strip().lower() for n in nombres).items() if k and v > 1]
                    self.stdout.write(f"    -> {meta.label} nombres unicos: {len(set(nombres))}, duplicados: {len(dupes)}")
