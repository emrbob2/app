# IngresoDatos/views.py
from __future__ import annotations

import json
import re
from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.db.models.functions import Lower
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.html import escape
from django.utils.safestring import mark_safe

# ✅ bleach opcional: si no está instalado, NO se cae el server
try:
    import bleach  # type: ignore
except ModuleNotFoundError:
    bleach = None

from InfoClientes.models import (
    AnalisisAguaDetalle,
    Clientes,
    TipoEquipo,
    TipoMuestra,
)
from IngresoDatos.models import MedicionAgua, Observacion

# ✅ Debug toggle (apaga cuando termines)
DEBUG_POST = True


# ============================================================
# BÚSQUEDA Y LISTADO
# ============================================================

def _clientes_list_context(request):
    q = (request.GET.get("q") or "").strip()
    qs = Clientes.objects.select_related(
        "provincia", "zona", "tipo_cliente", "sector_industrial"
    )

    if q:
        qs = qs.filter(
            Q(nombre__icontains=q)
            | Q(ruc__icontains=q)
            | Q(ciudad__icontains=q)
            | Q(direccion__icontains=q)
            | Q(provincia__nombre__icontains=q)
            | Q(zona__nombre__icontains=q)
            | Q(tipo_cliente__nombre__icontains=q)
            | Q(sector_industrial__nombre__icontains=q)
        )

    qs = qs.order_by(Lower("nombre"), "id")
    page_obj = Paginator(qs, 10).get_page(request.GET.get("page"))
    return {"clientes": page_obj, "page_obj": page_obj, "q": q}


def lista_cliente(request):
    return render(
        request, "ProyectoWebApp/lista_cliente.html", _clientes_list_context(request)
    )


def ingreso_datos(request):
    return render(
        request, "IngresoDatos/ingreso_datos.html", _clientes_list_context(request)
    )


# ============================================================
# VER DATOS
# ============================================================

def ver_datos(request, cliente_id):
    cliente = get_object_or_404(
        Clientes.objects.select_related(
            "provincia", "zona", "tipo_cliente", "sector_industrial"
        ),
        pk=cliente_id,
    )

    equipos = cliente.equipo_set.select_related("tipo").order_by("nombre")

    # ----------------------------
    # Payload equipos (detalles)
    # ----------------------------
    equipos_payload = []
    for eq in equipos:
        detalles_qs = (
            AnalisisAguaDetalle.objects.filter(equipo=eq)
            .order_by("variable", "-fecha", "-id")
        )

        ultimos = {}
        for d in detalles_qs:
            if d.variable not in ultimos:
                ultimos[d.variable] = d

        detalles = [
            {"variable": var, "minimo": d.min_val, "maximo": d.max_val}
            for var, d in ultimos.items()
        ]

        equipos_payload.append(
            {
                "equipo_id": eq.id,
                "equipo_nombre": eq.nombre,
                "tipo_equipo": getattr(eq.tipo, "nombre", None),
                "fecha_creacion": eq.fecha_creacion.isoformat()
                if getattr(eq, "fecha_creacion", None)
                else None,
                "fecha_actualizacion": eq.fecha_actualizacion.isoformat()
                if getattr(eq, "fecha_actualizacion", None)
                else None,
                "detalles": detalles,
            }
        )

    # ----------------------------
    # Observaciones
    # ----------------------------
    obs_qs = (
        Observacion.objects.filter(cliente=cliente)
        .select_related("created_by")
        .order_by("-created_at")[:50]
    )

    # ============================
    # PRECARGA MEDICIONES (por equipo + tipo_muestra)
    # ============================
    qs_vals = (
        MedicionAgua.objects
        .filter(cliente=cliente)
        .values("equipo_id", "tipo_muestra_id", "variable", "valor")
        .order_by("equipo_id", "tipo_muestra_id", "variable", "-created_at", "-id")
    )

    init_mediciones = {}
    seen = set()

    for row in qs_vals:
        key = (row["equipo_id"], row["tipo_muestra_id"], row["variable"])
        if key in seen:
            continue
        seen.add(key)

        eid = str(row["equipo_id"])
        tm = str(row["tipo_muestra_id"] or 0)
        var = row["variable"]
        val = row["valor"]

        init_mediciones.setdefault(eid, {})
        init_mediciones[eid].setdefault(tm, {})
        init_mediciones[eid][tm][var] = "" if val is None else str(val)

    # ============================
    # ✅ INIT_ANALISIS = combinaciones reales (equipo, tipo_muestra)
    # ✅ FIX: order_by ANTES de distinct() para que NO duplique por Meta.ordering
    # ============================
    qs_pairs = (
        MedicionAgua.objects
        .filter(cliente=cliente)
        .order_by("equipo_id", "tipo_muestra_id")  # ✅ clave
        .values("equipo_id", "tipo_muestra_id")
        .distinct()
    )

    init_analisis = [
        {"equipo_id": row["equipo_id"], "tipo_muestra_id": row["tipo_muestra_id"] or 0}
        for row in qs_pairs
    ]

    # fallback si no hay mediciones aún
    if not init_analisis:
        first_eq = equipos.first()
        if first_eq:
            init_analisis = [{"equipo_id": first_eq.id, "tipo_muestra_id": 0}]
        else:
            init_analisis = []

    ctx = {
        "cliente": cliente,
        "equipos": equipos,
        "equipos_payload": equipos_payload,
        "hoy": timezone.localdate(),
        "tipos_equipo": TipoEquipo.objects.order_by("nombre"),
        "tipos_muestra": TipoMuestra.objects.order_by("nombre"),
        "observaciones": obs_qs,
        "obs_count": Observacion.objects.filter(cliente=cliente).count(),
        "init_mediciones_json": mark_safe(json.dumps(init_mediciones)),
        "init_analisis_json": mark_safe(json.dumps(init_analisis)),
    }

    return render(request, "IngresoDatos/ver_datos.html", ctx)


