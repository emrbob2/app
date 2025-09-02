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



