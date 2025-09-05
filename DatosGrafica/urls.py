from django.urls import path
from . import views

app_name = "DatosHistoricos"

urlpatterns = [
    path("", views.datos_historicos, name="datos_historicos"),  # lista de clientes
    path("grafico/<int:cliente_id>/<int:equipo_id>/<slug:variable_slug>/",
         views.graficos, name="graficos"),
]