# ============================================================
# Sanitizado HTML TinyMCE
# ============================================================

ALLOWED_TAGS_OBS = ["p", "br", "b", "strong", "i", "em", "u", "ul", "ol", "li", "a"]
ALLOWED_ATTRS_OBS = {"a": ["href", "title", "target", "rel"]}
ALLOWED_PROTOCOLS_OBS = ["http", "https", "mailto"]


def sanitize_observacion_html(texto_raw: str) -> str:
    texto_raw = (texto_raw or "").strip()
    if not texto_raw:
        return ""

    texto_raw = texto_raw.replace("&nbsp;", " ")

    texto_raw = re.sub(
        r"<p>\s*(?:<br\s*/?>|\s|&nbsp;)*\s*</p>",
        "",
        texto_raw,
        flags=re.IGNORECASE,
    )

    if bleach is not None:
        clean = bleach.clean(
            texto_raw,
            tags=ALLOWED_TAGS_OBS,
            attributes=ALLOWED_ATTRS_OBS,
            protocols=ALLOWED_PROTOCOLS_OBS,
            strip=True,
        )
        clean = clean.replace(
            'target="_blank"',
            'target="_blank" rel="noopener noreferrer"',
        )
        return clean

    escaped = escape(texto_raw)
    escaped = (
        escaped.replace("&lt;br&gt;", "<br>")
        .replace("&lt;br/&gt;", "<br>")
        .replace("&lt;br /&gt;", "<br>")
        .replace("&lt;p&gt;", "<p>")
        .replace("&lt;/p&gt;", "</p>")
    )
    return escaped


# ============================================================
# GUARDAR MEDICIONES + OBSERVACIÓN
# ============================================================

VARIABLES = [
    "alcalinidad_p",
    "alcalinidad_m",
    "alcalinidad_carbonatos",
    "alcalinidad_bicarbonatos",
    "alcalinidad_hidroxidos",
    "dureza_total",
    "hierro",
    "oxigeno_disuelto",
    "sulfito",
    "fosfato",
    "posca_residual",
    "solidos_suspendidos",
    "solidos_totales",
    "conductividad",
    "cloruros",
    "ph",
    "ciclos_concentracion",
    "purga",
    "silice",
    "indice_langellier",
    "nitritos",
    "turbidez",
    "transporte_dureza",
    "transporte_silice",
]

IDX_RE = re.compile(r".*_(\d+)$")


