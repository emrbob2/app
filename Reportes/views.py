# Reportes/views.py
import logging
from datetime import datetime, timedelta
import json
import io
import base64

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.mail import EmailMessage, send_mail
from django.core.paginator import Paginator
from django.db.models import Q, Max
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.utils import timezone
from django.utils.text import slugify

from weasyprint import HTML
from weasyprint.urls import default_url_fetcher
from django.contrib.staticfiles import finders

from IngresoDatos.models import Observacion, MedicionAgua
from InfoClientes.models import (
    Clientes,
    Equipo,
    Contacto,
    VARIABLES_AGUA_CHOICES,
)

try:
    from InfoClientes.models import ContactoInterno  # type: ignore
except ImportError:
    ContactoInterno = None

try:
    from InfoClientes.models import TipoEquipoVariable  # type: ignore
except ImportError:
    TipoEquipoVariable = None

from ProyectoWebApp.views import _clientes_list_context

logger = logging.getLogger(__name__)

# matplotlib (para generar PNG en PDF)
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def _get_logo_datauri():
    """
    Devuelve el logo como data:image/...;base64,... para que WeasyPrint lo muestre SIEMPRE.
    Usa django staticfiles finders para ubicar el archivo real.
    """
    try:
        rel = "ProyectoWebApp/vendor/img/logo1.png"
        abs_path = finders.find(rel)
        if not abs_path:
            logger.warning("LOGO no encontrado via finders: %s", rel)
            return None

        with open(abs_path, "rb") as f:
            b64 = base64.b64encode(f.read()).decode("ascii")

        return f"data:image/png;base64,{b64}"
    except Exception as e:
        logger.exception("Error generando LOGO_DATAURI: %s", e)
        return None


# ==========================================================
# HELPERS (FECHA / FORMATOS)
# ==========================================================

def _parse_fecha_visita(request):
    fecha_str = request.GET.get("fecha_visita") or request.POST.get("fecha_visita")
    if not fecha_str:
        return None
    try:
        return datetime.strptime(fecha_str, "%Y-%m-%d").date()
    except ValueError:
        return None


def _fmt_rango(minv, maxv):
    if minv is None and maxv is None:
        return "—"
    a = str(minv) if minv is not None else "—"
    b = str(maxv) if maxv is not None else "—"
    return f"{a} - {b}"


def _parse_date_yyyy_mm_dd(s):
    if not s:
        return None
    try:
        return datetime.strptime(s, "%Y-%m-%d").date()
    except Exception:
        return None


def _filter_by_fecha_visita_local(qs, fecha_visita):
    """
    ✅ Filtro robusto por día (LOCAL) para evitar que created_at__date
    te "pierda" registros por desfase UTC / zona horaria.
    """
    if not fecha_visita:
        return qs

    tz = timezone.get_current_timezone()
    start = timezone.make_aware(datetime.combine(fecha_visita, datetime.min.time()), tz)
    end = start + timedelta(days=1)
    return qs.filter(created_at__gte=start, created_at__lt=end)


def _chunk_list(items, size):
    """✅ Parte una lista en trozos (chunks) de 'size'."""
    items = list(items or [])
    if size <= 0:
        return [items]
    return [items[i:i + size] for i in range(0, len(items), size)]


# ==========================================================
# COLUMNAS POR MUESTRA (SIN DUPLICADOS)
# ==========================================================

def _build_muestras_cols(equipos, fecha_visita=None):
    equipos = list(equipos)
    if not equipos:
        return []

    equipo_ids = [e.id for e in equipos]

    qs = (
        MedicionAgua.objects
        .filter(equipo_id__in=equipo_ids)
        .select_related("equipo__tipo", "tipo_muestra")
    )
    qs = _filter_by_fecha_visita_local(qs, fecha_visita)

    lotes = (
        qs.values(
            "equipo_id",
            "equipo__nombre",
            "equipo__tipo__nombre",
            "tipo_muestra_id",
            "tipo_muestra__nombre",
        )
        .annotate(last_created=Max("created_at"))
        .order_by("equipo__nombre", "tipo_muestra__nombre")
    )

    cols = []
    for r in lotes:
        key = f"e{r['equipo_id']}-m{r['tipo_muestra_id'] or 0}"
        cols.append({
            "key": key,
            "equipo_id": r["equipo_id"],
            "equipo_nombre": r["equipo__nombre"] or "—",
            "tipo_equipo": r["equipo__tipo__nombre"] or "—",
            "tipo_muestra_id": r["tipo_muestra_id"],
            "muestra_nombre": r["tipo_muestra__nombre"] or "—",
            "last_created": r["last_created"],
        })
    return cols


