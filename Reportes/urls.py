from django.urls import path
from . import views

app_name = "Reportes"

urlpatterns = [
    path("", views.lista_clientes, name="lista_clientes"),
    path("cliente/<int:cliente_id>/", views.reporte_cliente, name="reporte_cliente"),
    path("cliente/<int:cliente_id>/pdf/", views.reporte_cliente_pdf, name="reporte_cliente_pdf"),
    path("cliente/<int:cliente_id>/configuracion/", views.configuracion_cliente, name="configuracion_cliente"),

    # ✅ API gráficos
    path("api/grafico-variable/", views.api_grafico_variable, name="api_grafico_variable"),

    path("test-email/", views.test_email, name="test_email"),
]