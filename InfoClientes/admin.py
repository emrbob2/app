from django.contrib import admin
from django.utils.html import format_html
from .models import (
    TipoMuestra, Provincia, Ciudad, Zona, TipoCliente, Clientes, Equipo,
    AnalisisAgua, SectorIndustrial, TipoEquipo, AnalisisAguaDetalle, Contacto
)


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
# Mix-in para auditoría automática
# ------------------------
class AuditAdminMixin:
    readonly_fields = ('creado_por', 'modificado_por')

    def save_model(self, request, obj, form, change):
        if not obj.creado_por:
            obj.creado_por = request.user
        obj.modificado_por = request.user
        super().save_model(request, obj, form, change)

# ------------------------
# Clientes
# ------------------------
@admin.register(Clientes)
class ClientesAdmin(AuditAdminMixin, admin.ModelAdmin):
    list_display = (
        'nombre', 'tipo_cliente', 'provincia', 'ciudad', 'zona', 'sector_industrial',
        'logo_preview', 'creado_por', 'modificado_por', 'fecha_creacion', 'fecha_actualizacion'
    )
    list_filter = ('tipo_cliente', 'provincia', 'ciudad', 'zona', 'sector_industrial')
    search_fields = ('nombre', 'ciudad', 'ruc')

    def save_model(self, request, obj, form, change):
        if not obj.creado_por:
            obj.creado_por = request.user
        obj.modificado_por = request.user
        super().save_model(request, obj, form, change)

    def logo_preview(self, obj):
        if obj.logo:
            return format_html('<img src="{}" style="height:40px;"/>', obj.logo.url)
        return "Sin logo"
    logo_preview.short_description = "Logo"

# ------------------------
# Inline de AnalisisAgua (modelo ancho por cliente)
# ------------------------
class AnalisisAguaInline(admin.TabularInline):
    model = AnalisisAgua
    extra = 1

# ------------------------
# Tipos de Equipo
# ------------------------
@admin.register(TipoEquipo)
class TipoEquipoAdmin(AuditAdminMixin, admin.ModelAdmin):
    list_display = ('nombre', 'slug', 'imagen_preview', 'fecha_creacion', 'fecha_actualizacion')
    search_fields = ('nombre',)
    readonly_fields = ('slug',)

    def imagen_preview(self, obj):
        if obj.imagen:
            return format_html('<img src="{}" style="height:40px;"/>', obj.imagen.url)
        return "-"
    imagen_preview.short_description = "Imagen"

# ------------------------
# Equipos
# ------------------------
@admin.register(Equipo)
class EquipoAdmin(AuditAdminMixin, admin.ModelAdmin):
    list_display = ('nombre', 'slug', 'cliente', 'tipo', 'imagen_preview', 'fecha_creacion', 'fecha_actualizacion')
    list_filter = ('cliente',)
    search_fields = ('nombre', 'tipo__nombre', 'cliente__nombre')
    readonly_fields = ('slug',)
    autocomplete_fields = ('cliente', 'tipo')

    def imagen_preview(self, obj):
        # 1) Mostrar imagen propia del equipo, si existe
        if getattr(obj, 'imagen', None):
            return format_html('<img src="{}" style="height:40px;"/>', obj.imagen.url)
        # 2) Si no tiene, usar la imagen del tipo de equipo (fallback)
        if obj.tipo and getattr(obj.tipo, 'imagen', None):
            return format_html('<img src="{}" style="height:40px;"/>', obj.tipo.imagen.url)
        # 3) Ninguna disponible
        return "Sin imagen"
    imagen_preview.short_description = "Imagen"

# ------------------------
# Análisis de Agua (modelo ancho por cliente)
# ------------------------
@admin.register(AnalisisAgua)
class AnalisisAguaAdmin(AuditAdminMixin, admin.ModelAdmin):
    list_display = (
        'cliente', 'fecha',
        'alcalinidad_p', 'alcalinidad_m', 'alcalinidad_carbonatos', 'alcalinidad_bicarbonatos',
        'alcalinidad_hidroxidos', 'dureza_total', 'hierro', 'oxigeno_disuelto', 'sulfito',
        'fosfato', 'posca_residual', 'solidos_suspendidos', 'solidos_totales', 'conductividad',
        'cloruros', 'ph', 'ciclos_concentracion', 'purga', 'silice',
        'indice_langellier', 'nitritos', 'turbidez', 'transporte_dureza', 'transporte_silice',
        'fecha_creacion', 'fecha_actualizacion'
    )
    list_filter = ('cliente',)
    search_fields = ('cliente__nombre',)

# ------------------------
# Análisis de Agua (detalle por equipo + variable)
# ------------------------
@admin.register(AnalisisAguaDetalle)
class AnalisisAguaDetalleAdmin(AuditAdminMixin, admin.ModelAdmin):
    list_display = ("equipo", "variable", "min_val", "max_val", "fecha_creacion", "fecha_actualizacion")
    list_filter = ("equipo", "variable")
    search_fields = ("equipo__nombre",)


# InfoClientes/admin.py

@admin.register(Contacto)
class ContactoAdmin(admin.ModelAdmin):
    list_display = ("nombre", "email", "telefono", "cargo", "cliente")
    search_fields = ("nombre", "email", "telefono", "cargo", "cliente__nombre")
    list_filter = ("cliente",)

@admin.register(TipoMuestra)
class TipoMuestraAdmin(admin.ModelAdmin):
    list_display = ("nombre",)
    search_fields = ("nombre",)