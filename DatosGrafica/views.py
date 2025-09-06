# DatosGrafica/views.py
from django.shortcuts import render
from django.db.models import Count
from plotly.subplots import make_subplots
import plotly.graph_objs as go

from InfoClientes.models import AnalisisAgua, AnalisisAguaDetalle
from ProyectoWebApp.views import _clientes_list_context
from IngresoDatos.models import MedicionAgua

# ------------------------------------------------------------
# Catálogo opcional: para mostrar TODOS los botones de variables.
# Las que no tengan datos quedarán deshabilitadas en la plantilla.
# ------------------------------------------------------------
VARS_CATALOGO = [
    "alcalinidad_carbonatos", "alcalinidad_hidroxidos", "alcalinidad_m", "alcalinidad_p",
    "ciclos_concentracion", "cloruros", "conductividad", "dureza_total", "fosfato", "hierro",
    "indice_langellier", "nitritos", "oxigeno_disuelto", "ph", "posca_residual", "purga",
    "silice", "solidos_suspendidos", "solidos_totales", "sulfito", "turbidez",
    "transporte_dureza", "transporte_silice",
]

# ---------- helpers ----------
def _has_field(model, name):
    try:
        return name in {f.name for f in model._meta.get_fields()}
    except Exception:
        return False

def _get_min_max(variable_slug, cliente_id=None, equipo_id=None):
    # TODO: conecta a tu fuente real de rangos
    return 0, 100

def _serie_desde_detalle(cliente_id, equipo_id, variable_slug):
    """Solo si AnalisisAguaDetalle tiene analisis+valor."""
    if not (_has_field(AnalisisAguaDetalle, "analisis") and _has_field(AnalisisAguaDetalle, "valor")):
        return [], []

    qs = (AnalisisAguaDetalle.objects
          .select_related("analisis")
          .filter(analisis__cliente_id=cliente_id, analisis__equipo_id=equipo_id)
          .order_by("analisis__fecha_muestreo", "analisis__created_at"))

    fechas, valores = [], []
    for d in qs:
        var_slug = getattr(getattr(d, "variable", None), "slug", None) or getattr(d, "variable", None)
        if var_slug != variable_slug:
            continue
        a = d.analisis
        fecha = getattr(a, "fecha_muestreo", None) or getattr(a, "created_at", None)
        if hasattr(fecha, "date"):
            fecha = fecha.date()
        v = getattr(d, "valor", None)
        if fecha is None or v is None:
            continue
        fechas.append(fecha)
        valores.append(v)
    return fechas, valores

def _serie_desde_analisis_json(cliente_id, equipo_id, variable_slug):
    """Si AnalisisAgua guarda variables en JSON ('valores'/'datos'/'payload')."""
    for field_name in ("valores", "datos", "payload"):
        if _has_field(AnalisisAgua, field_name):
            break
    else:
        return [], []

    if _has_field(AnalisisAgua, "equipo"):
        qs = AnalisisAgua.objects.filter(cliente_id=cliente_id, equipo_id=equipo_id)
    else:
        qs = AnalisisAgua.objects.filter(cliente_id=cliente_id)

    qs = qs.order_by("fecha_muestreo", "created_at")
    fechas, valores = [], []
    for a in qs:
        data = getattr(a, field_name, None) or {}
        if variable_slug not in data:
            continue
        fecha = getattr(a, "fecha_muestreo", None) or getattr(a, "created_at", None)
        if hasattr(fecha, "date"):
            fecha = fecha.date()
        v = data.get(variable_slug)
        if fecha is None or v is None:
            continue
        fechas.append(fecha)
        valores.append(v)
    return fechas, valores

def _serie_desde_medicionagua(cliente_id, equipo_id, variable_slug):
    """
    Fuente primaria actual: MedicionAgua.
    Usa created_at como fecha (cámbialo si luego tienes fecha de muestreo).
    """
    qs = (MedicionAgua.objects
          .filter(cliente_id=cliente_id, equipo_id=equipo_id, variable=variable_slug)
          .order_by("created_at")
          .values_list("created_at", "valor"))
    if not qs.exists():
        return [], []

    fechas, valores = [], []
    for dt, v in qs:
        try:
            val = float(v)
        except Exception:
            continue
        fecha = getattr(dt, "date", lambda: dt)()
        fechas.append(fecha)
        valores.append(val)
    return fechas, valores

