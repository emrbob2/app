# InfoClientes/admin.py
from django.contrib import admin
from django.utils.html import format_html

from .models import (
    Provincia, Ciudad, Zona, TipoCliente, SectorIndustrial,
    Clientes, TipoEquipo, Equipo,
    TipoMuestra, Contacto,
    TipoEquipoVariable, ContactoInterno,
    AnalisisAguaDetalle,   # ✅ sí existe
)


class AuditAdminMixin:
    readonly_fields = ("creado_por", "modificado_por")

    def save_model(self, request, obj, form, change):
        if hasattr(obj, "creado_por") and not obj.creado_por:
            obj.creado_por = request.user
        if hasattr(obj, "modificado_por"):
            obj.modificado_por = request.user
        super().save_model(request, obj, form, change)


class TipoEquipoVariableInline(admin.TabularInline):
    model = TipoEquipoVariable
    extra = 1  # ✅ para que se vea al menos una fila
    fields = ("variable", "min_val", "max_val", "activo")
    ordering = ("variable",)


@admin.register(TipoEquipo)
class TipoEquipoAdmin(AuditAdminMixin, admin.ModelAdmin):
    list_display = ("nombre", "slug", "imagen_preview", "fecha_creacion", "fecha_actualizacion")
    search_fields = ("nombre",)
    readonly_fields = ("slug",)
    inlines = [TipoEquipoVariableInline]

    def imagen_preview(self, obj):
        if obj.imagen:
            return format_html('<img src="{}" style="height:40px;"/>', obj.imagen.url)
        return "-"
    imagen_preview.short_description = "Imagen"


@admin.register(Equipo)
class EquipoAdmin(AuditAdminMixin, admin.ModelAdmin):
    list_display = ("nombre", "cliente", "tipo", "slug")
    search_fields = ("nombre", "cliente__nombre", "tipo__nombre")
    list_filter = ("cliente", "tipo")
    readonly_fields = ("slug",)


@admin.register(Clientes)
class ClientesAdmin(AuditAdminMixin, admin.ModelAdmin):
    list_display = ("nombre", "ruc", "ciudad", "config_ok", "fecha_creacion", "fecha_actualizacion")
    search_fields = ("nombre", "ruc", "ciudad")
    list_filter = ("config_ok",)


@admin.register(Contacto)
class ContactoAdmin(admin.ModelAdmin):
    list_display = ("nombre", "email", "telefono", "cargo", "cliente")
    search_fields = ("nombre", "email", "cliente__nombre")
    list_filter = ("cliente",)


@admin.register(ContactoInterno)
class ContactoInternoAdmin(admin.ModelAdmin):
    list_display = ("nombre", "email", "activo")
    list_filter = ("activo",)
    search_fields = ("nombre", "email")


@admin.register(TipoMuestra)
class TipoMuestraAdmin(admin.ModelAdmin):
    list_display = ("nombre",)
    search_fields = ("nombre",)


@admin.register(Provincia)
class ProvinciaAdmin(admin.ModelAdmin):
    list_display = ("nombre",)

@admin.register(Ciudad)
class CiudadAdmin(admin.ModelAdmin):
    list_display = ("nombre",)

@admin.register(Zona)
class ZonaAdmin(admin.ModelAdmin):
    list_display = ("nombre",)

@admin.register(TipoCliente)
class TipoClienteAdmin(admin.ModelAdmin):
    list_display = ("nombre",)

@admin.register(SectorIndustrial)
class SectorIndustrialAdmin(admin.ModelAdmin):
    list_display = ("nombre",)
