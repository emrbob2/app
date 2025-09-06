from django.db import models
from django.utils import timezone
from django.utils.text import slugify
from django.contrib.auth.models import User


# Modelo abstracto para auditoría
class BaseModel(models.Model):
    fecha_creacion = models.DateTimeField(default=timezone.now, editable=False)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    creado_por = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name="%(class)s_creado"
    )
    modificado_por = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name="%(class)s_modificado"
    )

    class Meta:
        abstract = True

# Provincias
class Provincia(models.Model):
    nombre = models.CharField(max_length=100, unique=True)  # <- añadido unique=True

    class Meta:
        verbose_name = "Provincia"
        verbose_name_plural = "Provincias"

    def __str__(self):
        return self.nombre

# Ciudad como texto simple
class Ciudad(models.Model):
    nombre = models.CharField(max_length=100)

    class Meta:
        verbose_name = "Ciudad"
        verbose_name_plural = "Ciudades"

    def __str__(self):
        return self.nombre

# Zonas
class Zona(models.Model):
    nombre = models.CharField(max_length=100)

    class Meta:
        verbose_name = "Zona"
        verbose_name_plural = "Zonas"

    def __str__(self):
        return self.nombre

# Tipo de cliente
class TipoCliente(models.Model):
    nombre = models.CharField(max_length=100)

    class Meta:
        verbose_name = "Tipo de cliente"
        verbose_name_plural = "Tipos de cliente"
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre

# Sector Industrial
class SectorIndustrial(models.Model):
    nombre = models.CharField(max_length=150)

    class Meta:
        verbose_name = "Sector industrial"
        verbose_name_plural = "Sectores industriales"

    def __str__(self):
        return self.nombre

# Clientes
class Clientes(BaseModel):
    nombre = models.CharField(max_length=150)
    tipo_cliente = models.ForeignKey(TipoCliente, on_delete=models.SET_NULL, null=True)
    provincia = models.ForeignKey(Provincia, on_delete=models.SET_NULL, null=True)
    ciudad = models.CharField(max_length=100)  # Ahora es CharField
    zona = models.ForeignKey(Zona, on_delete=models.SET_NULL, null=True)
    sector_industrial = models.ForeignKey(SectorIndustrial, on_delete=models.SET_NULL, null=True)
    logo = models.ImageField(upload_to="logos/", null=True, blank=True)
    ruc = models.CharField(max_length=20, null=True, blank=True)
    direccion = models.CharField(max_length=200, null=True, blank=True)
    

    class Meta:
        verbose_name = "Cliente"
        verbose_name_plural = "Clientes"  # <-- Esto evita "Clientess"

    def __str__(self):
        return self.nombre


    #Tipo de Equipos
    
class TipoEquipo(BaseModel):
    nombre = models.CharField(max_length=100)
    imagen = models.ImageField(upload_to='tipos_equipo/', blank=True, null=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)

    class Meta:
        verbose_name = "Tipo de Equipo"
        verbose_name_plural = "Tipos de Equipo"

    def __str__(self):
        return self.nombre

    def save(self, *args, **kwargs):
        self.slug = slugify(self.nombre)
        super().save(*args, **kwargs)


# Equipos asociados a clientes
class Equipo(BaseModel):
    nombre = models.CharField(max_length=150)
    cliente = models.ForeignKey(Clientes, on_delete=models.CASCADE)
    tipo = models.ForeignKey(TipoEquipo, on_delete=models.SET_NULL, null=True, blank=True)
    imagen = models.ImageField(upload_to="equipos/", null=True, blank=True)  # la puedes mantener por si en el futuro quieres excepciones
    slug = models.SlugField(max_length=150, blank=True)

    def __str__(self):
        return f"{self.nombre} ({self.cliente.nombre})"

    def save(self, *args, **kwargs):
        # El slug se combina con el cliente para evitar conflictos de nombres iguales en distintos clientes
        self.slug = slugify(f"{self.cliente.nombre}-{self.nombre}")
        super().save(*args, **kwargs)

    # --- IMAGEN EFECTIVA ---
    def get_imagen_efectiva(self):
        """
        Devuelve la imagen a usar para este equipo.
        PRIORIDAD: imagen del Tipo de Equipo.
        (Si quieres permitir excepciones a futuro, usa self.imagen como fallback.)
        """
        # 1) Imagen del tipo
        if self.tipo and self.tipo.imagen:
            return self.tipo.imagen

        # 2) (opcional) Excepción por equipo concreto:
        # if self.imagen:
        #     return self.imagen

        return None

    @property
    def imagen_efectiva(self):
        return self.get_imagen_efectiva()

    @property
    def imagen_efectiva_url(self):
        img = self.get_imagen_efectiva()
        return getattr(img, "url", "")