def _build_valores_por_muestra(muestras_cols, fecha_visita=None):
    if not muestras_cols:
        return {}

    equipo_ids = sorted({c["equipo_id"] for c in muestras_cols})

    qs = (
        MedicionAgua.objects
        .filter(equipo_id__in=equipo_ids)
        .select_related("tipo_muestra")
    )
    qs = _filter_by_fecha_visita_local(qs, fecha_visita)

    idx = {(c["equipo_id"], c["tipo_muestra_id"]): c["key"] for c in muestras_cols}
    out = {c["key"]: {} for c in muestras_cols}

    qs = qs.order_by("equipo_id", "tipo_muestra_id", "variable", "-created_at", "-id")

    seen = set()
    for m in qs:
        k = idx.get((m.equipo_id, getattr(m.tipo_muestra, "id", None)))
        if not k:
            continue

        sk = (k, m.variable)
        if sk in seen:
            continue
        seen.add(sk)

        out[k][m.variable] = m.valor

    return out


def _build_seccion1_rows_por_muestras(equipos, muestras_cols, fecha_visita=None):
    rangos = _build_rangos_por_equipo(equipos)
    valores = _build_valores_por_muestra(muestras_cols, fecha_visita=fecha_visita)

    rows = []
    for var_code, label in VARIABLES_AGUA_CHOICES:
        cells = {}
        for col in muestras_cols:
            eid = col["equipo_id"]
            v = valores.get(col["key"], {}).get(var_code)
            cells[col["key"]] = {
                "valor": "—" if v is None else str(v),
                "rango": rangos.get(eid, {}).get(var_code, "—"),
            }
        rows.append({"label": label, "cells": cells})
    return rows


# ==========================================================
# DEBUG (OPCIONAL ?debug=1)
# ==========================================================

def _debug_tipo_equipo_variable(request, equipos):
    if request.GET.get("debug") != "1":
        return

    if not TipoEquipoVariable:
        logger.warning("===== DEBUG TIPO EQUIPO VARIABLE =====")
        logger.warning("TipoEquipoVariable NO existe (saltando debug rangos)")
        logger.warning("===== FIN DEBUG =====")
        return

    tipo_ids = [e.tipo_id for e in equipos if e.tipo_id]
    logger.warning("===== DEBUG TIPO EQUIPO VARIABLE =====")
    logger.warning("tipo_ids=%s", tipo_ids)

    qs = TipoEquipoVariable.objects.filter(tipo_equipo_id__in=tipo_ids, activo=True)
    for v in qs:
        logger.warning("tipo=%s variable=%s min=%s max=%s", v.tipo_equipo_id, v.variable, v.min_val, v.max_val)
    logger.warning("===== FIN DEBUG =====")


def _debug_valores(request, equipos, fecha_visita=None, muestra_ids_por_equipo=None):
    if request.GET.get("debug") != "1":
        return
    valores = _build_valores_por_equipo(
        equipos,
        fecha_visita=fecha_visita,
        muestra_ids_por_equipo=muestra_ids_por_equipo,
    )
    logger.warning("===== DEBUG VALORES INGRESADOS =====")
    logger.warning("fecha_visita=%s", fecha_visita)
    logger.warning("muestra_ids_por_equipo=%s", muestra_ids_por_equipo)
    logger.warning("valores=%s", valores)
    logger.warning("===== FIN DEBUG =====")


# ==========================================================
# MUESTRA POR EQUIPO
# ==========================================================

def _build_muestra_info_por_equipo(equipos, fecha_visita=None):
    equipos = list(equipos)
    out = {e.id: {"id": None, "nombre": None} for e in equipos}
    equipo_ids = [e.id for e in equipos]

    qs = (
        MedicionAgua.objects
        .filter(equipo_id__in=equipo_ids)
        .select_related("tipo_muestra")
    )
    qs = _filter_by_fecha_visita_local(qs, fecha_visita)

    qs = qs.order_by("equipo_id", "-created_at", "-id")

    seen = set()
    for m in qs:
        if m.equipo_id in seen:
            continue
        seen.add(m.equipo_id)
        out[m.equipo_id] = {
            "id": getattr(m.tipo_muestra, "id", None),
            "nombre": getattr(m.tipo_muestra, "nombre", None),
        }

    return out


def _build_muestra_por_equipo(equipos, fecha_visita=None):
    info = _build_muestra_info_por_equipo(equipos, fecha_visita=fecha_visita)
    return {eid: (v.get("nombre") or "—") for eid, v in info.items()}


# ==========================================================
# SECCIÓN 1: RANGOS + VALORES
# ==========================================================

def _build_rangos_por_equipo(equipos):
    equipos = list(equipos)
    rangos = {e.id: {} for e in equipos}

    if not TipoEquipoVariable:
        return rangos

    tipo_ids = sorted({e.tipo_id for e in equipos if e.tipo_id})
    if not tipo_ids:
        return rangos

    qs = (
        TipoEquipoVariable.objects
        .filter(tipo_equipo_id__in=tipo_ids, activo=True)
        .values("tipo_equipo_id", "variable", "min_val", "max_val")
        .order_by("tipo_equipo_id", "variable")
    )

    por_tipo = {}
    for row in qs:
        t = row["tipo_equipo_id"]
        var = row["variable"]
        por_tipo.setdefault(t, {})
        por_tipo[t][var] = _fmt_rango(row["min_val"], row["max_val"])

    for e in equipos:
        if e.tipo_id and e.tipo_id in por_tipo:
            rangos[e.id] = por_tipo[e.tipo_id]

    return rangos


