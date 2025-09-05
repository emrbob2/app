"""
URL configuration for ProyectoWeb project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.auth import views as auth_views



urlpatterns = [
    path('admin/', admin.site.urls),

    # App principal en la raíz
    path('', include('ProyectoWebApp.urls')),

    # App IngresoDatos bajo /ingreso_datos/
    path('ingreso_datos/', include(('IngresoDatos.urls', 'IngresoDatos'), namespace='IngresoDatos')),

    path('accounts/login/', auth_views.LoginView.as_view(), name='login'),
    path('accounts/logout/', auth_views.LogoutView.as_view(), name='logout'),

    path("datos_historicos/", include("DatosGrafica.urls")),
    
  # Datos históricos (app dedicada)
    path(
        'datos_historicos/',
        include(('DatosGrafica.urls', 'DatosHistoricos'), namespace='DatosHistoricos')
),

]

# 👇 Esto sirve archivos de MEDIA_URL solo en modo DEBUG
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)




