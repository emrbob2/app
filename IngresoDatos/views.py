# IngresoDatos/views.py
from django.shortcuts import render
from django.core.paginator import Paginator
from django.db.models import Q
from django.db.models.functions import Lower
from InfoClientes.models import Clientes

def _clientes_list_context(request):
    q = (request.GET.get('q') or '').strip()
    qs = (Clientes.objects
          .select_related('provincia','zona','tipo_cliente','sector_industrial'))
    if q:
        qs = qs.filter(
            Q(nombre__icontains=q) |
            Q(ruc__icontains=q) |
            Q(ciudad__icontains=q) |
            Q(direccion__icontains=q) |
            Q(provincia__nombre__icontains=q) |
            Q(zona__nombre__icontains=q) |
            Q(tipo_cliente__nombre__icontains=q) |
            Q(sector_industrial__nombre__icontains=q)
        )
    qs = qs.order_by(Lower('nombre'), 'id')
    page_obj = Paginator(qs, 10).get_page(request.GET.get('page'))
    return {"clientes": page_obj, "page_obj": page_obj, "q": q}

def lista_cliente(request):
    ctx = _clientes_list_context(request)
    return render(request, "ProyectoWebApp/lista_cliente.html", ctx)

def ingreso_datos(request):
    ctx = _clientes_list_context(request)
    return render(request, "IngresoDatos/ingreso_datos.html", ctx)


from django.shortcuts import render, get_object_or_404
from django.core.paginator import Paginator
from django.db.models import Q
from django.db.models.functions import Lower
from InfoClientes.models import Clientes

def _clientes_list_context(request):
    q = (request.GET.get('q') or '').strip()
    qs = (Clientes.objects
          .select_related('provincia','zona','tipo_cliente','sector_industrial'))
    if q:
        qs = qs.filter(
            Q(nombre__icontains=q) |
            Q(ruc__icontains=q) |
            Q(ciudad__icontains=q) |
            Q(direccion__icontains=q) |
            Q(provincia__nombre__icontains=q) |
            Q(zona__nombre__icontains=q) |
            Q(tipo_cliente__nombre__icontains=q) |
            Q(sector_industrial__nombre__icontains=q)
        )
    qs = qs.order_by(Lower('nombre'), 'id')
    page_obj = Paginator(qs, 10).get_page(request.GET.get('page'))
    return {"clientes": page_obj, "page_obj": page_obj, "q": q}

def lista_cliente(request):
    ctx = _clientes_list_context(request)
    return render(request, "ProyectoWebApp/lista_cliente.html", ctx)

def ingreso_datos(request):
    ctx = _clientes_list_context(request)
    return render(request, "IngresoDatos/ingreso_datos.html", ctx)

# NUEVA VISTA
def ver_datos(request, cliente_id):
    cliente = get_object_or_404(
        Clientes.objects.select_related('provincia', 'zona', 'tipo_cliente', 'sector_industrial'),
        pk=cliente_id
    )
    equipos = cliente.equipo_set.select_related('tipo').order_by('nombre')
    contactos = getattr(cliente, 'contactos', None)
    if contactos is not None:
        contactos = contactos.all().order_by('id')

    ctx = {
        "cliente": cliente,
        "equipos": equipos,
        "contactos": contactos,
    }
    # Asegúrate de tener este template en IngresoDatos/templates/IngresoDatos/ver_datos.html
    return render(request, "IngresoDatos/ver_datos.html", ctx)



