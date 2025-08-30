from django.urls import path
from ProyectoWebApp import views


urlpatterns = [
    
    path('',views.lista_cliente, name="Inicio"),
    path('informacion_cliente/',views.informacion_cliente, name="informacion_cliente"),
    #
    path('informacion_cliente/new/', views.create_informacion_cliente, name='create_informacion_cliente'),

    #
    path('ingreso_datos/',views.ingreso_datos, name="ingreso_datos"),
    path('generacion_reportes/',views.generacion_reportes, name="generacion_reportes"),
    path('datos_historicos/',views.datos_historicos, name="datos_historicos"),
    path('planificacion/',views.planificacion, name="planificacion"),
    path('lista_cliente/',views.lista_cliente, name="lista_cliente"),
    path('editar_cliente/<int:cliente_id>/', views.editar_cliente, name='create_editar_cliente'),

]