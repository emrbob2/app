# IngresoDatos/views.py
from django.shortcuts import render, get_object_or_404, redirect
from django.core.paginator import Paginator
from django.db.models import Q
from django.db.models.functions import Lower
from django.utils import timezone
from django.urls import reverse

from InfoClientes.models import (
    Clientes,
    Equipo,
    AnalisisAgua,
    AnalisisAguaDetalle,
    TipoEquipo, TipoMuestra,
)

# ------------------------------
# BÚSQUEDA Y LISTADO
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
# ver_datos (usa tus modelos actuales)
# - Equipo: nombre, tipo.nombre, fecha_creacion, fecha_actualizacion
# - AnalisisAguaDetalle: último min/max por variable (por equipo)
# - Observaciones: historial (para mostrar debajo del textarea)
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

        # Último por variable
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

    # --- Observaciones para el historial (se cargan aquí para mostrar en la vista)
    from IngresoDatos.models import Observacion  # import local para evitar ciclos si reorganizas más tarde
    obs_qs = (Observacion.objects
              .filter(cliente=cliente)
              .select_related("created_by")
              .order_by("-created_at"))[:50]
    obs_count = Observacion.objects.filter(cliente=cliente).count()

    ctx = {
        "cliente": cliente,
        "equipos": equipos,
        "contactos": contactos,
        "equipos_payload": equipos_payload,
        "hoy": timezone.localdate(),
        "tipos_equipo": TipoEquipo.objects.all().order_by("nombre"),
        "tipos_muestra": TipoMuestra.objects.order_by("nombre"),
        "observaciones": obs_qs,
        "obs_count": obs_count,
    }
    return render(request, "IngresoDatos/ver_datos.html", ctx)


# ==============================
# NUEVO: Guardar mediciones + observación del textarea
# ==============================
import re
from decimal import Decimal, InvalidOperation
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.contrib import messages

from IngresoDatos.models import MedicionAgua, Observacion  # modelos nuevos

# Ajusta a los name de tus inputs (dato_{variable}_{idx})
VARIABLES = [
    "alcalinidad_p","alcalinidad_m","alcalinidad_carbonatos","alcalinidad_bicarbonatos",
    "alcalinidad_hidroxidos","dureza_total","hierro","oxigeno_disuelto","sulfito","fosfato",
    "posca_residual","solidos_suspendidos","solidos_totales","conductividad","cloruros","ph",
    "ciclos_concentracion","purga","silice","indice_langellier","nitritos","turbidez",
    "transporte_dureza","transporte_silice",
]

IDX_RE = re.compile(r".*_(\d+)$")  # captura el índice final: dato_ph_3 -> "3"

@login_required
@transaction.atomic
def guardar_mediciones(request, cliente_id):
    """
    Lee TODOS los análisis clonados en el form y crea filas de MedicionAgua.
    Además guarda el textarea de observaciones con el mismo submit.
    """
    if request.method != "POST":
        return redirect(request.META.get("HTTP_REFERER") or "/")

    cliente = get_object_or_404(
        Clientes.objects.select_related('provincia', 'zona', 'tipo_cliente', 'sector_industrial'),
        pk=cliente_id
    )

    # Equipos del cliente
    equipos_cliente = list(cliente.equipo_set.select_related('tipo').order_by('id'))
    unico_equipo = equipos_cliente[0] if len(equipos_cliente) == 1 else None
    equipos_by_id = {str(e.id): e for e in equipos_cliente}

    # Equipo global oculto (opcional)
    equipo_id_global = request.POST.get("equipo_id")

    # Detectar índices clonados presentes en POST
    indices = set()
    for key in request.POST.keys():
        m = IDX_RE.match(key)
        if m:
            indices.add(m.group(1))
    usar_idx = bool(indices)
    if not usar_idx:
        indices = {"1"}  # form plano sin sufijos

    creadas = 0
    errores = []
    ultimo_tipo_muestra = None  # por si quieres usarlo en la observación

    for idx in sorted(indices, key=lambda x: int(x)):
        # --- Tipo de muestra (por índice o global)
        tipo_muestra_id = request.POST.get(f"tipo_muestra_{idx}") or request.POST.get("tipo_muestra_global")
        if not tipo_muestra_id:
            errores.append(f"Falta seleccionar 'Tipo de muestra' para el análisis #{idx}.")
            continue
        tipo_muestra = get_object_or_404(TipoMuestra, pk=tipo_muestra_id)
        ultimo_tipo_muestra = tipo_muestra  # guarda el último visto

        # --- Equipo (prioriza selección explícita > global > único)
        equipo_id = request.POST.get(f"equipo_{idx}") or equipo_id_global
        if equipo_id and equipo_id in equipos_by_id:
            equipo = equipos_by_id[equipo_id]
        elif unico_equipo:
            equipo = unico_equipo
        else:
            errores.append(
                f"No se pudo determinar el equipo para el análisis #{idx}. "
                f"Proporcione equipo_{idx} o un equipo_id global cuando hay múltiples equipos."
            )
            continue

        # Tipo de equipo (tu modelo Equipo usa 'tipo')
        tipo_equipo = getattr(equipo, "tipo", None)
        if not tipo_equipo:
            errores.append(f"El equipo {equipo.id} no tiene tipo asociado.")
            continue

        # --- Crear una medición por cada variable con valor
        for var in VARIABLES:
            key = f"dato_{var}_{idx}" if usar_idx else f"dato_{var}"
            raw = (request.POST.get(key) or "").strip()
            if not raw:
                continue
            try:
                val = Decimal(raw.replace(",", "."))  # permite coma decimal
            except InvalidOperation:
                errores.append(f"Valor inválido para {var} en análisis #{idx}: '{raw}'")
                continue

            MedicionAgua.objects.create(
                cliente=cliente,
                equipo=equipo,
                tipo_equipo=tipo_equipo,
                tipo_muestra=tipo_muestra,
                variable=var,
                valor=val,
                created_by=request.user,
                updated_by=request.user,
            )
            creadas += 1

    # --- Guardar observación con el mismo submit (sin botón "Añadir")
    obs_text = (request.POST.get("observacion_text") or "").strip()
    if obs_text:
        # Determinar un equipo para la observación (si se puede)
        equipo_for_obs = None
        if equipo_id_global and equipo_id_global in equipos_by_id:
            equipo_for_obs = equipos_by_id[equipo_id_global]
        elif unico_equipo:
            equipo_for_obs = unico_equipo

        Observacion.objects.create(
            nombre_comercial=cliente.nombre,
            cliente=cliente,
            equipo=equipo_for_obs,
            tipo_equipo=getattr(equipo_for_obs, "tipo", None) if equipo_for_obs else None,
            tipo_muestra=ultimo_tipo_muestra,  # opcional: el último tipo de muestra usado
            texto=obs_text,
            created_by=request.user,
            updated_by=request.user,
        )
        messages.success(request, "Observación guardada.")

    # Mensajes a la UI de mediciones
    if errores:
        for e in errores:
            messages.error(request, e)

    if creadas:
        messages.success(request, f"Se guardaron {creadas} medición(es).")
    else:
        if not obs_text:  # si no hubo observación tampoco
            messages.info(request, "No se registraron mediciones.")

    # Volver a la misma página o a ver_datos
    return redirect(request.META.get("HTTP_REFERER") or reverse("IngresoDatos:ver_datos", args=[cliente_id]))