def _build_valores_por_equipo(equipos, fecha_visita=None, muestra_ids_por_equipo=None):
    equipos = list(equipos)
    valores = {e.id: {} for e in equipos}
    equipo_ids = [e.id for e in equipos]

    qs = (
        MedicionAgua.objects
        .filter(equipo_id__in=equipo_ids)
        .select_related("tipo_muestra")
    )
    qs = _filter_by_fecha_visita_local(qs, fecha_visita)

    qs = qs.order_by("equipo_id", "variable", "-created_at", "-id")

    vistos = set()
    for m in qs:
        if muestra_ids_por_equipo is not None:
            mid = muestra_ids_por_equipo.get(m.equipo_id)
            if not mid or getattr(m.tipo_muestra, "id", None) != mid:
                continue

        key = (m.equipo_id, m.variable)
        if key in vistos:
            continue
        vistos.add(key)

        valores[m.equipo_id][m.variable] = {
            "valor": m.valor,
            "tipo_muestra_id": getattr(m.tipo_muestra, "id", None),
            "tipo_muestra_nombre": getattr(m.tipo_muestra, "nombre", None),
        }

    return valores


def _build_seccion1_rows(equipos, fecha_visita=None, muestra_ids_por_equipo=None):
    rangos = _build_rangos_por_equipo(equipos)
    valores = _build_valores_por_equipo(
        equipos,
        fecha_visita=fecha_visita,
        muestra_ids_por_equipo=muestra_ids_por_equipo,
    )

    rows = []
    equipos_4 = list(equipos)[:4]

    for value, label in VARIABLES_AGUA_CHOICES:
        cells = []
        for e in equipos_4:
            obj = valores.get(e.id, {}).get(value)
            val = None if not obj else obj.get("valor")
            cells.append({
                "valor": "—" if val is None else str(val),
                "rango": rangos.get(e.id, {}).get(value, "—"),
            })
        rows.append({"label": label, "cells": cells})

    return rows


# ==========================================================
# SECCIÓN 2: ALERTAS  (base)
# ==========================================================

def _build_rangos_raw_por_equipo(equipos):
    equipos = list(equipos)
    rangos = {e.id: {} for e in equipos}

    if not TipoEquipoVariable:
        return rangos

    tipo_ids = sorted({e.tipo_id for e in equipos if e.tipo_id})
    if not tipo_ids:
        return rangos

    qs = (
        TipoEquipoVariable.objects
        .filter(tipo_equipo_id__in=tipo_ids, activo=True)
        .values("tipo_equipo_id", "variable", "min_val", "max_val")
        .order_by("tipo_equipo_id", "variable")
    )

    por_tipo = {}
    for row in qs:
        por_tipo.setdefault(row["tipo_equipo_id"], {})
        por_tipo[row["tipo_equipo_id"]][row["variable"]] = {
            "min": row["min_val"],
            "max": row["max_val"],
        }

    for e in equipos:
        if e.tipo_id and e.tipo_id in por_tipo:
            rangos[e.id] = por_tipo[e.tipo_id]

    return rangos


def _build_alertas(cliente, equipos, fecha_visita=None):
    equipos = list(equipos)
    rangos = _build_rangos_raw_por_equipo(equipos)

    muestra_info = _build_muestra_info_por_equipo(equipos, fecha_visita=fecha_visita)
    muestra_ids = {eid: (info.get("id") if info else None) for eid, info in muestra_info.items()}

    valores = _build_valores_por_equipo(
        equipos,
        fecha_visita=fecha_visita,
        muestra_ids_por_equipo=muestra_ids,
    )

    cfg_prev = (cliente.reportes_cfg or {}).get("seccion2_alertas") or []
    prev_by_key = {a.get("key"): a for a in cfg_prev if a.get("key")}

    label_map = dict(VARIABLES_AGUA_CHOICES)

    alertas = []
    for e in equipos:
        vals_e = valores.get(e.id, {})
        rang_e = rangos.get(e.id, {})

        for var_code, obj in vals_e.items():
            if not isinstance(obj, dict):
                continue

            val = obj.get("valor")
            muestra_nombre = obj.get("tipo_muestra_nombre") or "—"

            r = rang_e.get(var_code, {})
            minv = r.get("min")
            maxv = r.get("max")

            if minv is None and maxv is None:
                continue

            try:
                vnum = float(val)
            except Exception:
                continue

            out = False
            if minv is not None and vnum < float(minv):
                out = True
            if maxv is not None and vnum > float(maxv):
                out = True
            if not out:
                continue

            key = f"e{e.id}-{var_code}"
            prev = prev_by_key.get(key, {})

            alertas.append({
                "key": key,
                "equipo_id": e.id,
                "equipo_nombre": getattr(e, "nombre", str(e.id)),
                "muestra": muestra_nombre,
                "variable": var_code,
                "param_label": label_map.get(var_code, var_code),
                "valor": vnum,
                "min": minv,
                "max": maxv,
                "reportar": bool(prev.get("reportar", True)),
                "obs": prev.get("obs", ""),
            })

    alertas.sort(key=lambda x: (x["equipo_nombre"], x["variable"]))
    return alertas


