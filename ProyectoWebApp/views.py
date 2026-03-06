# ProyectoWebApp/views.py
from __future__ import annotations

from datetime import date
import logging

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.mail import EmailMessage
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render

logger = logging.getLogger(__name__)


# ============================================================
# Helpers seguros / utilidades
# ============================================================

def _debug(msg: str, *args):
    """Log debug + print cuando DEBUG=True para verlo sí o sí en consola."""
    logger.debug(msg, *args)
    if getattr(settings, "DEBUG", False):
        try:
            print("[DEBUG]", msg % args if args else msg)
        except Exception:
            print("[DEBUG]", msg, args)


def _safe_import(path: str):
    """
    Importa una función por string.
    Se usa para delegar a otras apps si existen.
    """
    try:
        module_path, attr = path.rsplit(".", 1)
        mod = __import__(module_path, fromlist=[attr])
        fn = getattr(mod, attr, None)
        return fn if callable(fn) else None
    except Exception as e:
        logger.warning("[safe_import] No se pudo importar %s: %s", path, e)
        return None


def _safe_render(request, template_name: str, ctx: dict, fallback_text: str):
    """Render seguro: si falla el template, devuelve un error legible."""
    try:
        return render(request, template_name, ctx)
    except Exception as e:
        logger.exception("[render] Falló render de %s", template_name)
        return HttpResponse(
            f"{fallback_text}\n\nERROR:\n{type(e).__name__}: {e}",
            content_type="text/plain; charset=utf-8",
            status=500,
        )


def _get_term(request) -> str:
    """Lee término de búsqueda desde querystring (q, search, query, buscar)."""
    return (
        request.GET.get("q")
        or request.GET.get("search")
        or request.GET.get("query")
        or request.GET.get("buscar")
        or ""
    ).strip()


def _clientes_queryset_filtrado(term: str):
    """Queryset de clientes filtrado por texto."""
    from InfoClientes.models import Clientes

    qs = Clientes.objects.all().order_by("-id")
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
    return qs


def _paginate(request, qs, per_page: int = 10):
    paginator = Paginator(qs, per_page)
    return paginator.get_page(request.GET.get("page"))


def _to_float(x):
    """Convierte '1,23' -> 1.23. Devuelve None si vacío o inválido."""
    if x is None:
        return None
    s = str(x).strip()
    if not s:
        return None
    s = s.replace(",", ".")
    try:
        return float(s)
    except Exception:
        return None


def _post_get_any(request, *names):
    """Devuelve el primer POST[name] no vacío."""
    for n in names:
        v = request.POST.get(n, None)
        if v is not None and str(v).strip() != "":
            return v
    return None


def _is_admin_user(user) -> bool:
    """Admin = staff o superuser."""
    try:
        return bool(getattr(user, "is_staff", False) or getattr(user, "is_superuser", False))
    except Exception:
        return False


# ============================================================
# EMAIL HELPERS (PDF adjunto)
# ============================================================

def _get_recipients_for_cliente(cliente, request):
    """
    Prioridad:
    1) emails de contactos del cliente
    2) email del usuario logueado
    """
    to_emails = []

    try:
        from InfoClientes.models import Contacto
        qs = (
            Contacto.objects.filter(cliente=cliente)
            .exclude(email__isnull=True)
            .exclude(email__exact="")
        )
        to_emails = [c.email.strip() for c in qs if c.email and c.email.strip()]
    except Exception as e:
        logger.warning("[MAIL] No se pudieron leer contactos: %s", e)
        to_emails = []

    if not to_emails:
        u = getattr(request, "user", None)
        user_email = (getattr(u, "email", "") or "").strip()
        if user_email:
            to_emails = [user_email]

    # limpiar duplicados
    clean, seen = [], set()
    for e in to_emails:
        em = (e or "").strip()
        if not em:
            continue
        key = em.lower()
        if key in seen:
            continue
        seen.add(key)
        clean.append(em)

    return clean


