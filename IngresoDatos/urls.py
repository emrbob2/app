# IngresoDatos/urls.py
from django.urls import path
from . import views  # <-- importa el módulo completo

app_name = "IngresoDatos"

urlpatterns = [
    path("clientes/", views.lista_cliente, name="lista_cliente"),
    path("", views.ingreso_datos, name="ingreso_datos"),
    path("ver/<int:cliente_id>/", views.ver_datos, name="ver_datos"),
    # aquí usamos la vista definida en IngresoDatos/views.py
    path("clientes/<int:cliente_id>/mediciones/guardar/", views.guardar_mediciones, name="guardar_mediciones"),
]