def _save_alertas_post_to_cfg(cliente, request):
    keys = request.POST.getlist("alerta_key[]") or request.POST.getlist("alerta_key")
    if not keys:
        return

    reportar_keys = set(
        request.POST.getlist("reportar_alerta[]") or request.POST.getlist("reportar_alerta")
    )

    def _to_int(x):
        try:
            return int(x)
        except Exception:
            return None

    def _to_float(x):
        try:
            return float(x)
        except Exception:
            return None

    alertas_cfg = []
    for key in keys:
        if not key:
            continue

        equipo_id = request.POST.get(f"alerta_equipo_id_{key}", "")
        variable = request.POST.get(f"alerta_variable_{key}", "")
        valor = request.POST.get(f"alerta_valor_{key}", "")
        minv = request.POST.get(f"alerta_min_{key}", "")
        maxv = request.POST.get(f"alerta_max_{key}", "")
        obs = request.POST.get(f"obs_alerta[{key}]", "")

        alertas_cfg.append({
            "key": key,
            "equipo_id": _to_int(equipo_id),
            "variable": variable,
            "valor": _to_float(valor),
            "min": _to_float(minv),
            "max": _to_float(maxv),
            "reportar": key in reportar_keys,
            "obs": obs or "",
        })

    cfg = cliente.reportes_cfg or {}
    cfg["seccion2_alertas"] = alertas_cfg
    cliente.reportes_cfg = cfg


# ==========================================================
# API GRÁFICOS (lo usa tu JS Plotly en vista normal)
# ==========================================================

@login_required
def api_grafico_variable(request):
    try:
        equipo_id = int(request.GET.get("equipo_id") or "0")
    except Exception:
        equipo_id = 0

    var_code = (request.GET.get("var") or "").strip()
    fi = _parse_date_yyyy_mm_dd(request.GET.get("fi") or "")
    ff = _parse_date_yyyy_mm_dd(request.GET.get("ff") or "")

    if not equipo_id or not var_code:
        return JsonResponse({"ok": False, "error": "Faltan parámetros (equipo_id, var)."}, status=400)

    equipo = get_object_or_404(Equipo.objects.select_related("tipo", "cliente"), pk=equipo_id)

    muestra_id = request.GET.get("muestra_id")
    try:
        muestra_id = int(muestra_id) if muestra_id else None
    except Exception:
        muestra_id = None

    if muestra_id is None:
        last = (
            MedicionAgua.objects
            .filter(equipo_id=equipo_id)
            .select_related("tipo_muestra")
            .order_by("-created_at", "-id")
            .first()
        )
        muestra_id = getattr(getattr(last, "tipo_muestra", None), "id", None)

    qs = MedicionAgua.objects.filter(equipo_id=equipo_id, variable=var_code).select_related("tipo_muestra")

    if muestra_id:
        qs = qs.filter(tipo_muestra_id=muestra_id)

    if fi:
        qs = qs.filter(created_at__date__gte=fi)
    if ff:
        qs = qs.filter(created_at__date__lte=ff)

    qs = qs.order_by("created_at", "id")

    labels = []
    values = []
    for m in qs:
        labels.append(m.created_at.date().isoformat())
        try:
            values.append(float(m.valor))
        except Exception:
            values.append(None)

    minv = None
    maxv = None
    if TipoEquipoVariable and equipo.tipo_id:
        row = (
            TipoEquipoVariable.objects
            .filter(tipo_equipo_id=equipo.tipo_id, variable=var_code, activo=True)
            .values("min_val", "max_val")
            .first()
        )
        if row:
            minv = row.get("min_val")
            maxv = row.get("max_val")

    return JsonResponse({
        "ok": True,
        "equipo_id": equipo_id,
        "equipo_nombre": equipo.nombre,
        "equipo_tipo": getattr(getattr(equipo, "tipo", None), "nombre", None),
        "var": var_code,
        "muestra_id": muestra_id,
        "labels": labels,
        "values": values,
        "min": minv,
        "max": maxv,
    })


# ==========================================================
# PDF: generar gráficos como PNG (WeasyPrint NO corre JS)
# ==========================================================

def _get_minmax_equipo_var(equipo, var_code):
    if not TipoEquipoVariable or not getattr(equipo, "tipo_id", None):
        return None, None
    row = (
        TipoEquipoVariable.objects
        .filter(tipo_equipo_id=equipo.tipo_id, variable=var_code, activo=True)
        .values("min_val", "max_val")
        .first()
    )
    if not row:
        return None, None
    return row.get("min_val"), row.get("max_val")



