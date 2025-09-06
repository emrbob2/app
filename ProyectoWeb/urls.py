from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),

    # ✅ Autenticación estándar de Django (login, logout, reset, etc.)
    path('accounts/', include('django.contrib.auth.urls')),

    # Tu app raíz
    path('', include('ProyectoWebApp.urls')),

    # Otras apps
    path('ingreso_datos/', include(('IngresoDatos.urls', 'IngresoDatos'), namespace='IngresoDatos')),
    path('datos_historicos/', include(('DatosGrafica.urls', 'DatosHistoricos'), namespace='DatosHistoricos')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