def _send_pdf_email(*, subject: str, body: str, to_emails: list[str], pdf_bytes: bytes, filename: str):
    """Envía correo con PDF adjunto."""
    if not to_emails:
        raise ValueError("No hay destinatarios (to_emails vacío).")

    from_email = getattr(settings, "DEFAULT_FROM_EMAIL", None) or getattr(settings, "EMAIL_HOST_USER", None)

    msg = EmailMessage(
        subject=subject,
        body=body,
        from_email=from_email,
        to=to_emails,
    )
    msg.attach(filename, pdf_bytes, "application/pdf")
    msg.send(fail_silently=False)


def _response_is_pdf(resp: HttpResponse) -> bool:
    ctype = (resp.get("Content-Type") or "").lower()
    return "application/pdf" in ctype or ctype.endswith("/pdf")


# ============================================================
# Contexto compartido (IMPORTANTE: DatosGrafica lo importa)
# ============================================================

def _clientes_list_context(request, *, include_list: bool = False, per_page: int = 10):
    """
    Contexto base para pantallas.
    Si include_list=True agrega: q, page_obj, clientes (alias de page_obj)
    """
    ctx = {"user": getattr(request, "user", None)}

    if include_list:
        term = _get_term(request)
        qs = _clientes_queryset_filtrado(term)
        page_obj = _paginate(request, qs, per_page=per_page)
        ctx.update({"q": term, "page_obj": page_obj, "clientes": page_obj})

    return ctx


# ============================================================
# LISTA CLIENTE + BÚSQUEDA
# ============================================================

@login_required
def lista_cliente(request):
    term = _get_term(request)

    # Delegar SOLO a vistas que sí existen (InfoClientes)
    delegate = (
        _safe_import("InfoClientes.views.lista_cliente")
        or _safe_import("InfoClientes.views.lista_clientes")
    )
    if delegate and not term:
        return delegate(request)

    try:
        qs = _clientes_queryset_filtrado(term)
    except Exception:
        logger.exception("No se pudo importar Clientes desde InfoClientes.models")
        return HttpResponse(
            "No se pudo importar InfoClientes.models.Clientes",
            content_type="text/plain; charset=utf-8",
            status=500,
        )

    page_obj = _paginate(request, qs, per_page=10)

    ctx = _clientes_list_context(request)
    ctx.update({"q": term, "page_obj": page_obj, "clientes": page_obj})

    return _safe_render(
        request,
        "ProyectoWebApp/lista_cliente.html",
        ctx,
        "No se pudo renderizar ProyectoWebApp/lista_cliente.html.",
    )


# ============================================================
# INFORMACION CLIENTE (pantalla)
# ============================================================

@login_required
def informacion_cliente(request):
    if request.method == "POST":
        return create_informacion_cliente(request)

    from InfoClientes.models import Provincia, Zona, TipoCliente, SectorIndustrial, TipoEquipo

    ctx = _clientes_list_context(request)
    ctx.update(
        {
            "provincias": Provincia.objects.all().order_by("nombre"),
            "zonas": Zona.objects.all().order_by("nombre"),
            "tipos_cliente": TipoCliente.objects.all().order_by("nombre"),
            "sectores": SectorIndustrial.objects.all().order_by("nombre"),
            "tipos_equipo": TipoEquipo.objects.all().order_by("nombre"),
            "CAN_VIEW_FULL": _is_admin_user(request.user),
        }
    )

    return _safe_render(
        request,
        "ProyectoWebApp/informacion_cliente.html",
        ctx,
        "No se pudo renderizar ProyectoWebApp/informacion_cliente.html.",
    )


# ============================================================
# CREAR CLIENTE (GUARDAR)
# ============================================================