def _plot_to_datauri_png(xs, ys, title="", vmin=None, vmax=None):

    COLOR_SERIE = "#1b7f2a"
    COLOR_MIN   = "#d62828"
    COLOR_MAX   = "#21b6c7"

    fig = plt.figure(figsize=(7.6, 2.9), dpi=160)
    ax = fig.add_subplot(111)

    hasMin = vmin is not None
    hasMax = vmax is not None

    # Banda min-max
    if hasMin and hasMax:
        try:
            ax.axhspan(float(vmin), float(vmax), alpha=0.08, zorder=0)
        except Exception:
            pass

    # Serie principal
    serie_label = (title.split("—")[-1].strip() or "Valores")
    ax.plot(
        xs, ys,
        linewidth=2,
        marker="s",
        markersize=4,
        color=COLOR_SERIE,
        label=serie_label,
        zorder=3,
    )

    # MIN
    if hasMin:
        y_min = [float(vmin)] * len(xs)
        ax.plot(
            xs, y_min,
            linestyle=":",
            marker="o",
            markersize=5,
            linewidth=2,
            color=COLOR_MIN,
            label="Valor mínimo",
            zorder=2,
        )

    # MAX
    if hasMax:
        y_max = [float(vmax)] * len(xs)
        ax.plot(
            xs, y_max,
            linestyle=":",
            marker="^",
            markersize=6,
            linewidth=2,
            color=COLOR_MAX,
            label="Valor máximo",
            zorder=2,
        )

    # Grid
    ax.grid(True, linewidth=0.6, alpha=0.35)

    # 🔹 quitar spines para evitar doble borde
    for spine in ax.spines.values():
        spine.set_visible(False)

    # 🔹 dibujar marco negro real
    from matplotlib.patches import Rectangle
    rect = Rectangle(
        (0, 0),
        1,
        1,
        transform=ax.transAxes,
        fill=False,
        linewidth=1.2,
        edgecolor="black",
        zorder=10,
        clip_on=False,
    )
    ax.add_patch(rect)

    ax.set_xlabel("Fecha", fontsize=9)
    ax.tick_params(axis="x", labelrotation=90, labelsize=7)
    ax.tick_params(axis="y", labelsize=8)

    # Leyenda
    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, 1.18),
        ncol=3,
        fontsize=7,
        frameon=True,
    )

    fig.tight_layout(rect=[0, 0, 1, 0.90])

    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    plt.close(fig)

    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{b64}"



def _build_graficos_seccion3_pdf(equipos, variables_por_equipo, muestra_ids_por_equipo, fecha_ini, fecha_fin):
    fi = _parse_date_yyyy_mm_dd(fecha_ini or "")
    ff = _parse_date_yyyy_mm_dd(fecha_fin or "")

    label_map = dict(VARIABLES_AGUA_CHOICES)
    out = []

    for e in equipos:
        vars_list = variables_por_equipo.get(e.id) or []
        for it in vars_list:
            var_code = it.get("code")
            var_label = it.get("label") or label_map.get(var_code, var_code)

            if not var_code:
                continue

            qs = MedicionAgua.objects.filter(equipo_id=e.id, variable=var_code).order_by("created_at", "id")

            mid = (muestra_ids_por_equipo or {}).get(e.id)
            if mid:
                qs = qs.filter(tipo_muestra_id=mid)

            if fi:
                qs = qs.filter(created_at__date__gte=fi)
            if ff:
                qs = qs.filter(created_at__date__lte=ff)

            xs, ys = [], []
            for m in qs:
                try:
                    v = float(m.valor)
                except Exception:
                    continue
                xs.append(m.created_at.date().isoformat())
                ys.append(v)

            if not xs:
                out.append({
                    "equipo_id": e.id,
                    "equipo_nombre": getattr(e, "nombre", str(e.id)),
                    "var": var_code,
                    "label": var_label,
                    "datauri": None,
                    "msg": "Sin datos para el rango.",
                })
                continue

            vmin, vmax = _get_minmax_equipo_var(e, var_code)
            titulo = f"{getattr(e, 'nombre', f'Equipo {e.id}')} — {var_label}"

            datauri = _plot_to_datauri_png(xs, ys, title=titulo, vmin=vmin, vmax=vmax)

            out.append({
                "equipo_id": e.id,
                "equipo_nombre": getattr(e, "nombre", str(e.id)),
                "var": var_code,
                "label": var_label,
                "datauri": datauri,
                "msg": None,
            })

    return out


# ==========================================================
# VISTAS PRINCIPALES
# ==========================================================

@login_required
def lista_clientes(request):
    term = (request.GET.get("q") or "").strip()

    qs = Clientes.objects.select_related(
        "provincia", "zona", "tipo_cliente", "sector_industrial"
    ).all().order_by("-id")

    if term:
        qs = qs.filter(
            Q(nombre__icontains=term)
            | Q(ruc__icontains=term)
            | Q(ciudad__icontains=term)
            | Q(direccion__icontains=term)
            | Q(provincia__nombre__icontains=term)
            | Q(zona__nombre__icontains=term)
            | Q(tipo_cliente__nombre__icontains=term)
            | Q(sector_industrial__nombre__icontains=term)
        ).distinct()

    paginator = Paginator(qs, 10)
    page_obj = paginator.get_page(request.GET.get("page"))

    ctx = _clientes_list_context(request)
    ctx.update({"q": term, "page_obj": page_obj, "clientes": page_obj})
    return render(request, "Reportes/reportes_lista_clientes.html", ctx)


