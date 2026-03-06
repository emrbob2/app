# DatosGrafica/views.py
from datetime import timedelta
from django.shortcuts import render, get_object_or_404
from django.db.models import Count, Exists, OuterRef
from django.apps import apps
from django.http import JsonResponse
from plotly.subplots import make_subplots
import plotly.graph_objs as go
import re, unicodedata
from django.db.models import Exists, OuterRef

from InfoClientes.models import (
    Clientes,
    Equipo,
    VARIABLES_AGUA_CHOICES,
)
from ProyectoWebApp.views import _clientes_list_context
from IngresoDatos.models import MedicionAgua

# ------------------------------------------------------------
# Catálogo opcional (orden sugerido para los botones)
# ------------------------------------------------------------
VARS_CATALOGO = [
    "alcalinidad_carbonatos","alcalinidad_hidroxidos","alcalinidad_m","alcalinidad_p",
    "ciclos_concentracion","cloruros","conductividad","dureza_total","fosfato","hierro",
    "indice_langellier","nitritos","oxigeno_disuelto","ph","posca_residual","purga",
    "silice","solidos_suspendidos","solidos_totales","sulfito","turbidez",
    "transporte_dureza","transporte_silice",
]

# ---- Unidades por variable ----
UNIDADES = {
    "alcalinidad_p":"ppm de CaCO3",
    "alcalinidad_m":"ppm de CaCO3",
    "alcalinidad_carbonatos":"ppm de CaCO3",
    "alcalinidad_bicarbonatos":"ppm de CaCO3",
    "alcalinidad_hidroxidos":"ppm de CaCO3",
    "ph": "pH",
    "sulfito": "ppm S03",
    "conductividad": "microomhs",
    "dureza_total": "ppm CaCO3",
    "cloruros": "ppm Cl",
    "fosfato": "ppm PO4",
    "posca_residual": "ppm",
    "hierro": "ppm Fe",
    "oxigeno_disuelto": "ppm CO₂",
    "solidos_suspendidos": "ppm",
    "solidos_totales": "ppm",
    "silice": "ppm S02",
    "ciclos_concentracion": "—",
    "indice_langellier": "—",
    "purga": "%",
    "nitritos": "—",
    "turbidez": "—",
    "transporte_dureza": "—",
    "transporte_silice": "—",
}

SHOW_BANDA = True  # Banda entre Min y Max

# ---------- helpers ----------
def _has_field(model, name):
    try:
        return name in {f.name for f in model._meta.get_fields()}
    except Exception:
        return False

def _norm(s: str) -> str:
    if s is None:
        return ""
    s = str(s)
    s = unicodedata.normalize("NFKD", s).encode("ASCII", "ignore").decode("ASCII")
    s = s.lower()
    s = re.sub(r"\(.*?\)", " ", s)
    s = s.replace("/", " ")
    s = re.sub(r"[^a-z0-9]+", "_", s)
    s = re.sub(r"_+", "_", s).strip("_")
    return s

VAR_ALIAS = {
    "alcalinidad_p": "alcalinidad_p",
    "alcalinidad_m": "alcalinidad_m",
    "alcalinidad_carbonatos": "alcalinidad_carbonatos",
    "alcalinidad_bicarbonatos": "alcalinidad_bicarbonatos",
    "alcalinidad_hidroxidos": "alcalinidad_hidroxidos",
    "dureza_total": "dureza_total",
    "oxigeno_disuelto": "oxigeno_disuelto",
    "fosfato": "fosfato",
    "posca_residual": "posca_residual",
}

def _get_detalle_model():
    candidates = [
        ("IngresoDatos", "AnalisisAguaDetalle"),
        ("InfoClientes", "AnalisisAguaDetalle"),
        ("IngresoDatos", "DetalleAnalisisAgua"),
        ("InfoClientes", "DetalleAnalisisAgua"),
    ]
    for app_label, model_name in candidates:
        try:
            m = apps.get_model(app_label, model_name)
            if m is not None:
                return m
        except LookupError:
            continue
    return None

DETALLE_MODEL = _get_detalle_model()

def _get_min_max(variable_slug, cliente_id=None, equipo_id=None):
    if not equipo_id or DETALLE_MODEL is None:
        return None, None

    slug = VAR_ALIAS.get(variable_slug, variable_slug)
    targets = {_norm(slug), _norm(variable_slug)}

    qs = (DETALLE_MODEL.objects
          .filter(equipo_id=equipo_id)
          .order_by("-fecha"))

    vmin = vmax = None
    for d in qs:
        nombre_det = getattr(d, "variable", "")
        if _norm(nombre_det) not in targets:
            continue

        vmin_raw = (getattr(d, "min_val", None)
                    or getattr(d, "minimo", None)
                    or getattr(d, "min", None))
        vmax_raw = (getattr(d, "max_val", None)
                    or getattr(d, "maximo", None)
                    or getattr(d, "max", None))

        try:
            vmin = float(vmin_raw) if vmin_raw not in (None, "") else None
        except Exception:
            vmin = None
        try:
            vmax = float(vmax_raw) if vmax_raw not in (None, "") else None
        except Exception:
            vmax = None

        if vmin is not None or vmax is not None:
            break

    return vmin, vmax

