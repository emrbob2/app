from django.contrib import admin
from .models import MedicionAgua, ResumenAgua, Observacion


@admin.register(MedicionAgua)
class MedicionAguaAdmin(admin.ModelAdmin):
    list_display = (
        "cliente", "equipo", "tipo_equipo", "tipo_muestra",
        "variable", "valor", "created_at", "created_by",
    )
    list_filter  = ("cliente", "tipo_equipo", "tipo_muestra", "variable")
    search_fields = ("cliente__nombre", "equipo__nombre")
    autocomplete_fields = ("cliente", "equipo", "tipo_equipo", "tipo_muestra", "created_by", "updated_by")


@admin.register(ResumenAgua)
class ResumenAguaAdmin(admin.ModelAdmin):
    list_display = (
        "nombre_comercial", "equipo", "tipo_equipo", "tipo_muestra",
        "variable", "min_val", "min_at", "max_val", "max_at", "updated_at",
    )
    list_filter  = ("cliente", "tipo_equipo", "tipo_muestra", "variable")
    search_fields = ("nombre_comercial", "cliente__nombre", "equipo__nombre")
    autocomplete_fields = ("cliente", "equipo", "tipo_equipo", "tipo_muestra",
                           "min_medicion", "max_medicion", "created_by", "updated_by")


@admin.register(Observacion)
class ObservacionAdmin(admin.ModelAdmin):
    list_display  = ("nombre_comercial", "cliente", "equipo", "tipo_equipo", "tipo_muestra", "created_at", "created_by")
    list_filter   = ("cliente", "tipo_equipo", "tipo_muestra")
    search_fields = ("nombre_comercial", "cliente__nombre", "equipo__nombre", "texto")
    readonly_fields = ("created_at", "updated_at")
    autocomplete_fields = ("cliente", "equipo", "tipo_equipo", "tipo_muestra", "created_by", "updated_by")