@login_required
def reporte_cliente(request, cliente_id):
    cliente = get_object_or_404(Clientes, pk=cliente_id)

    equipos_all = (
        Equipo.objects
        .filter(cliente=cliente)
        .select_related("tipo")
        .order_by("tipo__nombre", "nombre")
    )

    fecha_visita = _parse_fecha_visita(request)

    cfg3 = (cliente.reportes_cfg or {}).get("seccion3", {})
    equipos_ids = cfg3.get("equipos") or []
    vars_cfg = cfg3.get("vars_por_equipo") or {}
    fecha_ini = cfg3.get("fecha_ini") or ""
    fecha_fin = cfg3.get("fecha_fin") or ""

    # Sección 3 respeta la selección
    equipos_s3 = equipos_all
    if equipos_ids:
        equipos_s3 = equipos_all.filter(id__in=equipos_ids)

    # ✅ Sección 1 (LAB): equipos con mediciones ese día (si hay fecha)
    equipos_lab = equipos_all
    if fecha_visita:
        qs_med = MedicionAgua.objects.filter(equipo__cliente=cliente)
        qs_med = _filter_by_fecha_visita_local(qs_med, fecha_visita)
        lab_ids = list(qs_med.values_list("equipo_id", flat=True).distinct())
        if lab_ids:
            equipos_lab = equipos_all.filter(id__in=lab_ids)

    muestra_info = _build_muestra_info_por_equipo(equipos_lab, fecha_visita=fecha_visita)
    muestra_ids = {eid: (info.get("id") if info else None) for eid, info in muestra_info.items()}
    muestra_por_equipo = {eid: (info.get("nombre") or "—") for eid, info in muestra_info.items()}

    seccion1_rows = _build_seccion1_rows(
        equipos_lab,
        fecha_visita=fecha_visita,
        muestra_ids_por_equipo=muestra_ids,
    )

    # ✅ MUESTRAS: construir columnas y partir en grupos de 4 (1 tabla por hoja)
    muestras_cols = _build_muestras_cols(equipos_lab, fecha_visita=fecha_visita)
    seccion1_rows_muestras = _build_seccion1_rows_por_muestras(
        equipos_lab, muestras_cols, fecha_visita=fecha_visita
    )
    muestras_grupos = _chunk_list(muestras_cols, 4)
    muestras_grupos_ctx = [{"cols": g, "colspan": 1 + (len(g) * 2)} for g in muestras_grupos]

    _debug_tipo_equipo_variable(request, equipos_lab)
    _debug_valores(request, equipos_lab, fecha_visita=fecha_visita, muestra_ids_por_equipo=muestra_ids)

    observaciones = (
        Observacion.objects.filter(cliente=cliente)
        .select_related("created_by", "equipo", "tipo_muestra", "tipo_equipo")
        .order_by("-created_at")
    )

    label_map = dict(VARIABLES_AGUA_CHOICES)
    variables_por_equipo = {}
    for e in equipos_s3:
        codes = vars_cfg.get(str(e.id), []) or []
        variables_por_equipo[e.id] = [{"code": c, "label": label_map.get(c, c)} for c in codes]

    context = {
        "cliente": cliente,

        # Sección 3 usa esto
        "equipos": equipos_s3,

        # Sección 1
        "muestra_por_equipo": muestra_por_equipo,
        "muestra_id_por_equipo": muestra_ids,
        "seccion1_rows": seccion1_rows,

        # ✅ NUEVO: grupos de 4 para el template
        "muestras_grupos": muestras_grupos_ctx,

        # ✅ Mantengo tus variables viejas (no rompe tu template si aún las usa en otro lado)
        "muestras_cols": muestras_cols,
        "seccion1_rows_muestras": seccion1_rows_muestras,
        "muestras_colspan": 1 + (len(muestras_cols) * 2),

        "variables_agua": VARIABLES_AGUA_CHOICES,
        "observaciones": observaciones,

        "AS_PDF": False,
        "LOGO_DATAURI": _get_logo_datauri(),
        "generado_el": timezone.now(),
        "generado_por": (request.user.get_full_name() or request.user.username),
        "fecha_visita": fecha_visita,
        "atencion": "",

        "variables_por_equipo": variables_por_equipo,
        "fecha_ini": fecha_ini,
        "fecha_fin": fecha_fin,

        "graficos_seccion3": [],
    }
    return render(request, "Reportes/reporte_cliente.html", context)


def _weasy_static_url_fetcher(url):
    if "/static/" in url:
        rel = url.split("/static/", 1)[1]
        abs_path = finders.find(rel)
        if abs_path:
            return default_url_fetcher("file://" + abs_path)
    return default_url_fetcher(url)


