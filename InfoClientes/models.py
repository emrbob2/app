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
    nombre = models.CharField(max_length=100)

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
    imagen = models.ImageField(upload_to="equipos/", null=True, blank=True)
    slug = models.SlugField(max_length=150, blank=True)

    def __str__(self):
        return f"{self.nombre} ({self.cliente.nombre})"

    def save(self, *args, **kwargs):
        # El slug se combina con el cliente para evitar conflictos de nombres iguales en distintos clientes
        self.slug = slugify(f"{self.cliente.nombre}-{self.nombre}")
        super().save(*args, **kwargs)




# Análisis de agua por cliente
class AnalisisAgua(BaseModel):
    cliente = models.ForeignKey(Clientes, on_delete=models.CASCADE)
    fecha = models.DateField(auto_now_add=True)
    variable = models.CharField(max_length=100, null=True, blank=True)
    min_val = models.FloatField(null=True, blank=True)
    max_val = models.FloatField(null=True, blank=True)

    class Meta:
        verbose_name = "Análisis de agua"
        verbose_name_plural = "Análisis de agua"

    def __str__(self):
        return f"{self.cliente.nombre} - {self.fecha}"
