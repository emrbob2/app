# Reportes/views.py
from django.shortcuts import render, get_object_or_404
from django.http import HttpResponse, Http404
from django.contrib.auth.decorators import login_required

from InfoClientes.models import Clientes, Equipo, AnalisisAguaDetalle
from IngresoDatos.models import MedicionAgua, Observacion
from ProyectoWebApp.views import _clientes_list_context

import plotly.graph_objs as go
import plotly.io as pio
import json
from plotly.utils import PlotlyJSONEncoder
import unicodedata
import re
from decimal import Decimal, InvalidOperation

# PDF / plantillas
from django.template.loader import render_to_string
from django.utils.text import slugify
from django.conf import settings
from django.contrib.staticfiles import finders
from urllib.parse import urlparse, unquote
from django.utils import timezone
import os
import re as _re
import base64
import logging

logger = logging.getLogger(__name__)

# =========================
# Plotly renderers / Kaleido (opcional)
# =========================
try:
    _HAVE_KALEIDO = getattr(pio, "kaleido", None) is not None
    if _HAVE_KALEIDO and hasattr(pio.kaleido, "scope"):
        pio.kaleido.scope.default_format = "png"
except Exception:
    _HAVE_KALEIDO = False

try:
    pio.renderers.default = "json"
except Exception:
    pass

# =========================
# Utilidad: Plotly -> PNG
# =========================
def _fig_to_datauri(fig) -> str | None:
    try:
        if not _HAVE_KALEIDO:
            raise RuntimeError("Kaleido no disponible")
        png_bytes = fig.to_image(format="png", scale=2)  # Kaleido
        b64 = base64.b64encode(png_bytes).decode("ascii")
        return f"data:image/png;base64,{b64}"
    except Exception as e:
        logger.warning("[PDF] Plotly→PNG deshabilitado (Kaleido): %s", e)
        return None