@login_required
def reporte_cliente_pdf(request, cliente_id):
    cliente = get_object_or_404(Clientes, pk=cliente_id)

    equipos_all = (
        Equipo.objects
        .filter(cliente=cliente)
        .select_related("tipo")
        .order_by("tipo__nombre", "nombre")
    )

    fecha_visita = _parse_fecha_visita(request)

    cfg3 = (cliente.reportes_cfg or {}).get("seccion3", {})
    equipos_ids = cfg3.get("equipos") or []
    vars_cfg = cfg3.get("vars_por_equipo") or {}
    fecha_ini = cfg3.get("fecha_ini") or ""
    fecha_fin = cfg3.get("fecha_fin") or ""

    # Sección 3 respeta la selección
    equipos_s3 = equipos_all
    if equipos_ids:
        equipos_s3 = equipos_all.filter(id__in=equipos_ids)

    # ✅ Sección 1 (LAB): equipos con mediciones ese día (si hay fecha)
    equipos_lab = equipos_all
    if fecha_visita:
        qs_med = MedicionAgua.objects.filter(equipo__cliente=cliente)
        qs_med = _filter_by_fecha_visita_local(qs_med, fecha_visita)
        lab_ids = list(qs_med.values_list("equipo_id", flat=True).distinct())
        if lab_ids:
            equipos_lab = equipos_all.filter(id__in=lab_ids)

    muestra_info = _build_muestra_info_por_equipo(equipos_lab, fecha_visita=fecha_visita)
    muestra_ids = {eid: (info.get("id") if info else None) for eid, info in muestra_info.items()}
    muestra_por_equipo = {eid: (info.get("nombre") or "—") for eid, info in muestra_info.items()}

    seccion1_rows = _build_seccion1_rows(
        equipos_lab,
        fecha_visita=fecha_visita,
        muestra_ids_por_equipo=muestra_ids,
    )

    # ✅ MUESTRAS: construir columnas y partir en grupos de 4 (1 tabla por hoja)
    muestras_cols = _build_muestras_cols(equipos_lab, fecha_visita=fecha_visita)
    seccion1_rows_muestras = _build_seccion1_rows_por_muestras(
        equipos_lab, muestras_cols, fecha_visita=fecha_visita
    )
    muestras_grupos = _chunk_list(muestras_cols, 4)
    muestras_grupos_ctx = [{"cols": g, "colspan": 1 + (len(g) * 2)} for g in muestras_grupos]

    observaciones = (
        Observacion.objects.filter(cliente=cliente)
        .select_related("created_by", "equipo", "tipo_muestra", "tipo_equipo")
        .order_by("-created_at")
    )

    label_map = dict(VARIABLES_AGUA_CHOICES)
    variables_por_equipo = {}
    for e in equipos_s3:
        codes = vars_cfg.get(str(e.id), []) or []
        variables_por_equipo[e.id] = [{"code": c, "label": label_map.get(c, c)} for c in codes]

    graficos_seccion3 = _build_graficos_seccion3_pdf(
        equipos=equipos_s3,
        variables_por_equipo=variables_por_equipo,
        muestra_ids_por_equipo=muestra_ids,
        fecha_ini=fecha_ini,
        fecha_fin=fecha_fin,
    )

    context = {
        "cliente": cliente,

        # Sección 3
        "equipos": equipos_s3,

        # Sección 1
        "muestra_por_equipo": muestra_por_equipo,
        "muestra_id_por_equipo": muestra_ids,
        "seccion1_rows": seccion1_rows,

        # ✅ NUEVO: grupos de 4 para el template
        "muestras_grupos": muestras_grupos_ctx,

        # ✅ Mantengo compatibilidad
        "muestras_cols": muestras_cols,
        "seccion1_rows_muestras": seccion1_rows_muestras,
        "muestras_colspan": 1 + (len(muestras_cols) * 2),

        "variables_agua": VARIABLES_AGUA_CHOICES,
        "observaciones": observaciones,

        "AS_PDF": True,
        "generado_el": timezone.now(),
        "generado_por": (request.user.get_full_name() or request.user.username),
        "fecha_visita": fecha_visita,
        "atencion": "",
        "LOGO_DATAURI": _get_logo_datauri(),

        "variables_por_equipo": variables_por_equipo,
        "fecha_ini": fecha_ini,
        "fecha_fin": fecha_fin,

        "graficos_seccion3": graficos_seccion3,
    }

    html_string = render_to_string("Reportes/reporte_cliente.html", context)

    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = f'inline; filename="reporte-{cliente.id}.pdf"'

    base_url = request.build_absolute_uri("/")
    HTML(string=html_string, base_url=base_url, url_fetcher=_weasy_static_url_fetcher).write_pdf(response)
    return response


def _get_contactos_cliente(cliente):
    contactos = []
    if hasattr(cliente, "contactos"):
        for c in cliente.contactos.all():
            if c.email:
                contactos.append({"id": c.id, "nombre": c.nombre, "email": c.email})
    return contactos


