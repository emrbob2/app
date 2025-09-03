from django.urls import path
from . import views

app_name = "IngresoDatos"

urlpatterns = [
    path("", views.ingreso_datos, name="ingreso_datos"),           # /ingreso_datos/
    path("lista/", views.lista_cliente, name="lista_cliente"),     # /ingreso_datos/lista/
    path("ver/<int:cliente_id>/", views.ver_datos, name="ver_datos"),  # /ingreso_datos/ver/ID/
]