# =========================
# Utilidad: estático -> data URI (para logos en PDF)
# =========================
def _static_file_to_datauri(static_rel_path: str):
    from mimetypes import guess_type
    abspath = finders.find(static_rel_path)
    if isinstance(abspath, (list, tuple)):
        abspath = abspath[0] if abspath else None
    if not abspath or not os.path.exists(abspath):
        logger.warning("[PDF] Logo no encontrado en estáticos: %s", static_rel_path)
        return None
    mime, _ = guess_type(abspath)
    if not mime:
        mime = "image/png" if abspath.lower().endswith(".png") else "application/octet-stream"
    with open(abspath, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")
    return f"data:{mime};base64,{b64}"

# ==========================================================
# Catálogo de variables
# ==========================================================
VARS_CATALOGO = [
    "alcalinidad_carbonatos", "alcalinidad_hidroxidos", "alcalinidad_m", "alcalinidad_p",
    "alcalinidad_bicarbonatos",
    "ciclos_concentracion", "cloruros", "conductividad", "dureza_total",
    "fosfato", "hierro", "indice_langellier", "nitritos", "oxigeno_disuelto",
    "ph", "posca_residual", "purga", "silice",
    "solidos_suspendidos", "solidos_totales", "sulfito", "turbidez",
    "transporte_dureza", "transporte_silice",
]

# ==========================================================
# Normalización y alias
# ==========================================================
_ALIAS_MAP = {
    "indice_langellier": "indice_langellier",
    "índice_langellier": "indice_langellier",
    "indice langellier": "indice_langellier",
    "índice langellier": "indice_langellier",
    "posca residual": "posca_residual",
    "posca_residual": "posca_residual",
    "solidos_totales": "solidos_totales",
    "solidos totales": "solidos_totales",
    "sólidos totales": "solidos_totales",
    "solidos_suspendidos": "solidos_suspendidos",
    "solidos suspendidos": "solidos_suspendidos",
    "sólidos suspendidos": "solidos_suspendidos",
    "oxigeno_disuelto": "oxigeno_disuelto",
    "oxígeno disuelto": "oxigeno_disuelto",
    "oxigeno disuelto": "oxigeno_disuelto",
    "ciclos de concentracion": "ciclos_concentracion",
    "ciclos_de_concentracion": "ciclos_concentracion",
    "alcalinidad p": "alcalinidad_p",
    "alcalinidad m": "alcalinidad_m",
    "alcalinidad por carbonatos": "alcalinidad_carbonatos",
    "alcalinidad por hidroxidos": "alcalinidad_hidroxidos",
    "alcalinidad por bicarbonatos": "alcalinidad_bicarbonatos",
    "transporte dureza": "transporte_dureza",
    "transporte silice": "transporte_silice",
    "purga": "purga",
    "ph": "ph",
    "conductividad": "conductividad",
    "dureza_total": "dureza_total",
    "fosfato": "fosfato",
    "hierro": "hierro",
    "cloruros": "cloruros",
    "silice": "silice",
    "sílice": "silice",
    "nitritos": "nitritos",
    "sulfito": "sulfito",
    "turbidez": "turbidez",
}
_norm_non_alnum = re.compile(r"[^a-z0-9]+")

def _norm(s):
    if s is None: return ""
    s = str(s)
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.lower()
    s = _norm_non_alnum.sub("_", s)
    s = re.sub(r"_+", "_", s).strip("_")
    return s

def _to_slug(s):
    n = _norm(s)
    return _ALIAS_MAP.get(n, n)

# --- Descubrimiento de campos reales ---
_MEDICION_DATE_FIELD = "fecha"
_MEDICION_VAR_FIELD = "variable"
try:
    _med_fields = {getattr(f, "name", "") for f in MedicionAgua._meta.get_fields()}
    if "fecha" not in _med_fields and "created_at" in _med_fields:
        _MEDICION_DATE_FIELD = "created_at"
    if "variable" not in _med_fields and "variable_slug" in _med_fields:
        _MEDICION_VAR_FIELD = "variable_slug"
except Exception:
    pass

_OBS_DATE_FIELD = "fecha"
try:
    _obs_fields = {getattr(f, "name", "") for f in Observacion._meta.get_fields()}
    if "fecha" not in _obs_fields and "created_at" in _obs_fields:
        _OBS_DATE_FIELD = "created_at"
except Exception:
    pass

# =========================
# Helpers numéricos
# =========================
def _to_float(x):
    if x is None: return None
    if isinstance(x, float): return x
    if isinstance(x, Decimal): return float(x)
    s = str(x).strip()
    if not s: return None
    s = s.replace(",", ".")
    try:
        return float(s)
    except (ValueError, TypeError, InvalidOperation):
        return None

def _val_or_dash(v):
    return "—" if v is None else v

def _status(v, vmin, vmax):
    v    = _to_float(v)
    vmin = _to_float(vmin)
    vmax = _to_float(vmax)
    if v is None: return "na"
    if vmin is not None and v < vmin: return "low"
    if vmax is not None and v > vmax: return "high"
    if vmin is None and vmax is None: return "na"
    return "ok"

def _bounds_for(cliente_id, equipo, var_slug):
    det_qs = (
        AnalisisAguaDetalle.objects
        .filter(equipo=equipo)
        .only("variable", "min_val", "max_val", "fecha", "fecha_creacion")
        .order_by("-fecha", "-fecha_creacion")[:100]
    )
    slug = _to_slug(var_slug)
    for det in det_qs:
        if _to_slug(getattr(det, "variable", "")) == slug:
            vmin = _to_float(getattr(det, "min_val", None))
            vmax = _to_float(getattr(det, "max_val", None))
            return vmin, vmax
    return None, None

def _timeseries_for(cliente_id, equipo, var_slug):
    slug = _to_slug(var_slug)
    qs = (
        MedicionAgua.objects
        .filter(cliente_id=cliente_id, equipo=equipo)
        .only(_MEDICION_DATE_FIELD, _MEDICION_VAR_FIELD, "valor")
        .order_by(_MEDICION_DATE_FIELD)
    )
    x, y = [], []
    for m in qs:
        if _to_slug(getattr(m, _MEDICION_VAR_FIELD, "")) != slug:
            continue
        d = getattr(m, _MEDICION_DATE_FIELD, None)
        x.append(d.isoformat() if hasattr(d, "isoformat") else d)
        y.append(_to_float(getattr(m, "valor", None)))
    return x, y

def _plotly_figure_for(cliente_id, equipo, var_slug, label):
    x, y = _timeseries_for(cliente_id, equipo, var_slug)
    vmin, vmax = _bounds_for(cliente_id, equipo, var_slug)

    data = []
    if x and vmin is not None and vmax is not None:
        data.extend([
            go.Scatter(x=x, y=[vmax]*len(x), mode="lines", name="Max",
                       line=dict(color="#00bcd4", width=2.5)),
            go.Scatter(x=x, y=[vmax]*len(x), mode="lines", line=dict(width=0),
                       showlegend=False, hoverinfo="skip"),
            go.Scatter(x=x, y=[vmin]*len(x), mode="lines", fill="tonexty",
                       fillcolor="rgba(0,188,212,0.10)", line=dict(width=0),
                       name="Rango (min–max)", showlegend=False, hoverinfo="skip"),
            go.Scatter(x=x, y=[vmin]*len(x), mode="lines", name="Min",
                       line=dict(color="#d32f2f", width=2.5)),
        ])

    data.append(go.Scatter(
        x=x, y=y, mode="lines+markers", name=label,
        marker=dict(size=6), line=dict(width=2)
    ))

    if x and (vmin is not None or vmax is not None):
        x_out, y_out, text_out = [], [], []
        for xi, yi in zip(x, y):
            if yi is None: continue
            if (vmin is not None and yi < vmin) or (vmax is not None and yi > vmax):
                x_out.append(xi); y_out.append(yi); text_out.append(f"{yi:.3f}")
        if x_out:
            data.append(go.Scatter(
                x=x_out, y=y_out, mode="markers+text", name="Fuera de rango",
                marker=dict(size=9, color="#e11d48"),
                text=text_out, textposition="top center",
                hovertemplate="%{x}<br>%{y}<extra>Fuera de rango</extra>"
            ))

    fig = go.Figure(data=data, layout=dict(
        hovermode="x unified",
        xaxis=dict(title="Fecha", type="date", tickformat="%Y-%m-%d"),
        yaxis=dict(fixedrange=True),
        margin=dict(l=70, r=20, t=30, b=120),  # espacio para leyenda abajo
        showlegend=True,
        legend=dict(orientation="h", x=0.5, xanchor="center", y=-0.2, yanchor="top"),
    ))
    return fig, vmin, vmax

# ==========================================================
# Contexto compartido (HTML y PDF)
# ==========================================================
def _build_ctx_reporte(cliente, request):
    equipos = (
        Equipo.objects
        .filter(cliente=cliente)
        .select_related("tipo")
        .order_by("tipo__nombre", "id")
    )
    logger.info("[DEBUG reporte_cliente] cliente_id=%s | equipos=%s", cliente.id, equipos.count())

    grupos = {}
    for eq in equipos:
        k = eq.tipo.nombre if getattr(eq, "tipo", None) else "Equipo"
        grupos.setdefault(k, []).append(eq)
    logger.info("[DEBUG reporte_cliente] grupos=%s", {k: len(v) for k, v in grupos.items()})

    resumen = []
    detalles = {}

    all_med = (
        MedicionAgua.objects
        .filter(cliente=cliente)
        .only("equipo", _MEDICION_DATE_FIELD, _MEDICION_VAR_FIELD, "valor")
        .order_by(f"-{_MEDICION_DATE_FIELD}")
    )

    for tipo, lista in grupos.items():
        for eq in lista:
            fila = {"tipo": tipo, "equipo": eq, "vars": []}
            detalles[eq.id] = {}

            # Último por slug
            last_by_slug = {}
            for m in all_med:
                if getattr(m, "equipo_id", None) != eq.id:
                    continue
                s = _to_slug(getattr(m, _MEDICION_VAR_FIELD, ""))  # normaliza
                if s not in last_by_slug:
                    last_by_slug[s] = getattr(m, "valor", None)

            # Serie completa por slug (ascendente)
            vals_qs = (
                MedicionAgua.objects
                .filter(cliente=cliente, equipo=eq)
                .only(_MEDICION_DATE_FIELD, _MEDICION_VAR_FIELD, "valor")
                .order_by(_MEDICION_DATE_FIELD)
            )
            bounds_cache = {}

            for m in vals_qs:
                slug = _to_slug(getattr(m, _MEDICION_VAR_FIELD, ""))
                if slug not in bounds_cache:
                    bounds_cache[slug] = _bounds_for(cliente.id, eq, slug)
                vmin, vmax = bounds_cache[slug]

                fecha = getattr(m, _MEDICION_DATE_FIELD, None)
                valor = _to_float(getattr(m, "valor", None))
                detalles.setdefault(eq.id, {}).setdefault(slug, []).append({
                    "fecha": fecha,
                    "valor": valor,
                    "estado": _status(valor, vmin, vmax),
                })

            for vs in VARS_CATALOGO:
                slug = _to_slug(vs)
                valor = last_by_slug.get(slug, None)
                valor_float = _to_float(valor)
                vmin, vmax = _bounds_for(cliente.id, eq, slug)

                serie_vals = [it["valor"] for it in detalles.get(eq.id, {}).get(slug, [])]
                any_high = any((v is not None and vmax is not None and v > vmax) for v in serie_vals)
                any_low  = any((v is not None and vmin is not None and v < vmin) for v in serie_vals)

                status_last = _status(valor_float, vmin, vmax)
                if any_high:
                    status = "high"
                elif any_low:
                    status = "low"
                else:
                    status = status_last

                fila["vars"].append({
                    "slug": vs,
                    "valor": _val_or_dash(valor),
                    "vmin": _val_or_dash(vmin),
                    "vmax": _val_or_dash(vmax),
                    "status": status,
                    "serie": detalles.get(eq.id, {}).get(slug, []),
                })

            resumen.append(fila)

    logger.info("[DEBUG reporte_cliente] filas_resumen=%s", len(resumen))

    # Un gráfico por tipo (primer equipo), variable por defecto: pH
    charts = []
    for tipo, lista in grupos.items():
        if not lista:
            continue
        eq0 = lista[0]
        fig, vmin, vmax = _plotly_figure_for(cliente.id, eq0, "ph", f"{tipo} - pH")
        charts.append({
            "tipo": tipo,
            "equipo": eq0,
            "fig_json": json.dumps(fig, cls=PlotlyJSONEncoder)
        })
    logger.info("[DEBUG reporte_cliente] charts=%s", len(charts))

    obs = (
        Observacion.objects
        .filter(cliente=cliente)
        .order_by(f"-{_OBS_DATE_FIELD}")[:50]
    )
    logger.info("[DEBUG reporte_cliente] observaciones=%s (orden por '%s')", obs.count(), _OBS_DATE_FIELD)

    return {
        "cliente": cliente,
        "grupos": grupos,
        "resumen": resumen,
        "detalles": detalles,
        "charts": charts,
        "observaciones": obs,
        "VARS_CATALOGO": VARS_CATALOGO,
    }

# ==========================================================
# Helpers PDF (xhtml2pdf) — callback robusto para static/media
# ==========================================================
_DRIVE_RE = _re.compile(r"^[A-Za-z]:\\")  # Windows drive, p. ej. C:\ruta\archivo

def _link_callback(uri, rel):
    p = urlparse(uri)
    path = unquote(p.path or "")

    static_url = getattr(settings, "STATIC_URL", "/static/")
    if static_url and path.startswith(static_url):
        rel_path = path[len(static_url):].lstrip("/")
        found = finders.find(rel_path)
        if isinstance(found, (list, tuple)):
            found = found[0] if found else None
        if found:
            return found
        candidates = []
        if getattr(settings, "STATIC_ROOT", None):
            candidates.append(os.path.join(settings.STATIC_ROOT, rel_path))
        for d in getattr(settings, "STATICFILES_DIRS", []):
            candidates.append(os.path.join(str(d), rel_path))
        for c in candidates:
            if os.path.exists(c):
                return c

    media_url = getattr(settings, "MEDIA_URL", "/media/")
    if media_url and path.startswith(media_url):
        rel_path = path[len(media_url):].lstrip("/")
        cand = os.path.join(settings.MEDIA_ROOT, rel_path)
        if os.path.exists(cand):
            return cand

    if path.startswith("file:///"):
        fpath = path.replace("file:///", "", 1)
        if os.path.exists(fpath):
            return fpath
    if _DRIVE_RE.match(path) and os.path.exists(path):
        return path
    if os.path.isabs(path) and os.path.exists(path):
        return path

    if rel:
        guess = os.path.join(os.path.dirname(rel), path)
        if os.path.exists(guess):
            return guess

    raise FileNotFoundError(f"[xhtml2pdf] No pude resolver URI: {uri} -> path={path}")

# ==========================================================
# Sanitizador HTML para xhtml2pdf (evita anchos negativos)
# ==========================================================
_XHTML2PDF_SAFE_CSS = """
<style>
  * { box-sizing: border-box; }
  table { width: 100%; border-collapse: collapse; table-layout: fixed; }
  th, td { padding: 4px; word-wrap: break-word; }
  .table th, .table td, .subtable th, .subtable td { padding: 4px; }
  .table th[style], .table td[style], .subtable th[style], .subtable td[style] { width: auto !important; }
  .var-chart { display:none; }
</style>
"""
_width_attr_re = _re.compile(r'\sstyle="[^"]*\bwidth\s*:\s*[^";]+;?[^"]*"', _re.IGNORECASE)

def _make_html_xhtml2pdf_safe(html_str: str) -> str:
    html_str = _re.sub(r'(<(?:th|td)\b[^>]*?)\sstyle="[^"]*"', lambda m: _width_attr_re.sub("", m.group(0)), html_str)
    return html_str.replace("</head>", _XHTML2PDF_SAFE_CSS + "</head>")

# ==========================================================
# Render con Playwright/Chromium (sin dependencias nativas)
# ==========================================================
def _render_pdf_with_playwright(html_str: str, base_url: str) -> bytes:
    try:
        from playwright.sync_api import sync_playwright
    except Exception as e:
        raise RuntimeError("Playwright no instalado") from e

    with sync_playwright() as p:
        # En contenedores/CI puede requerir flags de sandbox
        launch_kwargs = {"args": ["--no-sandbox", "--disable-dev-shm-usage"]}
        browser = p.chromium.launch(**launch_kwargs)
        try:
            context = browser.new_context(base_url=base_url)
            page = context.new_page()
            page.set_content(html_str, wait_until="networkidle")
            page.wait_for_timeout(200)
            pdf_bytes = page.pdf(
                format="A4",
                print_background=True,
                prefer_css_page_size=True,
                margin={"top": "15mm", "right": "12mm", "bottom": "15mm", "left": "12mm"},
            )
            return pdf_bytes
        finally:
            browser.close()

# ==========================================================
# Vistas
# ==========================================================
@login_required
def lista_clientes(request):
    ctx = _clientes_list_context(request)
    try:
        logger.info(
            "[DEBUG reportes.lista_clientes] q=%r | total=%s | page=%s",
            ctx.get('q'), ctx['page_obj'].paginator.count, ctx['page_obj'].number
        )
    except Exception as e:
        logger.warning("[DEBUG reportes.lista_clientes] aviso: %s", e)
    return render(request, "Reportes/reportes_lista_clientes.html", ctx)

@login_required
def reporte_cliente(request, cliente_id: int):
    cliente = get_object_or_404(Clientes, pk=cliente_id)
    ctx = _build_ctx_reporte(cliente, request)
    # quién y cuándo generó
    ctx["generado_por"] = (getattr(request.user, "get_full_name", lambda: "")() or request.user.get_username())
    ctx["generado_el"] = timezone.localtime().strftime("%Y-%m-%d %H:%M")
    return render(request, "Reportes/reporte_cliente.html", ctx)

@login_required
def reporte_cliente_pdf(request, cliente_id: int):
    """
    Genera PDF con 3 intentos: WeasyPrint → Playwright → xhtml2pdf.
    """
    cliente = get_object_or_404(Clientes, pk=cliente_id)
    ctx = _build_ctx_reporte(cliente, request)

    # Flags de template
    ctx["AS_PDF"] = True
    ctx["USING_XHTML2PDF"] = False

    # quién/cuándo
    ctx["generado_por"] = (getattr(request.user, "get_full_name", lambda: "")() or request.user.get_username())
    ctx["generado_el"] = timezone.localtime().strftime("%Y-%m-%d %H:%M")

    # Logo como data URI
    ctx["LOGO_DATAURI"] = _static_file_to_datauri("Reportes/img/logo.png")

    # Gráficos PNG para PDF (si Kaleido está disponible)
    pdf_charts = []
    for item in ctx.get("charts", []):
        tipo = item["tipo"]
        eq = item["equipo"]
        fig_obj, _, _ = _plotly_figure_for(cliente.id, eq, "ph", f"{tipo} - pH")
        img = _fig_to_datauri(fig_obj)
        if img:
            pdf_charts.append({"title": f"{tipo} — {getattr(eq, 'nombre', str(eq))}", "img": img})
    ctx["pdf_charts"] = pdf_charts

    # Render HTML base
    html_str = render_to_string("Reportes/reporte_cliente.html", ctx, request=request)
    filename = f"reporte_{slugify(cliente.nombre)}.pdf"
    base_url = request.build_absolute_uri("/")

    # 1) WeasyPrint
    try:
        from weasyprint import HTML, CSS
        css_path = finders.find('Reportes/css/reportes_estado.css')
        if isinstance(css_path, (list, tuple)):
            css_path = css_path[0] if css_path else None
        stylesheets = [CSS(filename=css_path)] if css_path else None
        pdf_bytes = HTML(string=html_str, base_url=base_url).write_pdf(stylesheets=stylesheets)
        resp = HttpResponse(pdf_bytes, content_type="application/pdf")
        resp["Content-Disposition"] = f'attachment; filename="{filename}"'
        logger.info("[PDF] Generado con WeasyPrint")
        return resp
    except Exception as e:
        logger.error("[PDF] WeasyPrint no disponible o falló; intento Playwright: %s", e, exc_info=True)

    # 2) Playwright
    try:
        pdf_bytes = _render_pdf_with_playwright(html_str, base_url)
        resp = HttpResponse(pdf_bytes, content_type="application/pdf")
        resp["Content-Disposition"] = f'attachment; filename="{filename}"'
        logger.info("[PDF] Generado con Playwright (Chromium)")
        return resp
    except Exception as e:
        logger.error("[PDF] Playwright no disponible o falló; usando xhtml2pdf: %s", e, exc_info=True)

    # 3) xhtml2pdf
    try:
        from xhtml2pdf import pisa
    except Exception:
        return HttpResponse(
            "No se pudo usar WeasyPrint/Playwright y xhtml2pdf no está instalado. "
            "Instala con: pip install xhtml2pdf",
            status=500
        )

    ctx["USING_XHTML2PDF"] = True
    html_for_pisa = render_to_string("Reportes/reporte_cliente.html", ctx, request=request)
    html_for_pisa = _make_html_xhtml2pdf_safe(html_for_pisa)

    from io import BytesIO
    result = BytesIO()
    pisa_status = pisa.CreatePDF(
        src=html_for_pisa,
        dest=result,
        encoding="utf-8",
        link_callback=_link_callback
    )
    if pisa_status.err:
        logger.error("[PDF] Error generando PDF (xhtml2pdf)")
        return HttpResponse("Error generando PDF (xhtml2pdf). Revisa consola.", status=500)

    resp = HttpResponse(result.getvalue(), content_type="application/pdf")
    resp["Content-Disposition"] = f'attachment; filename="{filename}"'
    logger.info("[PDF] Generado con xhtml2pdf")
    return resp