@login_required
def create_informacion_cliente(request):
    """
    GET  -> muestra el formulario con combos llenos.
    POST -> guarda Cliente + Contactos + Equipos + AnalisisAguaDetalle.
    """
    from InfoClientes.models import (
        Clientes, Provincia, Zona, TipoCliente, SectorIndustrial,
        Contacto, Equipo, TipoEquipo,
        VARIABLES_AGUA_CHOICES, AnalisisAguaDetalle
    )

    if request.method != "POST":
        ctx = _clientes_list_context(request)
        ctx.update(
            {
                "provincias": Provincia.objects.all().order_by("nombre"),
                "zonas": Zona.objects.all().order_by("nombre"),
                "tipos_cliente": TipoCliente.objects.all().order_by("nombre"),
                "sectores": SectorIndustrial.objects.all().order_by("nombre"),
                "tipos_equipo": TipoEquipo.objects.all().order_by("nombre"),
                "CAN_VIEW_FULL": _is_admin_user(request.user),
            }
        )
        return _safe_render(
            request,
            "ProyectoWebApp/informacion_cliente.html",
            ctx,
            "No se pudo renderizar ProyectoWebApp/informacion_cliente.html.",
        )

    hoy = date.today()

    with transaction.atomic():
        nombre = (request.POST.get("nombre_comercial") or request.POST.get("nombre") or "").strip()
        ruc = (request.POST.get("ruc") or "").strip()
        ciudad = (request.POST.get("ciudad") or "").strip()
        direccion = (request.POST.get("direccion") or "").strip()

        cliente = Clientes(nombre=nombre, ruc=ruc, ciudad=ciudad, direccion=direccion)

        prov_id = (request.POST.get("provincia") or "").strip()
        zona_id = (request.POST.get("zona_industrial") or request.POST.get("zona") or "").strip()
        tipo_id = (request.POST.get("tipo_cliente") or "").strip()
        sector_id = (request.POST.get("sector_industrial") or "").strip()

        _debug("CREATE_CLIENTE provincia=%r zona=%r tipo=%r sector=%r", prov_id, zona_id, tipo_id, sector_id)

        if prov_id.isdigit():
            cliente.provincia_id = int(prov_id)
        if zona_id.isdigit():
            cliente.zona_id = int(zona_id)
        if tipo_id.isdigit():
            cliente.tipo_cliente_id = int(tipo_id)
        if sector_id.isdigit():
            cliente.sector_industrial_id = int(sector_id)

        if "logo_empresa" in request.FILES:
            cliente.logo = request.FILES["logo_empresa"]

        if hasattr(cliente, "creado_por") and request.user.is_authenticated:
            cliente.creado_por = request.user
        if hasattr(cliente, "modificado_por") and request.user.is_authenticated:
            cliente.modificado_por = request.user

        cliente.save()
        logger.info("[CREATE] Cliente creado id=%s nombre=%s", cliente.id, cliente.nombre)

        # Contactos
        nombres = request.POST.getlist("nombre[]")
        cargos = request.POST.getlist("cargo[]")
        telefonos = request.POST.getlist("telefono[]")
        emails = request.POST.getlist("email_contacto[]")

        total_c = max(len(nombres), len(cargos), len(telefonos), len(emails))
        for i in range(total_c):
            n = (nombres[i].strip() if i < len(nombres) and nombres[i] else "")
            c = (cargos[i].strip() if i < len(cargos) and cargos[i] else "")
            t = (telefonos[i].strip() if i < len(telefonos) and telefonos[i] else "")
            e = (emails[i].strip() if i < len(emails) and emails[i] else "")
            if not (n or c or t or e):
                continue
            Contacto.objects.create(cliente=cliente, nombre=n, cargo=c, telefono=t, email=e)

        # Equipos + análisis
        equipo_keys = request.POST.getlist("equipo_id[]")
        nombres_eq = request.POST.getlist("equipo[]")
        tipos_eq = request.POST.getlist("tipo_equipo[]")

        total_e = max(len(equipo_keys), len(nombres_eq), len(tipos_eq))
        for i in range(total_e):
            key = str(equipo_keys[i]).strip() if i < len(equipo_keys) else ""
            nombre_equipo = (nombres_eq[i].strip() if i < len(nombres_eq) and nombres_eq[i] else "")
            tipo_equipo_id = str(tipos_eq[i]).strip() if i < len(tipos_eq) else ""

            if not nombre_equipo and not tipo_equipo_id and not key:
                continue

            tipo_obj = None
            if tipo_equipo_id.isdigit():
                tipo_obj = TipoEquipo.objects.filter(id=int(tipo_equipo_id)).first()

            if not nombre_equipo and not tipo_obj:
                continue

            eq = Equipo.objects.create(cliente=cliente, nombre=nombre_equipo, tipo=tipo_obj)

            for var, _lbl in VARIABLES_AGUA_CHOICES:
                min_val_raw = _post_get_any(request, f"min_{var}_{key}", f"min_{var}_{eq.id}")
                max_val_raw = _post_get_any(request, f"max_{var}_{key}", f"max_{var}_{eq.id}")

                vmin = _to_float(min_val_raw)
                vmax = _to_float(max_val_raw)

                if vmin is None and vmax is None:
                    continue

                AnalisisAguaDetalle.objects.update_or_create(
                    equipo=eq,
                    variable=var,
                    fecha=hoy,
                    defaults={"min_val": vmin, "max_val": vmax},
                )

    return redirect("editar_cliente", cliente_id=cliente.id)


