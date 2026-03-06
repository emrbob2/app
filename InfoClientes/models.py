# InfoClientes/models.py
from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.text import slugify


# ==========================================================
# Modelo abstracto para auditoría
# ==========================================================
class BaseModel(models.Model):
    fecha_creacion = models.DateTimeField(default=timezone.now, editable=False)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    # ✅ Evita importar User directamente (reduce circular imports y es lo recomendado)
    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="%(class)s_creado",
    )
    modificado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="%(class)s_modificado",
    )

    class Meta:
        abstract = True


# ==========================================================
# Catálogo de variables (DEBE IR ANTES de TipoEquipoVariable)
# ==========================================================
VARIABLES_AGUA_CHOICES = [
    ("alcalinidad_p", "Alcalinidad P, FENOFTALEINA (ppm de CaCO3)"),
    ("alcalinidad_m", "Alcalinidad M, TOTAL (ppm de CaCO3)"),
    ("alcalinidad_carbonatos", "Alcalinidad por CARBONATOS (ppm de CaCO3)"),
    ("alcalinidad_bicarbonatos", "Alcalinidad por BICARBONATOS (ppm de CaCO3)"),
    ("alcalinidad_hidroxidos", "Alcalinidad por HIDROXIDOS (ppm de CaCO3)"),
    ("dureza_total", "DUREZA TOTAL (ppm CaCO3)"),
    ("hierro", "HIERRO (ppm Fe)"),
    ("oxigeno_disuelto", "OXIGENO DISUELTO (ppm CO2)"),
    ("sulfito", "SULFITO (ppm S03)"),
    ("fosfato", "FOSFATO (ppm PO4)"),
    ("posca_residual", "POSCA RESIDUAL (ppm)"),
    ("solidos_suspendidos", "SOLIDOS SUSPENDIDOS (ppm)"),
    ("solidos_totales", "SOLIDOS TOTALES DISUELTOS (ppm)"),
    ("conductividad", "CONDUCTIVIDAD (microomhs)"),
    ("cloruros", "CLORUROS (ppm Cl)"),
    ("ph", "pH"),
    ("ciclos_concentracion", "CICLOS DE CONCENTRACION"),
    ("purga", "% PURGA"),
    ("silice", "SILICE ppm S02"),
    ("indice_langellier", "INDICE DE LANGELLIER"),
    ("nitritos", "NITRITOS"),
    ("turbidez", "TURBIDEZ"),
    ("transporte_dureza", "% TRANSPORTE DE DUREZA"),
    ("transporte_silice", "% TRANSPORTE DE SILICE"),
]


# ==========================================================
# Tablas maestras
# ==========================================================
class Provincia(models.Model):
    nombre = models.CharField(max_length=100, unique=True)

    class Meta:
        verbose_name = "Provincia"
        verbose_name_plural = "Provincias"

    def __str__(self):
        return self.nombre


class Ciudad(models.Model):
    nombre = models.CharField(max_length=100)

    class Meta:
        verbose_name = "Ciudad"
        verbose_name_plural = "Ciudades"

    def __str__(self):
        return self.nombre


class Zona(models.Model):
    nombre = models.CharField(max_length=100)

    class Meta:
        verbose_name = "Zona"
        verbose_name_plural = "Zonas"

    def __str__(self):
        return self.nombre


class TipoCliente(models.Model):
    nombre = models.CharField(max_length=100)

    class Meta:
        verbose_name = "Tipo de cliente"
        verbose_name_plural = "Tipos de cliente"
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre


class SectorIndustrial(models.Model):
    nombre = models.CharField(max_length=150)

    class Meta:
        verbose_name = "Sector industrial"
        verbose_name_plural = "Sectores industriales"

    def __str__(self):
        return self.nombre


# ==========================================================
# Clientes
# ==========================================================
class Clientes(BaseModel):
    nombre = models.CharField(max_length=150)
    tipo_cliente = models.ForeignKey(TipoCliente, on_delete=models.SET_NULL, null=True)
    provincia = models.ForeignKey(Provincia, on_delete=models.SET_NULL, null=True)
    ciudad = models.CharField(max_length=100)
    zona = models.ForeignKey(Zona, on_delete=models.SET_NULL, null=True)
    sector_industrial = models.ForeignKey(SectorIndustrial, on_delete=models.SET_NULL, null=True)
    logo = models.ImageField(upload_to="logos/", null=True, blank=True)
    ruc = models.CharField(max_length=20, null=True, blank=True)
    direccion = models.CharField(max_length=200, null=True, blank=True)
    reportes_cfg = models.JSONField(default=dict, blank=True)

    config_ok = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Cliente"
        verbose_name_plural = "Clientes"

    def __str__(self):
        return self.nombre


