from django.contrib import admin
from .models import Provincia, Ciudad, Zona, TipoCliente, Clientes, Equipo, AnalisisAgua, SectorIndustrial

# Registro de modelos simples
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

# Registro de Clientes
@admin.register(Clientes)
class ClientesAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'tipo_cliente', 'provincia', 'ciudad', 'zona', 'sector_industrial')
    # Filtra por relaciones correctamente
    list_filter = ('tipo_cliente', 'provincia', 'ciudad', 'zona', 'sector_industrial')
    # Busca por campos de relaciones usando __nombre
    search_fields = ('nombre', 'ciudad__nombre', 'ruc')

# Registro de Equipos
@admin.register(Equipo)
class EquipoAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'cliente', 'tipo')
    list_filter = ('cliente',)
    search_fields = ('nombre', 'tipo')

# Registro de Análisis de Agua
@admin.register(AnalisisAgua)
class AnalisisAguaAdmin(admin.ModelAdmin):
    list_display = ('cliente', 'variable', 'min_val', 'max_val', 'fecha')
    list_filter = ('cliente', 'variable')
    search_fields = ('variable',)