@login_required
def configuracion_cliente(request, cliente_id):
    cliente = get_object_or_404(Clientes, pk=cliente_id)

    equipos = (
        Equipo.objects
        .filter(cliente=cliente)
        .select_related("tipo")
        .order_by("tipo__nombre", "nombre")
    )

    contactos_cliente = _get_contactos_cliente(cliente)

    if ContactoInterno:
        contactos_internos = list(
            ContactoInterno.objects
            .filter(activo=True)
            .order_by("nombre")
            .values("nombre", "email")
        )
    else:
        contactos_internos = []

    def _save_cfg_seccion3():
        cfg = cliente.reportes_cfg or {}
        prev = (cfg.get("seccion3") or {})

        equipos_sel = request.POST.getlist("equipos_sel")
        raw = request.POST.get("vars_por_equipo", None)

        if (
            not equipos_sel
            and raw is None
            and ("fecha_ini" not in request.POST)
            and ("fecha_fin" not in request.POST)
        ):
            return prev.get("equipos") or []

        fi = request.POST.get("fecha_ini", prev.get("fecha_ini", "")) or ""
        ff = request.POST.get("fecha_fin", prev.get("fecha_fin", "")) or ""

        if equipos_sel:
            equipos_ids = [int(x) for x in equipos_sel if str(x).isdigit()]
        else:
            equipos_ids = prev.get("equipos") or []

        if raw is None:
            vars_por_equipo = prev.get("vars_por_equipo") or {}
        else:
            try:
                vars_por_equipo = json.loads(raw) if raw else {}
            except Exception:
                vars_por_equipo = prev.get("vars_por_equipo") or {}

        valid = set(dict(VARIABLES_AGUA_CHOICES).keys())

        vars_norm = {}
        for eid in equipos_ids:
            codes = vars_por_equipo.get(str(eid)) or vars_por_equipo.get(eid) or []
            codes = [c for c in codes if c in valid]
            vars_norm[str(eid)] = codes

        cfg["seccion3"] = {
            "fecha_ini": fi,
            "fecha_fin": ff,
            "equipos": equipos_ids,
            "vars_por_equipo": vars_norm,
        }
        cliente.reportes_cfg = cfg
        return equipos_ids

    if request.method == "POST":
        accion = (request.POST.get("accion") or "guardar_y_ver").strip()
        fecha_visita_str = request.POST.get("fecha_visita", "")

        _save_alertas_post_to_cfg(cliente, request)

        if accion in ("guardar_y_ver", "guardar_graficos", "enviar_email"):
            _save_cfg_seccion3()

        if accion == "guardar_y_ver":
            cliente.config_ok = True
            cliente.save(update_fields=["reportes_cfg", "config_ok"])

            url = redirect("Reportes:reporte_cliente", cliente_id=cliente.id).url
            if fecha_visita_str:
                url += f"?fecha_visita={fecha_visita_str}"
            return redirect(url)

        if accion == "guardar_graficos":
            cliente.save(update_fields=["reportes_cfg"])
            messages.success(request, "Configuración de gráficos guardada.")
            return redirect("Reportes:configuracion_cliente", cliente_id=cliente.id)

        if accion == "enviar_email":
            ids_clientes = request.POST.getlist("notificar_clientes[]") or request.POST.getlist("notificar_clientes")

            correos_clientes = list(
                Contacto.objects.filter(id__in=ids_clientes)
                .exclude(email__isnull=True)
                .exclude(email__exact="")
                .values_list("email", flat=True)
            )

            correos_internos = request.POST.getlist("notificar_internos[]")
            lista_correos = correos_clientes + correos_internos

            if not lista_correos:
                messages.warning(request, "No seleccionaste ningún correo.")
                url = redirect("Reportes:configuracion_cliente", cliente_id=cliente.id).url
                if fecha_visita_str:
                    url += f"?fecha_visita={fecha_visita_str}"
                return redirect(url)

            cliente.save(update_fields=["reportes_cfg"])

            pdf_response = reporte_cliente_pdf(request, cliente.id)
            pdf_bytes = pdf_response.content

            subject = f"Reporte de Agua - {cliente.nombre}"
            body = f"Adjunto encontrarás el reporte en PDF del cliente {cliente.nombre}."

            email = EmailMessage(
                subject=subject,
                body=body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=lista_correos,
            )

            filename = f"reporte-{slugify(cliente.nombre)}.pdf"
            email.attach(filename, pdf_bytes, "application/pdf")
            email.send(fail_silently=False)

            messages.success(request, f"PDF enviado correctamente a {len(lista_correos)} destinatarios.")

            url = redirect("Reportes:configuracion_cliente", cliente_id=cliente.id).url
            if fecha_visita_str:
                url += f"?fecha_visita={fecha_visita_str}"
            return redirect(url)

        cliente.config_ok = True
        cliente.save(update_fields=["reportes_cfg", "config_ok"])
        messages.success(request, "Configuración guardada correctamente.")
        return redirect("Reportes:lista_clientes")

    fecha_visita = _parse_fecha_visita(request)
    alertas = _build_alertas(cliente, equipos, fecha_visita=fecha_visita)

    context = {
        "cliente": cliente,
        "equipos": equipos,
        "contactos_cliente": contactos_cliente,
        "contactos_internos": contactos_internos,
        "variables_agua": VARIABLES_AGUA_CHOICES,
        "fecha_visita": request.GET.get("fecha_visita", ""),
        "alertas": alertas,
    }
    return render(request, "Reportes/configuracion_cliente.html", context)


def test_email(request):
    send_mail(
        subject="Prueba SMTP Aquaproof",
        message="Correo de prueba desde Django.",
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=["ramiroxavierteran@gmail.com"],
        fail_silently=False,
    )
    return HttpResponse("Correo enviado")