# ==========================================================
# Tipos de equipo + configuración de variables por tipo
# ==========================================================
class TipoEquipo(BaseModel):
    nombre = models.CharField(max_length=100)
    imagen = models.ImageField(upload_to="tipos_equipo/", blank=True, null=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)

    class Meta:
        verbose_name = "Tipo de Equipo"
        verbose_name_plural = "Tipos de Equipo"

    def __str__(self):
        return self.nombre

    def save(self, *args, **kwargs):
        self.slug = slugify(self.nombre)
        super().save(*args, **kwargs)


class TipoEquipoVariable(BaseModel):
    """
    Plantilla por TipoEquipo:
    - min/max por variable (mismos para todos los equipos del mismo tipo)
    """
    tipo_equipo = models.ForeignKey(
        TipoEquipo, on_delete=models.CASCADE, related_name="variables_config"
    )
    variable = models.CharField(max_length=40, choices=VARIABLES_AGUA_CHOICES)
    min_val = models.FloatField(null=True, blank=True)
    max_val = models.FloatField(null=True, blank=True)
    activo = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Variable por Tipo de Equipo"
        verbose_name_plural = "Variables por Tipo de Equipo"
        unique_together = ("tipo_equipo", "variable")
        ordering = ["tipo_equipo__nombre", "variable"]

    def __str__(self):
        return f"{self.tipo_equipo.nombre} - {self.get_variable_display()}"


# ==========================================================
# Equipos asociados a clientes
# ==========================================================
class Equipo(BaseModel):
    nombre = models.CharField(max_length=150)
    cliente = models.ForeignKey(Clientes, on_delete=models.CASCADE)
    tipo = models.ForeignKey(TipoEquipo, on_delete=models.SET_NULL, null=True, blank=True)
    imagen = models.ImageField(upload_to="equipos/", null=True, blank=True)
    slug = models.SlugField(max_length=150, blank=True)

    def __str__(self):
        return f"{self.nombre} ({self.cliente.nombre})"

    def save(self, *args, **kwargs):
        self.slug = slugify(f"{self.cliente.nombre}-{self.nombre}")
        super().save(*args, **kwargs)


# ==========================================================
# Análisis de agua (detalle por equipo + variable)
# ==========================================================
class AnalisisAguaDetalle(BaseModel):
    equipo = models.ForeignKey(Equipo, on_delete=models.CASCADE, related_name="analisis")
    variable = models.CharField(max_length=40, choices=VARIABLES_AGUA_CHOICES)
    min_val = models.FloatField(null=True, blank=True)
    max_val = models.FloatField(null=True, blank=True)
    fecha = models.DateField(auto_now_add=True)

    class Meta:
        verbose_name = "Análisis de agua (detalle)"
        verbose_name_plural = "Análisis de agua (detalle)"
        unique_together = ("equipo", "variable", "fecha")

    def __str__(self):
        return f"{self.equipo} - {self.variable} ({self.fecha})"


# ==========================================================
# Contactos
# ==========================================================
class Contacto(models.Model):
    cliente = models.ForeignKey(Clientes, on_delete=models.CASCADE, related_name="contactos")
    nombre = models.CharField(max_length=150, blank=True)
    cargo = models.CharField(max_length=150, blank=True)
    telefono = models.CharField(max_length=50, blank=True)
    email = models.EmailField(blank=True)

    def __str__(self):
        return f"{self.nombre} ({self.cliente.nombre})"


class TipoMuestra(models.Model):
    nombre = models.CharField(max_length=120, unique=True)

    class Meta:
        verbose_name = "Tipo de muestra"
        verbose_name_plural = "Tipos de muestra"
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre


class ContactoInterno(models.Model):
    nombre = models.CharField(max_length=150)
    email = models.EmailField(unique=True)
    activo = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Contacto Interno"
        verbose_name_plural = "Contactos Internos"
        ordering = ["nombre"]

    def __str__(self):
        return f"{self.nombre} ({self.email})"