def _serie_desde_analisis_json(cliente_id, equipo_id, variable_slug):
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

def _add_outliers(fig, xs, ys, vmin, vmax, unidad_y):
    if not xs or not ys or (vmin is None and vmax is None):
        return

    out_x, out_y, out_txt = [], [], []
    for x, y in zip(xs, ys):
        try:
            yv = float(y)
        except (TypeError, ValueError):
            continue
        if (vmin is not None and yv < vmin) or (vmax is not None and yv > vmax):
            out_x.append(x)
            out_y.append(yv)
            out_txt.append(f"{yv:.2f}")

    if out_x:
        fig.add_trace(go.Scatter(
            x=out_x, y=out_y,
            mode="markers+text",
            name="Fuera de rango",
            showlegend=True,
            marker=dict(
                symbol="x",
                size=12,
                color="#d32f2f",
                line=dict(width=2, color="#d32f2f")
            ),
            text=out_txt,
            textposition="top center",
            textfont=dict(color="#d32f2f", size=11),
            hovertemplate="Fecha: %{x}<br>Valor: %{y} "
                          + ("" if unidad_y in (None, "—") else str(unidad_y))
                          + "<extra>Fuera de rango</extra>",
            cliponaxis=False
        ))

# ---------- vistas ----------
def datos_historicos(request):
    ctx = _clientes_list_context(request)

    top_pares = (MedicionAgua.objects
                 .values('cliente_id', 'equipo_id')
                 .annotate(n=Count('id'))
                 .order_by('-n')[:50])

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
    vars_disponibles = list(
        MedicionAgua.objects
        .filter(cliente_id=cliente_id, equipo_id=equipo_id)
        .values_list("variable", flat=True)
        .distinct()
        .order_by("variable")
    )

    LABELS = dict(VARIABLES_AGUA_CHOICES)

    def _label_corta(txt: str) -> str:
        return re.sub(r"\s*\(.*?\)\s*", "", txt or "").strip()

    slugs_total = list(dict.fromkeys(list(VARS_CATALOGO) + list(LABELS.keys())))

    vars_botones = []
    for s in slugs_total:
        etiqueta = LABELS.get(s, s.replace("_", " ").upper())
        vars_botones.append({
            "slug": s,
            "label": _label_corta(etiqueta),
            "activo": s in vars_disponibles,
        })

    hay_med = MedicionAgua.objects.filter(
        cliente_id=cliente_id,
        equipo_id=OuterRef('pk')
    )

    equipos_qs = (
        Equipo.objects
        .filter(cliente_id=cliente_id)
        .annotate(tiene_med=Exists(hay_med))
        .filter(tiene_med=True)
        .select_related('tipo')
        .order_by('tipo__nombre', 'id')
    )

    equipos_nav = []
    for e in equipos_qs:
        codigo = getattr(e, "codigo", None)
        nombre = getattr(e, "nombre", None)
        tipo_obj = getattr(e, "tipo", None) or getattr(e, "tipo_equipo", None)
        tipo = getattr(tipo_obj, "nombre", "Equipo")
        etiqueta = f"{tipo} · {codigo or nombre or f'#{e.id}'}"
        equipos_nav.append({"id": e.id, "label": etiqueta})

    ids_nav = [x["id"] for x in equipos_nav]

    if ids_nav and equipo_id not in ids_nav:
        equipo_id = ids_nav[0]

    if ids_nav:
        idx_actual = ids_nav.index(equipo_id)
        total_equipos = len(ids_nav)
        prev_equipo_id = ids_nav[idx_actual - 1] if idx_actual > 0 else None
        next_equipo_id = ids_nav[idx_actual + 1] if idx_actual < total_equipos - 1 else None
    else:
        idx_actual = 0
        total_equipos = 0
        prev_equipo_id = None
        next_equipo_id = None

    fechas, valores = _serie_desde_medicionagua(cliente_id, equipo_id, variable_slug)
    if not fechas:
        fechas, valores = _serie_desde_analisis_json(cliente_id, equipo_id, variable_slug)

    cliente = get_object_or_404(Clientes, pk=cliente_id)
    equipo = get_object_or_404(Equipo, pk=equipo_id)

    equipo_codigo = getattr(equipo, "codigo", None)
    equipo_nombre = getattr(equipo, "nombre", None)
    equipo_etiqueta = equipo_codigo or equipo_nombre or f"Equipo {equipo_id}"

    tipo_obj = getattr(equipo, "tipo", None) or getattr(equipo, "tipo_equipo", None)
    tipo_nombre = getattr(tipo_obj, "nombre", "—")

    etiqueta_var = LABELS.get(variable_slug, variable_slug.replace("_", " ").upper())

    base_ctx = {
        "cliente_id": cliente_id,
        "equipo_id": equipo_id,
        "variable_slug": variable_slug,
        "vars_botones": vars_botones,
        "vars_todas": slugs_total,
        "titulo_var": etiqueta_var,
        "titulo_cliente": cliente.nombre,
        "titulo_equipo": f"{equipo_etiqueta} ({tipo_nombre})",
        "equipos_nav": equipos_nav,
        "idx_actual": idx_actual,
        "total_equipos": total_equipos,
        "prev_equipo_id": prev_equipo_id,
        "next_equipo_id": next_equipo_id,
    }

    if not fechas and request.GET.get('ajax') != '1':
        return render(request, "DatosGrafica/graficos.html", {
            **base_ctx,
            "titulo": f"{etiqueta_var} — sin datos",
            "graph_json": None,
            "msg": "Aún no hay mediciones para los filtros seleccionados.",
        })

    vmin, vmax = _get_min_max(variable_slug, cliente_id, equipo_id)
    unidad_y = UNIDADES.get(variable_slug, "Valor")

    if fechas:
        x_ini = min(fechas)
        x_fin = max(fechas)
        if x_ini == x_fin:
            x_fin = x_fin + timedelta(days=1)

    px_por_punto = 80
    plot_width = max(900, min(2400, px_por_punto * max(10, len(fechas) or 1)))

    fig = make_subplots(specs=[[{"secondary_y": False}]])

    # ---- Serie principal: MÁS LIMPIA (sin markers cuadrados) ----
    if fechas:
        fig.add_trace(go.Scatter(
            x=fechas,
            y=valores,
            mode="lines",
            name=etiqueta_var,
            line=dict(width=2),
        ))

    # ---- Min / Max ----
    if vmin is not None:
        fig.add_shape(
            type="line", x0=0, x1=1, xref="paper", y0=vmin, y1=vmin,
            line=dict(color="#e74c3c", width=2)
        )
        fig.add_trace(go.Scatter(
            x=[None], y=[None], mode="lines",
            line=dict(color="#e74c3c", width=2),
            name="Min", hoverinfo="skip", showlegend=True
        ))

    if vmax is not None:
        fig.add_shape(
            type="line", x0=0, x1=1, xref="paper", y0=vmax, y1=vmax,
            line=dict(color="#4fc3f7", width=2)
        )
        fig.add_trace(go.Scatter(
            x=[None], y=[None], mode="lines",
            line=dict(color="#4fc3f7", width=2),
            name="Max", hoverinfo="skip", showlegend=True
        ))

    # ---- Banda ----
    if SHOW_BANDA and isinstance(vmin, (int, float)) and isinstance(vmax, (int, float)) and (vmin < vmax):
        fig.add_shape(
            type="rect", x0=0, x1=1, xref="paper", y0=vmin, y1=vmax,
            fillcolor="#4fc3f7", opacity=0.08, line=dict(width=0), layer="below"
        )

    # ---- Outliers ----
    _add_outliers(fig, fechas, valores, vmin, vmax, unidad_y)

    # ---- Layout (leyenda arriba, sin fechas verticales) ----
    titulo_plot = f"{etiqueta_var} — {cliente.nombre} / {equipo_etiqueta} ({tipo_nombre})"
    fig.update_layout(
        title=dict(text=titulo_plot, x=0.5, xanchor="center"),
        margin=dict(l=50, r=30, t=70, b=50),
        xaxis_title=None,
        yaxis_title=unidad_y,
        hovermode="x unified",
        legend=dict(
            orientation="h",
            x=0.5, xanchor="center",
            y=1.05, yanchor="bottom",
            title_text=""
        ),
        autosize=False,
        width=plot_width,
        height=420,
    )

    # ---- Ejes (SIN tickangle -90) ----
    fig.update_xaxes(
        showline=True, linewidth=1, linecolor="black", mirror=True,
        tickangle=0,
        nticks=6,
        automargin=True,
        showgrid=True
    )
    fig.update_yaxes(
        showline=True, linewidth=1, linecolor="black", mirror=True,
        showgrid=True
    )

    # ---- Rango Y con padding ----
    if isinstance(vmin, (int, float)) and isinstance(vmax, (int, float)) and vmin != vmax:
        padding = (vmax - vmin) * 0.2 or 0.5
        fig.update_yaxes(range=[vmin - padding, vmax + padding])

    if request.GET.get('ajax') == '1':
        fig_json = fig.to_plotly_json()
        meta = {
            "y_min": vmin,
            "y_max": vmax,
            "plot_width": plot_width,
            "titulo": etiqueta_var,
            "eje_y": UNIDADES.get(variable_slug, "Valor"),
        }
        return JsonResponse({"fig": fig_json, "meta": meta})

    return render(request, "DatosGrafica/graficos.html", {
        **base_ctx,
        "titulo": titulo_plot,
        "graph_json": fig.to_json(),
        "plot_width": plot_width,
        "y_min": vmin,
        "y_max": vmax,
    })

    return render(request, "DatosGrafica/graficos.html", {
        **base_ctx,
        "titulo": variable_slug,
        "graph_json": fig.to_json(),
    })
