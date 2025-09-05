# DatosGrafica/views.py
from django.shortcuts import render
from plotly.subplots import make_subplots
import plotly.graph_objs as go
from InfoClientes.models import AnalisisAgua, AnalisisAguaDetalle
from ProyectoWebApp.views import _clientes_list_context  # reutiliza tu helper

# ---------- helpers ----------
def _has_field(model, name):
    try:
        return name in {f.name for f in model._meta.get_fields()}
    except Exception:
        return False

def _get_min_max(variable_slug, cliente_id=None, equipo_id=None):
    # TODO: conéctalo a tu fuente real de rangos (por equipo/variable si aplica)
    return 0, 100

def _serie_desde_detalle(cliente_id, equipo_id, variable_slug):
    """
    Lee serie temporal desde AnalisisAguaDetalle cuando EXISTEN
    los campos analisis (FK) y valor (numérico).
    Devuelve (fechas, valores) o ([], []) si no aplica.
    """
    if not (_has_field(AnalisisAguaDetalle, "analisis") and _has_field(AnalisisAguaDetalle, "valor")):
        return [], []

    qs = (AnalisisAguaDetalle.objects
          .select_related("analisis")
          .filter(
              analisis__cliente_id=cliente_id,
              analisis__equipo_id=equipo_id
          )
          .order_by("analisis__fecha_muestreo", "analisis__created_at"))

    fechas, valores = [], []
    for d in qs:
        # variable puede ser texto o FK con slug
        var_slug = getattr(getattr(d, "variable", None), "slug", None) or getattr(d, "variable", None)
        if var_slug != variable_slug:
            continue
        a = d.analisis
        fecha = getattr(a, "fecha_muestreo", None) or getattr(a, "created_at", None)
        if hasattr(fecha, "date"):
            fecha = fecha.date()
        if fecha is None:
            continue
        v = getattr(d, "valor", None)
        if v is None:
            continue
        fechas.append(fecha)
        valores.append(v)
    return fechas, valores

def _serie_desde_analisis_json(cliente_id, equipo_id, variable_slug):
    """
    Lee serie temporal desde AnalisisAgua cuando los valores
    de variables están en un JSON (por ejemplo 'valores' o 'datos').
    Ajusta 'field_name' al real en tu modelo.
    """
    for field_name in ("valores", "datos", "payload"):
        if _has_field(AnalisisAgua, field_name):
            break
    else:
        return [], []

    qs = (AnalisisAgua.objects
          .filter(cliente_id=cliente_id, equipo_id=equipo_id)
          .order_by("fecha_muestreo", "created_at"))

    fechas, valores = [], []
    for a in qs:
        data = getattr(a, field_name, None) or {}
        if variable_slug not in data:
            continue
        fecha = getattr(a, "fecha_muestreo", None) or getattr(a, "created_at", None)
        if hasattr(fecha, "date"):
            fecha = fecha.date()
        if fecha is None:
            continue
        v = data.get(variable_slug)
        if v is None:
            continue
        fechas.append(fecha)
        valores.append(v)
    return fechas, valores

# ---------- VISTAS ----------
def datos_historicos(request):
    ctx = _clientes_list_context(request)
    return render(request, "DatosGrafica/datos_historicos.html", ctx)


def graficos(request, cliente_id, equipo_id, variable_slug):
    # 1) Intenta ruta detalle (AnalisisAguaDetalle con analisis+valor)
    fechas, valores = _serie_desde_detalle(cliente_id, equipo_id, variable_slug)

    # 2) Si no hay datos, intenta ruta AnalisisAgua con JSON
    if not fechas:
        fechas, valores = _serie_desde_analisis_json(cliente_id, equipo_id, variable_slug)

    if not fechas:
        return render(request, "DatosGrafica/graficos.html", {
            "titulo": f"{variable_slug} — sin datos",
            "graph_json": None,
            "msg": "Aún no hay mediciones para los filtros seleccionados."
        })

    vmin, vmax = _get_min_max(variable_slug, cliente_id, equipo_id)

    fig = make_subplots(specs=[[{"secondary_y": False}]])
    fig.add_trace(go.Scatter(
        x=fechas, y=valores, mode="lines+markers",
        name=variable_slug.upper(), marker_symbol="square"
    ))
    fig.add_trace(go.Scatter(
        x=fechas, y=[vmin]*len(fechas), mode="lines",
        name="Valor Mínimo", line=dict(dash="dash")
    ))
    fig.add_trace(go.Scatter(
        x=fechas, y=[vmax]*len(fechas), mode="lines",
        name="Valor Máximo", line=dict(dash="dash")
    ))
    fig.update_layout(
        title=f"{variable_slug} — Cliente {cliente_id} / Equipo {equipo_id}",
        margin=dict(l=40, r=20, t=40, b=40),
        xaxis_title="Fecha",
        yaxis_title="Valor",
        hovermode="x unified"
    )

    return render(request, "DatosGrafica/graficos.html", {
        "titulo": variable_slug,
        "graph_json": fig.to_json(),
    })