# === NUEVO: catálogo de variables (coinciden con los name="min_..."/"max_..." del form) ===
VARIABLES_AGUA_CHOICES = [
    ("alcalinidad_p", "Alcalinidad P, FENOFTALEINA (ppm de CaCO3)"),
    ("alcalinidad_m", "Alcalinidad M, TOTAL (ppm de CaCO3)"),
    ("alcalinidad_carbonatos", "Alcalinidad por CARBONATOS (ppm de CaCO3)"),
    ("alcalinidad_bicarbonatos", "Alcalinidad por BICARBONATOS (ppm de CaCO3)"),
    ("alcalinidad_hidroxidos", "Alcalinidad por HIDROXIDOS (ppm de CaCO3)"),
    ("dureza_total", "DUREZA TOTAL (ppm CaCO3)"),
    ("hierro", "HIERRO (ppm Fe)"),
    ("oxigeno_disuelto", "OXIGENO DISUELTO (ppm CO2)"),
    ("sulfito", "SULFITO (ppm)"),
    ("fosfato", "FOSFATO (ppm)"),
    ("posca_residual", "POSCA RESIDUAL (ppm)"),
    ("solidos_suspendidos", "SÓLIDOS SUSPENDIDOS (ppm)"),
    ("solidos_totales", "SÓLIDOS TOTALES (ppm)"),
    ("conductividad", "CONDUCTIVIDAD (µS/cm)"),
    ("cloruros", "CLORUROS (ppm)"),
    ("ph", "pH"),
    ("ciclos_concentracion", "CICLOS DE CONCENTRACIÓN"),
    ("purga", "PURGA (L)"),
    ("silice", "SÍLICE (ppm)"),
    ("indice_langellier", "ÍNDICE LANGELLIER"),
    ("nitritos", "NITRITOS (ppm)"),
    ("turbidez", "TURBIDEZ (NTU)"),
    ("transporte_dureza", "TRANSPORTE DUREZA"),
    ("transporte_silice", "TRANSPORTE SÍLICE"),
]

# --- Modelo "ancho" por cliente (debe existir porque lo importas en admin) ---
class AnalisisAgua(BaseModel):
    cliente = models.ForeignKey(Clientes, on_delete=models.CASCADE)
    fecha = models.DateField(auto_now_add=True)

    alcalinidad_p = models.FloatField(verbose_name="Alcalinidad P, FENOFTALEINA (ppm de CaCO3)", null=True, blank=True)
    alcalinidad_m = models.FloatField(verbose_name="Alcalinidad M, TOTAL (ppm de CaCO3)", null=True, blank=True)
    alcalinidad_carbonatos = models.FloatField(verbose_name="Alcalinidad por CARBONATOS (ppm de CaCO3)", null=True, blank=True)
    alcalinidad_bicarbonatos = models.FloatField(verbose_name="Alcalinidad por BICARBONATOS (ppm de CaCO3)", null=True, blank=True)
    alcalinidad_hidroxidos = models.FloatField(verbose_name="Alcalinidad por HIDROXIDOS (ppm de CaCO3)", null=True, blank=True)
    dureza_total = models.FloatField(verbose_name="DUREZA TOTAL (ppm CaCO3)", null=True, blank=True)
    hierro = models.FloatField(verbose_name="HIERRO (ppm Fe)", null=True, blank=True)
    oxigeno_disuelto = models.FloatField(verbose_name="OXIGENO DISUELTO (ppm CO2)", null=True, blank=True)
    sulfito = models.FloatField(verbose_name="SULFITO (ppm)", null=True, blank=True)
    fosfato = models.FloatField(verbose_name="FOSFATO (ppm)", null=True, blank=True)
    posca_residual = models.FloatField(verbose_name="POSCA RESIDUAL (ppm)", null=True, blank=True)
    solidos_suspendidos = models.FloatField(verbose_name="SÓLIDOS SUSPENDIDOS (ppm)", null=True, blank=True)
    solidos_totales = models.FloatField(verbose_name="SÓLIDOS TOTALES (ppm)", null=True, blank=True)
    conductividad = models.FloatField(verbose_name="CONDUCTIVIDAD (µS/cm)", null=True, blank=True)
    cloruros = models.FloatField(verbose_name="CLORUROS (ppm)", null=True, blank=True)
    ph = models.FloatField(verbose_name="pH", null=True, blank=True)
    ciclos_concentracion = models.FloatField(verbose_name="CICLOS DE CONCENTRACIÓN", null=True, blank=True)
    purga = models.FloatField(verbose_name="PURGA (L)", null=True, blank=True)
    silice = models.FloatField(verbose_name="SÍLICE (ppm)", null=True, blank=True)
    indice_langellier = models.FloatField(verbose_name="ÍNDICE LANGELLIER", null=True, blank=True)
    nitritos = models.FloatField(verbose_name="NITRITOS (ppm)", null=True, blank=True)
    turbidez = models.FloatField(verbose_name="TURBIDEZ (NTU)", null=True, blank=True)
    transporte_dureza = models.FloatField(verbose_name="TRANSPORTE DUREZA", null=True, blank=True)
    transporte_silice = models.FloatField(verbose_name="TRANSPORTE SÍLICE", null=True, blank=True)

    class Meta:
        verbose_name = "Análisis de agua"
        verbose_name_plural = "Análisis de agua"

    def __str__(self):
        return f"{self.cliente.nombre} - {self.fecha}"

# --- Modelo nuevo normalizado por equipo+variable ---
class AnalisisAguaDetalle(BaseModel):
    equipo = models.ForeignKey("Equipo", on_delete=models.CASCADE, related_name="analisis")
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


# InfoClientes/models.py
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