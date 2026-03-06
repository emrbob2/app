from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),

    # Auth
    path('accounts/', include('django.contrib.auth.urls')),

    # Apps (prefijos específicos primero)
    path('reportes/', include(('Reportes.urls', 'Reportes'), namespace='Reportes')),
    path('ingreso_datos/', include(('IngresoDatos.urls', 'IngresoDatos'), namespace='IngresoDatos')),
    path('datos_historicos/', include(('DatosGrafica.urls', 'DatosHistoricos'), namespace='DatosHistoricos')),

    # ✅ App raíz AL FINAL (para que no se coma todo)
    path('', include('ProyectoWebApp.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)