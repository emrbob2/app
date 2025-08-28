from django.contrib import admin
from .models import Provincia, Ciudad, Zona, TipoCliente, Clientes, Equipo, AnalisisAgua, SectorIndustrial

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

@admin.register(Clientes)
class ClientesAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'tipo_cliente', 'provincia', 'ciudad', 'zona', 'sector_industrial')
    list_filter = ('tipo_cliente', 'provincia', 'zona', 'sector_industrial')
    search_fields = ('nombre', 'ciudad', 'razon_social', 'ruc')

@admin.register(Equipo)
class EquipoAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'cliente', 'tipo')
    list_filter = ('cliente',)
    search_fields = ('nombre', 'tipo')

@admin.register(AnalisisAgua)
class AnalisisAguaAdmin(admin.ModelAdmin):
    list_display = ('cliente', 'variable', 'min_val', 'max_val', 'fecha')
    list_filter = ('cliente', 'variable')
    search_fields = ('variable',)
