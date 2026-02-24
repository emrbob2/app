from __future__ import annotations

from django.core.management.base import BaseCommand
from django.utils.text import slugify

from InfoClientes.models import TipoEquipo, TipoEquipoVariable, VARIABLES_AGUA_CHOICES


class Command(BaseCommand):
    help = "Crea/actualiza TipoEquipoVariable (min/max) para todos los TipoEquipo y todas las variables."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="No guarda en BD, solo muestra lo que haría.",
        )
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Borra primero todas las TipoEquipoVariable existentes y vuelve a crear.",
        )
        parser.add_argument(
            "--only-missing",
            action="store_true",
            help="Solo crea las que faltan; no actualiza las existentes.",
        )

    def handle(self, *args, **opts):
        dry_run = opts["dry_run"]
        reset = opts["reset"]
        only_missing = opts["only_missing"]

        # -----------------------------
        # 1) RANGOS BASE (genéricos)
        # -----------------------------
        BASE = {
            "alcalinidad_p": (50, 300),
            "alcalinidad_m": (100, 500),
            "alcalinidad_carbonatos": (0, 200),
            "alcalinidad_bicarbonatos": (50, 400),
            "alcalinidad_hidroxidos": (0, 100),
            "dureza_total": (0, 500),
            "hierro": (0, 5),
            "oxigeno_disuelto": (0, 10),
            "sulfito": (0, 50),
            "fosfato": (0, 30),
            "posca_residual": (0, 10),
            "solidos_suspendidos": (0, 100),
            "solidos_totales": (0, 1500),
            "conductividad": (0, 5000),
            "cloruros": (0, 500),
            "ph": (6.5, 9.5),
            "ciclos_concentracion": (1, 10),
            "purga": (0, 100),
            "silice": (0, 150),
            "indice_langellier": (-2.0, 2.0),
            "nitritos": (0, 5),
            "turbidez": (0, 10),
            "transporte_dureza": (0, 100),
            "transporte_silice": (0, 100),
        }

        # ----------------------------------------
        # 2) FACTORES por tipo (si coincide slug)
        # ----------------------------------------
        TIPO_FACTORES = {
            "toma-de-agua": 1.00,
            "filtro": 0.90,
            "clarificador": 1.20,
            "ablandador": 0.70,
            "desmineralizador": 0.60,
            "unidad-de-osmosis": 0.50,
            "desaireador": 0.80,
            "caldero": 1.60,
            "condensados": 0.80,
            "condensador-evaporativo": 1.30,
            "torre-de-enfriamiento": 1.10,
            "chiller": 0.90,
            "efluente-de-procesos": 2.00,
            "efluente-de-proceso": 2.00,
            "piscina-homogenizadora": 2.20,
            "daf": 2.40,
        }

        # ----------------------------------------
        # 3) OVERRIDES por tipo (más realista)
        # ----------------------------------------
        OVERRIDES = {
            "caldero": {
                "ph": (9.0, 11.0),
                "ciclos_concentracion": (5, 30),
                "indice_langellier": (0.2, 2.5),
                "conductividad": (500, 10000),
                "cloruros": (0, 300),
            },
            "torre-de-enfriamiento": {
                "ph": (6.8, 8.5),
                "turbidez": (0, 5),
                "hierro": (0, 2),
                "ciclos_concentracion": (2, 12),
            },
            "unidad-de-osmosis": {
                "conductividad": (0, 200),
                "silice": (0, 20),
                "cloruros": (0, 50),
                "solidos_totales": (0, 200),
                "turbidez": (0, 2),
                "ph": (5.5, 8.0),
            },
            "efluente-de-proceso": {
                "solidos_suspendidos": (50, 800),
                "solidos_totales": (500, 8000),
                "turbidez": (5, 200),
                "fosfato": (0, 80),
                "nitritos": (0, 20),
                "ph": (5.5, 9.0),
            },
            "efluente-de-procesos": {
                "solidos_suspendidos": (50, 800),
                "solidos_totales": (500, 8000),
                "turbidez": (5, 200),
                "fosfato": (0, 80),
                "nitritos": (0, 20),
                "ph": (5.5, 9.0),
            },
            "piscina-homogenizadora": {
                "solidos_suspendidos": (100, 1200),
                "solidos_totales": (800, 12000),
                "turbidez": (10, 400),
                "fosfato": (0, 120),
                "nitritos": (0, 30),
                "ph": (5.0, 9.5),
            },
            "daf": {
                "solidos_suspendidos": (150, 1500),
                "solidos_totales": (1000, 15000),
                "turbidez": (20, 600),
                "fosfato": (0, 150),
                "nitritos": (0, 40),
                "ph": (5.0, 10.0),
            },
            "ablandador": {
                "dureza_total": (0, 50),
                "conductividad": (50, 3000),
                "ph": (6.5, 9.0),
            },
            "desmineralizador": {
                "dureza_total": (0, 20),
                "conductividad": (0, 800),
                "cloruros": (0, 80),
                "ph": (6.0, 9.0),
            },
        }

        def pick_slug(tipo: TipoEquipo) -> str:
            s = (tipo.slug or "").strip()
            return s if s else slugify(tipo.nombre)

        def factor_for(slug: str) -> float:
            if slug in TIPO_FACTORES:
                return float(TIPO_FACTORES[slug])
            # factor estable para que TODO tipo quede distinto aunque no esté mapeado
            # rango 0.85 .. 1.54
            h = sum(ord(c) for c in slug) % 70  # 0..69
            return round(0.85 + (h / 100.0), 2)

        def scale_range(mn: float, mx: float, factor: float, key: str):
            # ph / índice no se escalan (mejor con overrides)
            if key in ("ph", "indice_langellier"):
                return mn, mx
            return round(mn * factor, 3), round(mx * factor, 3)

        if reset:
            if dry_run:
                self.stdout.write(self.style.WARNING("[DRY-RUN] Reset: borraría TipoEquipoVariable"))
            else:
                TipoEquipoVariable.objects.all().delete()
                self.stdout.write(self.style.WARNING("Reset: borradas todas las TipoEquipoVariable"))

        total = 0
        created = 0
        updated = 0

        tipos = TipoEquipo.objects.all().order_by("nombre")
        if not tipos.exists():
            self.stdout.write(self.style.ERROR("No hay TipoEquipo creados. Crea tipos primero."))
            return

        for tipo in tipos:
            slug = pick_slug(tipo)
            f = factor_for(slug)
            ovr = OVERRIDES.get(slug, {})

            for var, _label in VARIABLES_AGUA_CHOICES:
                base_mn, base_mx = BASE.get(var, (0.0, 100.0))
                mn, mx = scale_range(float(base_mn), float(base_mx), f, var)

                # override si aplica
                if var in ovr:
                    mn, mx = ovr[var]

                # seguridad
                if mn is not None and mx is not None and mn >= mx:
                    mx = mn + 1

                if only_missing:
                    exists = TipoEquipoVariable.objects.filter(tipo_equipo=tipo, variable=var).exists()
                    if exists:
                        continue

                total += 1

                if dry_run:
                    continue

                obj, was_created = TipoEquipoVariable.objects.update_or_create(
                    tipo_equipo=tipo,
                    variable=var,
                    defaults={"min_val": mn, "max_val": mx, "activo": True},
                )
                if was_created:
                    created += 1
                else:
                    updated += 1

        if dry_run:
            self.stdout.write(self.style.SUCCESS(f"[DRY-RUN] Listo. Operaciones simuladas: {total}"))
        else:
            self.stdout.write(self.style.SUCCESS(
                f"✅ Listo. Total procesadas: {total} | creadas: {created} | actualizadas: {updated}"
            ))
