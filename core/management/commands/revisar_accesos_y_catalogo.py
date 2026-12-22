from django.apps import apps
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Revisa usuarios sin membresia/institucion, campos de TipoEstudio y ultimos cobros/cortes."

    def handle(self, *args, **options):
        User = get_user_model()
        for u in User.objects.all().order_by("id"):
            inst = getattr(u, "institucion_activa", None) or getattr(u, "institucion", None)
            self.stdout.write(
                f"User id={u.pk} username={u.get_username()} super={u.is_superuser} "
                f"active={u.is_active} inst={getattr(inst, 'pk', inst)}"
            )

        TipoEstudio = apps.get_model("core", "TipoEstudio")
        campos = [f.name for f in TipoEstudio._meta.fields]
        self.stdout.write(f"TipoEstudio campos: {campos}")
        muestra = list(TipoEstudio.objects.values()[:5])
        self.stdout.write(f"TipoEstudio muestra (5): {muestra}")

        for nombre in ("MembresiaInstitucion", "CorteCaja", "Cobro", "PagoCobro", "CargoPaciente"):
            Modelo = apps.get_model("core", nombre)
            ultimos = list(Modelo.objects.order_by("-pk").values()[:3])
            self.stdout.write(f"{nombre} ultimos: {ultimos}")
