from django.contrib import admin
from django.utils.html import format_html
from .models import Provincia, Ciudad, Zona, TipoCliente, Clientes, Equipo, AnalisisAgua, SectorIndustrial, TipoEquipo

# ------------------------
# Modelos simples
# ------------------------
@admin.register(Provincia)
class ProvinciaAdmin(admin.ModelAdmin):
    list_display = ('nombre',)

@admin.register(Ciudad)
class CiudadAdmin(admin.ModelAdmin):
    list_display = ('nombre',)

@admin.register(Zona)
class ZonaAdmin(admin.ModelAdmin):
    list_display = ('nombre',)

@admin.register(TipoCliente)
class TipoClienteAdmin(admin.ModelAdmin):
    list_display = ('nombre',)

@admin.register(SectorIndustrial)
class SectorIndustrialAdmin(admin.ModelAdmin):
    list_display = ('nombre',)

# ------------------------
# Clientes
# ------------------------
@admin.register(Clientes)
class ClientesAdmin(admin.ModelAdmin):
    list_display = (
        'nombre',
        'tipo_cliente',
        'provincia',
        'ciudad',
        'zona',
        'sector_industrial',
        'logo_preview',  # <-- aquí agregamos la columna de logo
        'fecha_creacion',
        'fecha_actualizacion'
    )
    list_filter = ('tipo_cliente', 'provincia', 'ciudad', 'zona', 'sector_industrial')
    search_fields = ('nombre', 'ciudad', 'ruc')

    def logo_preview(self, obj):
        if obj.logo:
            return format_html('<img src="{}" style="height:40px;"/>', obj.logo.url)
        return "Sin logo"
    logo_preview.short_description = "Logo"

# ------------------------
# Tipos de Equipo
# ------------------------
@admin.register(TipoEquipo)
class TipoEquipoAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'imagen_preview', 'fecha_creacion', 'fecha_actualizacion')
    search_fields = ('nombre',)

    def imagen_preview(self, obj):
        if obj.imagen:
            return format_html('<img src="{}" style="height:40px;"/>', obj.imagen.url)
        return "-"
    imagen_preview.short_description = "Imagen"

# ------------------------
# Equipos
# ------------------------
@admin.register(Equipo)
class EquipoAdmin(admin.ModelAdmin):
    list_display = (
        'nombre',
        'cliente',
        'tipo',
        'imagen_preview', 
        'fecha_creacion',
        'fecha_actualizacion'
    )
    list_filter = ('cliente',)
    search_fields = ('nombre', 'tipo__nombre')

    def imagen_preview(self, obj):
        """
        Muestra la imagen asociada al TipoEquipo.
        Si no hay imagen, muestra 'Sin imagen'.
        """
        if obj.tipo and obj.tipo.imagen:
            return format_html('<img src="{}" style="height:40px;"/>', obj.tipo.imagen.url)
        return "Sin imagen"

# ------------------------
# Análisis de Agua
# ------------------------
@admin.register(AnalisisAgua)
class AnalisisAguaAdmin(admin.ModelAdmin):
    list_display = (
        'cliente',
        'variable',
        'min_val',
        'max_val',
        'fecha',
        'fecha_creacion',
        'fecha_actualizacion'
    )
    list_filter = ('cliente', 'variable')
    search_fields = ('variable',)