# ============================================================
# EDITAR CLIENTE
# ============================================================

@login_required
def editar_cliente(request, cliente_id):
    from InfoClientes.models import (
        Clientes, Provincia, Zona, TipoCliente, SectorIndustrial,
        Contacto, Equipo, TipoEquipo,
        VARIABLES_AGUA_CHOICES, AnalisisAguaDetalle
    )

    cliente = get_object_or_404(Clientes, pk=cliente_id)

    if request.method == "POST":
        hoy = date.today()

        with transaction.atomic():
            cliente.nombre = request.POST.get("nombre_comercial", cliente.nombre).strip() or cliente.nombre
            cliente.ruc = request.POST.get("ruc", cliente.ruc)
            cliente.ciudad = request.POST.get("ciudad", cliente.ciudad)
            cliente.direccion = request.POST.get("direccion", cliente.direccion)

            prov_id = (request.POST.get("provincia") or "").strip()
            zona_id = (request.POST.get("zona_industrial") or request.POST.get("zona") or "").strip()
            tipo_id = (request.POST.get("tipo_cliente") or "").strip()
            sector_id = (request.POST.get("sector_industrial") or "").strip()

            _debug("EDIT_CLIENTE provincia=%r zona=%r tipo=%r sector=%r", prov_id, zona_id, tipo_id, sector_id)

            if prov_id.isdigit():
                cliente.provincia_id = int(prov_id)
            if zona_id.isdigit():
                cliente.zona_id = int(zona_id)
            if tipo_id.isdigit():
                cliente.tipo_cliente_id = int(tipo_id)
            if sector_id.isdigit():
                cliente.sector_industrial_id = int(sector_id)

            if "logo_empresa" in request.FILES:
                cliente.logo = request.FILES["logo_empresa"]

            if hasattr(cliente, "modificado_por") and request.user.is_authenticated:
                cliente.modificado_por = request.user

            cliente.save()

            # Contactos: reemplazo total
            Contacto.objects.filter(cliente=cliente).delete()

            nombres = request.POST.getlist("nombre[]")
            cargos = request.POST.getlist("cargo[]")
            telefonos = request.POST.getlist("telefono[]")
            emails = request.POST.getlist("email_contacto[]")

            total_c = max(len(nombres), len(cargos), len(telefonos), len(emails))
            for i in range(total_c):
                n = (nombres[i].strip() if i < len(nombres) and nombres[i] else "")
                c = (cargos[i].strip() if i < len(cargos) and cargos[i] else "")
                t = (telefonos[i].strip() if i < len(telefonos) and telefonos[i] else "")
                e = (emails[i].strip() if i < len(emails) and emails[i] else "")
                if not (n or c or t or e):
                    continue
                Contacto.objects.create(cliente=cliente, nombre=n, cargo=c, telefono=t, email=e)

            # Equipos eliminados
            for did in request.POST.getlist("equipo_delete_id[]"):
                did = str(did).strip()
                if did.isdigit():
                    Equipo.objects.filter(id=int(did), cliente=cliente).delete()

            # Equipos + análisis
            equipo_keys = request.POST.getlist("equipo_id[]")
            nombres_eq = request.POST.getlist("equipo[]")
            tipos_eq = request.POST.getlist("tipo_equipo[]")

            total_e = max(len(equipo_keys), len(nombres_eq), len(tipos_eq))
            for i in range(total_e):
                key = str(equipo_keys[i]).strip() if i < len(equipo_keys) else ""
                nombre_equipo = (nombres_eq[i].strip() if i < len(nombres_eq) and nombres_eq[i] else "")
                tipo_equipo_id = str(tipos_eq[i]).strip() if i < len(tipos_eq) else ""

                if not nombre_equipo and not tipo_equipo_id and not key:
                    continue

                tipo_obj = None
                if tipo_equipo_id.isdigit():
                    tipo_obj = TipoEquipo.objects.filter(id=int(tipo_equipo_id)).first()

                if key.isdigit():
                    eq = Equipo.objects.filter(id=int(key), cliente=cliente).first()
                    if not eq:
                        continue
                    if nombre_equipo:
                        eq.nombre = nombre_equipo
                    eq.tipo = tipo_obj
                    if hasattr(eq, "modificado_por") and request.user.is_authenticated:
                        eq.modificado_por = request.user
                    eq.save()
                else:
                    if not nombre_equipo and not tipo_obj:
                        continue
                    eq = Equipo.objects.create(cliente=cliente, nombre=nombre_equipo, tipo=tipo_obj)

                for var, _lbl in VARIABLES_AGUA_CHOICES:
                    min_val_raw = _post_get_any(request, f"min_{var}_{key}", f"min_{var}_{eq.id}")
                    max_val_raw = _post_get_any(request, f"max_{var}_{key}", f"max_{var}_{eq.id}")

                    vmin = _to_float(min_val_raw)
                    vmax = _to_float(max_val_raw)

                    if vmin is None and vmax is None:
                        continue

                    AnalisisAguaDetalle.objects.update_or_create(
                        equipo=eq,
                        variable=var,
                        fecha=hoy,
                        defaults={"min_val": vmin, "max_val": vmax},
                    )

        return redirect("editar_cliente", cliente_id=cliente.id)

    # GET
    provincias = Provincia.objects.all().order_by("nombre")
    zonas = Zona.objects.all().order_by("nombre")
    tipos_cliente = TipoCliente.objects.all().order_by("nombre")
    sectores = SectorIndustrial.objects.all().order_by("nombre")
    tipos_equipo = TipoEquipo.objects.all().order_by("nombre")

    contactos = Contacto.objects.filter(cliente=cliente).order_by("id")
    equipos = Equipo.objects.filter(cliente=cliente).select_related("tipo").order_by("id")

    labels = dict(VARIABLES_AGUA_CHOICES)

    equipos_ctx = []
    for e in equipos:
        detalles = AnalisisAguaDetalle.objects.filter(equipo=e).order_by("-fecha")
        ult = {}
        for d in detalles:
            if d.variable not in ult:
                ult[d.variable] = d

        analisis_rows = []
        for var, _lbl in VARIABLES_AGUA_CHOICES:
            d = ult.get(var)
            analisis_rows.append({
                "var": var,
                "label": labels.get(var, var),
                "min": d.min_val if d else None,
                "max": d.max_val if d else None,
            })

        equipos_ctx.append({"obj": e, "analisis": analisis_rows})

    ctx = _clientes_list_context(request)
    ctx.update({
        "cliente": cliente,
        "provincias": provincias,
        "zonas": zonas,
        "tipos_cliente": tipos_cliente,
        "sectores": sectores,
        "tipos_equipo": tipos_equipo,
        "contactos": contactos,
        "equipos_ctx": equipos_ctx,
        "CAN_VIEW_FULL": _is_admin_user(request.user),
    })

    return render(request, "ProyectoWebApp/editar_cliente.html", ctx)


