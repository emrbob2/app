# IngresoDatos/views.py
from django.shortcuts import render, get_object_or_404
from django.core.paginator import Paginator
from django.db.models import Q
from django.db.models.functions import Lower
from django.utils import timezone
from InfoClientes.models import (
    Clientes,
    Equipo,
    AnalisisAgua,
    AnalisisAguaDetalle,
    TipoEquipo, TipoMuestra,
)

# ------------------------------
# BÚSQUEDA Y LISTADO (como tenías)
# ------------------------------
def _clientes_list_context(request):
    q = (request.GET.get('q') or '').strip()
    qs = (Clientes.objects
          .select_related('provincia', 'zona', 'tipo_cliente', 'sector_industrial'))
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

# ------------------------------
# ver_datos: SOLO campos existentes en tus modelos
# - Equipo: nombre, tipo.nombre, fecha_creacion, fecha_actualizacion
# - AnalisisAguaDetalle: último min/max por variable (por equipo)
# ------------------------------
def ver_datos(request, cliente_id):
    cliente = get_object_or_404(
        Clientes.objects.select_related('provincia', 'zona', 'tipo_cliente', 'sector_industrial'),
        pk=cliente_id
    )

    equipos = (
        cliente.equipo_set
        .select_related('tipo')
        .order_by('nombre')
    )

    contactos = getattr(cliente, 'contactos', None)
    if contactos is not None:
        contactos = contactos.all().order_by('id')

    equipos_payload = []
    for eq in equipos:
        # Todos los detalles del equipo, ordenados por variable y fecha desc
        detalles_qs = (
            AnalisisAguaDetalle.objects
            .filter(equipo=eq)
            .order_by('variable', '-fecha', '-id')
        )

        # Nos quedamos con el último por variable
        ultimos_por_var = {}
        for d in detalles_qs:
            if d.variable not in ultimos_por_var:
                ultimos_por_var[d.variable] = d

        detalles = []
        for var, d in ultimos_por_var.items():
            detalles.append({
                "variable": var,
                "minimo": d.min_val,
                "maximo": d.max_val,
            })

        equipos_payload.append({
            "equipo_id": eq.id,
            "equipo_nombre": eq.nombre,
            "tipo_equipo": getattr(getattr(eq, 'tipo', None), 'nombre', None),
            "fecha_creacion": eq.fecha_creacion.isoformat() if eq.fecha_creacion else None,
            "fecha_actualizacion": eq.fecha_actualizacion.isoformat() if eq.fecha_actualizacion else None,
            "detalles": detalles,
        })

    ctx = {
        "cliente": cliente,
        "equipos": equipos,
        "contactos": contactos,
        "equipos_payload": equipos_payload,
        "hoy": timezone.localdate(),
        "tipos_equipo": TipoEquipo.objects.all().order_by("nombre"),  # ⬅️ AÑADIDO
        "tipos_muestra": TipoMuestra.objects.order_by("nombre"),

    }
    return render(request, "IngresoDatos/ver_datos.html", ctx)