# ---------- vistas ----------
def datos_historicos(request):
    """
    Lista de clientes (paginada) + bloque superior con pares cliente/equipo
    que tienen datos en MedicionAgua y sus variables para lanzar gráficos rápido.
    """
    ctx = _clientes_list_context(request)

    # Top pares con datos
    top_pares = (MedicionAgua.objects
                 .values('cliente_id', 'equipo_id')
                 .annotate(n=Count('id'))
                 .order_by('-n')[:50])

    # Estructura para el template: [{cliente_id, equipo_id, n, vars: [...]}, ...]
    pares_con_datos = []
    for row in top_pares:
        c, e, n = row['cliente_id'], row['equipo_id'], row['n']
        vars_dist = (MedicionAgua.objects
                     .filter(cliente_id=c, equipo_id=e)
                     .values_list('variable', flat=True)
                     .distinct()
                     .order_by('variable'))
        pares_con_datos.append({
            "cliente_id": c,
            "equipo_id": e,
            "n": n,
            "vars": list(vars_dist),
        })

    ctx.update({"pares_con_datos": pares_con_datos})
    return render(request, "DatosGrafica/datos_historicos.html", ctx)

def graficos(request, cliente_id, equipo_id, variable_slug):
    # 0) Variables con datos reales para ESTE cliente/equipo (para botones activos)
    vars_disponibles = list(
        MedicionAgua.objects
        .filter(cliente_id=cliente_id, equipo_id=equipo_id)
        .values_list("variable", flat=True)
        .distinct()
        .order_by("variable")
    )

    # 1) Serie principal: MedicionAgua
    fechas, valores = _serie_desde_medicionagua(cliente_id, equipo_id, variable_slug)

    # 2) Fallbacks históricos
    if not fechas:
        fechas, valores = _serie_desde_detalle(cliente_id, equipo_id, variable_slug)
    if not fechas:
        fechas, valores = _serie_desde_analisis_json(cliente_id, equipo_id, variable_slug)

    # Contexto común para que la botonera SIEMPRE se muestre
    base_ctx = {
        "cliente_id": cliente_id,
        "equipo_id": equipo_id,
        "variable_slug": variable_slug,
        "vars_disponibles": vars_disponibles,  # con datos reales
        "vars_todas": VARS_CATALOGO,           # catálogo completo (opcional)
    }

    # Si no hay serie, renderiza con mensaje pero dejando los botones
    if not fechas:
        return render(request, "DatosGrafica/graficos.html", {
            **base_ctx,
            "titulo": f"{variable_slug} — sin datos",
            "graph_json": None,
            "msg": "Aún no hay mediciones para los filtros seleccionados.",
        })

    # Construye la figura
    vmin, vmax = _get_min_max(variable_slug, cliente_id, equipo_id)

    fig = make_subplots(specs=[[{"secondary_y": False}]])
    fig.add_trace(go.Scatter(
        x=fechas, y=valores, mode="lines+markers",
        name=variable_slug.upper(), marker_symbol="square"
    ))
    fig.add_trace(go.Scatter(
        x=fechas, y=[vmin] * len(fechas), mode="lines",
        name="Valor Mínimo", line=dict(dash="dash")
    ))
    fig.add_trace(go.Scatter(
        x=fechas, y=[vmax] * len(fechas), mode="lines",
        name="Valor Máximo", line=dict(dash="dash")
    ))
    fig.update_layout(
        title=f"{variable_slug} — Cliente {cliente_id} / Equipo {equipo_id}",
        margin=dict(l=40, r=20, t=40, b=40),
        xaxis_title="Fecha",
        yaxis_title="Valor",
        hovermode="x unified",
    )

    return render(request, "DatosGrafica/graficos.html", {
        **base_ctx,
        "titulo": variable_slug,
        "graph_json": fig.to_json(),
    })