@login_required
@transaction.atomic
def guardar_mediciones(request, cliente_id):
    if request.method != "POST":
        return redirect(request.META.get("HTTP_REFERER") or "/")

    cliente = get_object_or_404(Clientes, pk=cliente_id)

    # ===================== PARSEO keep_pairs (OPCIÓN B) =====================
    keep_raw = (request.POST.get("keep_pairs") or "").strip()
    keep_set = None
    if keep_raw:
        try:
            keep_list = json.loads(keep_raw) or []
            keep_set = {
                (int(x.get("equipo_id")), int(x.get("tipo_muestra_id") or 0))
                for x in keep_list
                if x.get("equipo_id")
            }
        except Exception:
            keep_set = None
    # ======================================================================

    equipos_cliente = list(cliente.equipo_set.select_related("tipo").order_by("id"))
    unico_equipo = equipos_cliente[0] if len(equipos_cliente) == 1 else None
    equipos_by_id = {str(e.id): e for e in equipos_cliente}

    equipo_id_global = (
        (request.POST.get("equipo_global") or "").strip()
        or (request.POST.get("equipo_id") or "").strip()
    )

    # Detectar índices clonados por cualquier campo que termine en _N
    indices = set()
    for key in request.POST.keys():
        m = IDX_RE.match(key)
        if m:
            indices.add(m.group(1))
    if not indices:
        indices = {"1"}

    # Si tu JS renombró los selects a equipo_1, equipo_2... y no existe equipo_global:
    if not equipo_id_global:
        equipo_id_global = (request.POST.get("equipo_1") or "").strip()

    # ===================== DEBUG POST (BIEN PUESTO) =====================
    if DEBUG_POST:
        print("\n========== DEBUG POST ==========")
        print("cliente_id:", cliente_id)
        print("indices detectados:", sorted(indices, key=lambda x: int(x)))
        for idx in sorted(indices, key=lambda x: int(x)):
            eq = (request.POST.get(f"equipo_{idx}") or "").strip()
            tm = (request.POST.get(f"tipo_muestra_{idx}") or "").strip()
            print(f"--- idx={idx} equipo_{idx}={eq!r} tipo_muestra_{idx}={tm!r}")

            filled = []
            for var in VARIABLES:
                v = (request.POST.get(f"dato_{var}_{idx}") or "").strip()
                if v:
                    filled.append((var, v))
            if filled:
                print("   filled:", filled[:25], ("... +" + str(len(filled) - 25) if len(filled) > 25 else ""))

        print("keep_pairs raw:", keep_raw[:400])
        print("keep_set:", keep_set)
        print("================================\n")
    # ===================================================================

    creadas = 0
    errores: list[str] = []
    ultimo_tipo_muestra = None
    equipo_usado_en_alguna_medicion = None

    # ===================== MEDICIONES =====================
    for idx in sorted(indices, key=lambda x: int(x)):
        tipo_muestra_id = (
            (request.POST.get(f"tipo_muestra_{idx}") or "").strip()
            or (request.POST.get("tipo_muestra_global") or "").strip()
        )

        if not tipo_muestra_id:
            tipo_muestra = TipoMuestra.objects.order_by("id").first()
            if not tipo_muestra:
                errores.append("No existe ningún TipoMuestra en la base.")
                continue
        else:
            tipo_muestra = get_object_or_404(TipoMuestra, pk=tipo_muestra_id)

        ultimo_tipo_muestra = tipo_muestra

        equipo_id = (request.POST.get(f"equipo_{idx}") or equipo_id_global or "").strip()

        if equipo_id and equipo_id in equipos_by_id:
            equipo = equipos_by_id[equipo_id]
        elif unico_equipo:
            equipo = unico_equipo
        else:
            errores.append(f"No se pudo determinar equipo para análisis #{idx}.")
            continue

        tipo_equipo = getattr(equipo, "tipo", None)
        if not tipo_equipo:
            errores.append(f"El equipo {equipo.id} no tiene tipo.")
            continue

        for var in VARIABLES:
            raw = (request.POST.get(f"dato_{var}_{idx}") or "").strip()
            if not raw:
                continue

            try:
                val = Decimal(raw.replace(",", "."))
            except InvalidOperation:
                errores.append(f"Valor inválido {var} en análisis #{idx}.")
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
            equipo_usado_en_alguna_medicion = equipo

    # ===================== OBSERVACIÓN =====================
    obs_raw = request.POST.get("observacion_text", "")
    obs_text = sanitize_observacion_html(obs_raw)
    obs_id = (request.POST.get("obs_id") or "").strip()

    if obs_text:
        equipo_for_obs = None
        if equipo_id_global and equipo_id_global in equipos_by_id:
            equipo_for_obs = equipos_by_id[equipo_id_global]
        elif equipo_usado_en_alguna_medicion is not None:
            equipo_for_obs = equipo_usado_en_alguna_medicion
        elif unico_equipo is not None:
            equipo_for_obs = unico_equipo

        if obs_id:
            try:
                obs_obj = Observacion.objects.select_for_update().get(pk=obs_id, cliente=cliente)
                obs_obj.texto = obs_text
                obs_obj.equipo = equipo_for_obs
                obs_obj.tipo_equipo = getattr(equipo_for_obs, "tipo", None) if equipo_for_obs else None
                obs_obj.tipo_muestra = ultimo_tipo_muestra
                obs_obj.updated_by = request.user
                obs_obj.save(update_fields=["texto", "equipo", "tipo_equipo", "tipo_muestra", "updated_by"])
                messages.success(request, "Observación actualizada.")
            except Observacion.DoesNotExist:
                Observacion.objects.create(
                    nombre_comercial=cliente.nombre,
                    cliente=cliente,
                    equipo=equipo_for_obs,
                    tipo_equipo=getattr(equipo_for_obs, "tipo", None) if equipo_for_obs else None,
                    tipo_muestra=ultimo_tipo_muestra,
                    texto=obs_text,
                    created_by=request.user,
                    updated_by=request.user,
                )
                messages.success(request, "Observación guardada (no se encontró la anterior).")
        else:
            Observacion.objects.create(
                nombre_comercial=cliente.nombre,
                cliente=cliente,
                equipo=equipo_for_obs,
                tipo_equipo=getattr(equipo_for_obs, "tipo", None) if equipo_for_obs else None,
                tipo_muestra=ultimo_tipo_muestra,
                texto=obs_text,
                created_by=request.user,
                updated_by=request.user,
            )
            messages.success(request, "Observación guardada.")

    # ===================== BORRADO REAL (OPCIÓN B) =====================
    # ✅ Al final para que no “reviva” un par en el mismo submit.
    if keep_set is not None:
        existing_pairs = set(
            MedicionAgua.objects
            .filter(cliente=cliente)
            .order_by("equipo_id", "tipo_muestra_id")  # ✅ anti-duplicados
            .values_list("equipo_id", "tipo_muestra_id")
            .distinct()
        )

        to_delete = existing_pairs - keep_set

        if DEBUG_POST:
            print("EXISTING_PAIRS:", existing_pairs)
            print("KEEP_SET:", keep_set)
            print("TO_DELETE:", to_delete)

        if to_delete:
            q = Q()
            for eid, tm in to_delete:
                q |= Q(equipo_id=eid, tipo_muestra_id=tm)

            # ⚠️ borra TODO el historial de esas combinaciones para ese cliente
            MedicionAgua.objects.filter(cliente=cliente).filter(q).delete()
    # ==================================================================

    # ===================== MENSAJES =====================
    for e in errores:
        messages.error(request, e)

    if creadas:
        messages.success(request, f"Se guardaron {creadas} medición(es).")
    elif not obs_text:
        messages.info(request, "No se registraron mediciones.")

    return redirect(reverse("IngresoDatos:ver_datos", args=[cliente_id]))


@login_required
@transaction.atomic
def eliminar_observacion(request, cliente_id, obs_id):
    if request.method != "POST":
        return redirect(reverse("IngresoDatos:ver_datos", args=[cliente_id]))

    if not (request.user.is_staff or request.user.is_superuser):
        messages.error(request, "No tienes permisos para eliminar observaciones.")
        return redirect(reverse("IngresoDatos:ver_datos", args=[cliente_id]))

    cliente = get_object_or_404(Clientes, pk=cliente_id)
    obs = get_object_or_404(Observacion, pk=obs_id, cliente=cliente)

    obs.delete()
    messages.success(request, "Observación eliminada.")
    return redirect(reverse("IngresoDatos:ver_datos", args=[cliente_id]))