# ============================================================
# OTRAS SECCIONES
# ============================================================

@login_required
def ingreso_datos(request):
    delegate = _safe_import("IngresoDatos.views.ingreso_datos")
    if delegate:
        return delegate(request)
    return HttpResponse("ingreso_datos no implementada aún.", content_type="text/plain; charset=utf-8", status=501)


@login_required
def generacion_reportes(request):
    ctx = _clientes_list_context(request, include_list=True, per_page=10)
    return _safe_render(
        request,
        "Reportes/reportes_lista_clientes.html",
        ctx,
        "No se pudo renderizar Reportes/reportes_lista_clientes.html.",
    )


@login_required
def datos_historicos(request):
    ctx = _clientes_list_context(request, include_list=True, per_page=10)
    return render(request, "DatosGrafica/datos_historicos.html", ctx)


@login_required
def planificacion(request):
    delegate = (
        _safe_import("Planificacion.views.planificacion")
        or _safe_import("ProyectoWebApp.planificacion.views.planificacion")
    )
    if delegate:
        return delegate(request)
    return HttpResponse("planificacion no implementada aún.", content_type="text/plain; charset=utf-8", status=501)


# ============================================================
# REPORTE CLIENTE (PDF + opcional enviar por correo)
# ============================================================

@login_required
def reporte_cliente(request, cliente_id: int):
    from InfoClientes.models import Clientes

    cliente = get_object_or_404(Clientes, pk=cliente_id)

    delegate = (
        _safe_import("Reportes.views.reporte_cliente")
        or _safe_import("Reportes.views.reporte_cliente_view")
    )
    if not delegate:
        return HttpResponse(
            "La vista 'reporte_cliente' aún no está implementada en Reportes.views.",
            content_type="text/plain; charset=utf-8",
            status=501,
        )

    resp = delegate(request, cliente_id)

    send_flag = (request.GET.get("send") or "").strip()
    if send_flag not in ("1", "true", "True", "si", "SI", "yes", "YES"):
        return resp

    if not isinstance(resp, HttpResponse):
        return HttpResponse(
            "El reporte no devolvió un HttpResponse válido; no se puede adjuntar.",
            content_type="text/plain; charset=utf-8",
            status=500,
        )

    if not _response_is_pdf(resp):
        ctype = resp.get("Content-Type", "")
        return HttpResponse(
            f"El reporte no parece ser PDF (Content-Type={ctype}).",
            content_type="text/plain; charset=utf-8",
            status=500,
        )

    pdf_bytes = resp.content
    if not pdf_bytes:
        return HttpResponse(
            "El PDF llegó vacío; no se puede enviar.",
            content_type="text/plain; charset=utf-8",
            status=500,
        )

    to_emails = _get_recipients_for_cliente(cliente, request)
    if not to_emails:
        return HttpResponse(
            "No hay destinatarios: el cliente no tiene contactos con email y el usuario actual tampoco tiene email.",
            content_type="text/plain; charset=utf-8",
            status=400,
        )

    try:
        subject = f"Reporte Aquaproof - {cliente.nombre} (ID {cliente.id})"
        body = "Adjunto se encuentra el reporte en PDF."
        filename = f"reporte_cliente_{cliente.id}.pdf"
        _send_pdf_email(
            subject=subject,
            body=body,
            to_emails=to_emails,
            pdf_bytes=pdf_bytes,
            filename=filename,
        )
        logger.info("[MAIL] Enviado OK a %s (cliente_id=%s)", to_emails, cliente.id)
    except Exception as e:
        logger.exception("[MAIL] Falló envío cliente_id=%s", cliente.id)
        return HttpResponse(
            f"No se pudo enviar el correo.\n\nERROR: {type(e).__name__}: {e}",
            content_type="text/plain; charset=utf-8",
            status=500,
        )

    return resp