from django.apps import AppConfig


class ProyectowebappConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'ProyectoWebApp'

class IngresoDatosConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "IngresoDatos"
    verbose_name = "Ingreso de Datos"