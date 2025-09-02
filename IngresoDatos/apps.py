from django.apps import AppConfig

class IngresoDatosConfig(AppConfig):   # <- Nombre EXACTO
    default_auto_field = "django.db.models.BigAutoField"
    name = "IngresoDatos"
    verbose_name = "Ingreso de Datos"
