from django.db import models

# Create your models here.
# DatosGrafica/views.py
from IngresoDatos.models import MedicionAgua

def graficos(request, cliente_id, equipo_id, variable_slug):
    # 1) fuente principal
    fechas, valores = _serie_desde_medicionagua(cliente_id, equipo_id, variable_slug)
    # fallbacks...
    if not fechas:
        fechas, valores = _serie_desde_detalle(cliente_id, equipo_id, variable_slug)
    if not fechas:
        fechas, valores = _serie_desde_analisis_json(cliente_id, equipo_id, variable_slug)

    # --- variables disponibles para los botones ---
    vars_disponibles = list(
        MedicionAgua.objects
        .filter(cliente_id=cliente_id, equipo_id=equipo_id)
        .values_list('variable', flat=True)
        .distinct()
        .order_by('variable')
    )

    if not fechas:
        return render(request, "DatosGrafica/graficos.html", {
            "titulo": f"{variable_slug} — sin datos",
            "graph_json": None,
            "msg": "Aún no hay mediciones para los filtros seleccionados.",
            "vars_disponibles": vars_disponibles,
            "cliente_id": cliente_id,
            "equipo_id": equipo_id,
            "variable_slug": variable_slug,
        })

    vmin, vmax = _get_min_max(variable_slug, cliente_id, equipo_id)
    fig = make_subplots(specs=[[{"secondary_y": False}]])
    # ... (añadir traces y layout como ya lo tienes) ...

    return render(request, "DatosGrafica/graficos.html", {
        "titulo": variable_slug,
        "graph_json": fig.to_json(),
        "vars_disponibles": vars_disponibles,
        "cliente_id": cliente_id,
        "equipo_id": equipo_id,
        "variable_slug": variable_slug,
    })
