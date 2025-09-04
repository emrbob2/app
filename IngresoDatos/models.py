from django.conf import settings
from django.db import models
from django.utils import timezone

from InfoClientes.models import Clientes, Equipo, TipoEquipo, TipoMuestra

# ---- Auditoría común: fechas y usuarios (quién crea / quién actualiza)
class AuditMixin(models.Model):
    created_at  = models.DateTimeField(default=timezone.now, editable=False)
    updated_at  = models.DateTimeField(auto_now=True)
    created_by  = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="%(class)s_created"
    )
    updated_by  = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="%(class)s_updated"
    )
    class Meta:
        abstract = True

# ---- Catálogo de variables (ajústalo a tus variables reales)
VARIABLES_CHOICES = [
    ("ph", "pH"),
    ("conductividad", "Conductividad"),
    ("cloruros", "Cloruros"),
    ("turbidez", "Turbidez"),
    ("dureza_total", "Dureza total"),
    ("silice", "Sílice"),
    # añade más si las usas…
]

# 1) Cada ingreso de valores de agua (con fecha/hora y usuario)
class MedicionAgua(AuditMixin):
    cliente      = models.ForeignKey(Clientes, on_delete=models.CASCADE, related_name="mediciones")
    equipo       = models.ForeignKey(Equipo, on_delete=models.CASCADE, related_name="mediciones")
    tipo_equipo  = models.ForeignKey(TipoEquipo, on_delete=models.PROTECT, related_name="mediciones")
    tipo_muestra = models.ForeignKey(TipoMuestra, on_delete=models.PROTECT, related_name="mediciones")

    variable     = models.CharField(max_length=64, choices=VARIABLES_CHOICES)
    valor        = models.DecimalField(max_digits=12, decimal_places=4)

    class Meta:
        indexes = [
            models.Index(fields=["cliente", "equipo", "tipo_equipo", "tipo_muestra", "variable"]),
            models.Index(fields=["created_at"]),
        ]
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.cliente.nombre} | {self.variable}={self.valor} ({self.created_at:%Y-%m-%d %H:%M})"

# 2) Resumen min/max por cliente+equipo+tipo_equipo+tipo_muestra+variable
class ResumenAgua(AuditMixin):
    # cache rápido para reportes
    nombre_comercial = models.CharField(max_length=255)

    cliente      = models.ForeignKey(Clientes, on_delete=models.CASCADE, related_name="resumenes_agua")
    equipo       = models.ForeignKey(Equipo, on_delete=models.CASCADE, related_name="resumen_agua")
    tipo_equipo  = models.ForeignKey(TipoEquipo, on_delete=models.PROTECT, related_name="resumen_agua")
    tipo_muestra = models.ForeignKey(TipoMuestra, on_delete=models.PROTECT, related_name="resumen_agua")

    variable     = models.CharField(max_length=64, choices=VARIABLES_CHOICES)

    min_val      = models.DecimalField(max_digits=12, decimal_places=4, null=True, blank=True)
    max_val      = models.DecimalField(max_digits=12, decimal_places=4, null=True, blank=True)
    min_at       = models.DateTimeField(null=True, blank=True)
    max_at       = models.DateTimeField(null=True, blank=True)

    # referencias a la medición que originó min/max
    min_medicion = models.ForeignKey(
        'MedicionAgua', null=True, blank=True, on_delete=models.SET_NULL, related_name="as_min_in_resumen"
    )
    max_medicion = models.ForeignKey(
        'MedicionAgua', null=True, blank=True, on_delete=models.SET_NULL, related_name="as_max_in_resumen"
    )

    class Meta:
        unique_together = (("cliente", "equipo", "tipo_equipo", "tipo_muestra", "variable"),)
        indexes = [
            models.Index(fields=["cliente", "equipo", "tipo_equipo", "tipo_muestra", "variable"]),
        ]

    def __str__(self):
        return f"Resumen {self.nombre_comercial} | {self.variable}"

# 3) Comentarios (observaciones) por cliente y opcionalmente por equipo/tipos
class Observacion(AuditMixin):
    nombre_comercial = models.CharField(max_length=255)

    cliente      = models.ForeignKey(Clientes, on_delete=models.CASCADE, related_name="observaciones")
    equipo       = models.ForeignKey(Equipo, null=True, blank=True, on_delete=models.SET_NULL, related_name="observaciones")
    tipo_equipo  = models.ForeignKey(TipoEquipo, null=True, blank=True, on_delete=models.SET_NULL, related_name="observaciones")
    tipo_muestra = models.ForeignKey(TipoMuestra, null=True, blank=True, on_delete=models.SET_NULL, related_name="observaciones")

    texto        = models.TextField()

    class Meta:
        indexes = [
            models.Index(fields=["cliente", "created_at"]),
            models.Index(fields=["equipo", "tipo_equipo", "tipo_muestra"]),
        ]
        ordering = ["-created_at"]

    def __str__(self):
        base = f"{self.nombre_comercial} • {self.created_at:%Y-%m-%d %H:%M}"
        return f"{base} • {self.created_by}" if self.created_by_id else base
