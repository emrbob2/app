from django.urls import path
from . import views

app_name = 'Reportes'
urlpatterns = [
    path('', views.lista_clientes, name='lista_clientes'),
    path('cliente/<int:cliente_id>/', views.reporte_cliente, name='reporte_cliente'),
    path('cliente/<int:cliente_id>/pdf/', views.reporte_cliente_pdf, name='reporte_cliente_pdf'),
]
