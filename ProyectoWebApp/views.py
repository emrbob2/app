from itertools import zip_longest
from collections import defaultdict

from django.apps import apps
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.db.models.functions import Lower
from django.shortcuts import render, redirect, get_object_or_404

from InfoClientes.models import (
    Clientes, Provincia, Ciudad, Zona, TipoCliente,
    Equipo, AnalisisAgua, SectorIndustrial, TipoEquipo,
    AnalisisAguaDetalle,
)

# ===== Detección *robusta* del modelo de Contacto y su FK a Clientes =====
def autodetect_contact_model():
    """
    Escanea TODOS los modelos en InfoClientes y devuelve:
      (modelo_contacto, nombre_fk_hacia_Clientes, nombres_campos_texto)
    donde nombres_campos_texto es un dict como:
      {"nombre": "nombre", "cargo": "cargo", "telefono": "telefono", "email": "email"}
    Sólo exige que exista la FK a Clientes; los campos de texto son opcionales.
    """
    try:
        info_app = apps.get_app_config("InfoClientes")
    except Exception as e:
        print("[BOOT] No se pudo obtener app InfoClientes:", e)
        return None, None, {}

    candidatos = []
    for Model in info_app.get_models():
        fk_name = None
        # buscar FK que apunte a Clientes
        for f in Model._meta.fields:
            if getattr(f, "is_relation", False) and getattr(f, "many_to_one", False) and f.related_model is Clientes:
                fk_name = f.name
                break
        if not fk_name:
            continue

        # mapear posibles campos de texto (no obligatorios todos)
        field_names = {f.name for f in Model._meta.get_fields()}
        mapa = {}
        for key in ("nombre", "cargo", "telefono", "email"):
            if key in field_names:
                mapa[key] = key
        candidatos.append((Model, fk_name, mapa))

    # Elegimos el más "rico" (más campos de texto encontrados)
    if candidatos:
        candidatos.sort(key=lambda t: len(t[2]), reverse=True)
        elegido = candidatos[0]
        print("[BOOT] Contact model detectado:",
              getattr(elegido[0], "__name__", None),
              "| FK:", elegido[1],
              "| campos:", list(elegido[2].keys()))
        return elegido
    else:
        print("[BOOT] No se detectó ningún modelo de contactos con FK a Clientes.")
        return None, None, {}

CONTACT_MODEL, CONTACT_FK, CONTACT_FIELDS = autodetect_contact_model()
# =======================================================================

def to_num(val):
    if val is None:
        return None
    s = str(val).strip()
    if s == "" or s.lower() == "none":
        return None
    try:
        return float(s)
    except ValueError:
        return None


def home(request):
    return render(request, "ProyectoWebApp/home.html")


def informacion_cliente(request):
    provincias = Provincia.objects.all().order_by('nombre')
    ciudades = Ciudad.objects.all().order_by('nombre')
    zonas = Zona.objects.all().order_by('nombre')
    tipos_cliente = TipoCliente.objects.all().order_by('nombre')
    sectores = SectorIndustrial.objects.all().order_by('nombre')

    clientes = Clientes.objects.all().order_by('nombre')
    equipos = Equipo.objects.all().order_by('nombre')
    analisis = AnalisisAgua.objects.all().order_by('fecha')
    tipos_equipo = TipoEquipo.objects.all().order_by('nombre')

    context = {
        'provincias': provincias,
        'ciudades': ciudades,
        'zonas': zonas,
        'tipos_cliente': tipos_cliente,
        'sectores': sectores,
        'clientes': clientes,
        'tipos_equipo': tipos_equipo,
        'analisis': analisis,
        'equipos': equipos,
    }
    return render(request, 'ProyectoWebApp/informacion_cliente.html', context)


def create_informacion_cliente(request):
    if request.method == 'POST':
        print("\n========== [DEBUG] create_informacion_cliente ==========")
        print("POST keys:", list(request.POST.keys()))
        print("FILES keys:", list(request.FILES.keys()))

        logo = request.FILES.get('logo_empresa')

        nombre_comercial = request.POST.get('nombre_comercial', '').strip()
        ruc = request.POST.get('ruc', '').strip()
        provincia = request.POST.get('provincia', '')
        ciudad = request.POST.get('ciudad', '').strip()
        direccion = request.POST.get('direccion', '').strip()
        zona_industrial = request.POST.get('zona_industrial', '')
        tipo_cliente = request.POST.get('tipo_cliente', '')
        sector_industrial = request.POST.get('sector_industrial', '')

        print("Cliente ->", dict(nombre=nombre_comercial, ruc=ruc, provincia=provincia,
                                 ciudad=ciudad, direccion=direccion, zona=zona_industrial,
                                 tipo_cliente=tipo_cliente, sector=sector_industrial))

        # Contactos
        nombres_contacto = request.POST.getlist('nombre[]')
        cargos_contacto = request.POST.getlist('cargo[]')
        telefonos_contacto = request.POST.getlist('telefono[]')
        emails_contacto = request.POST.getlist('email_contacto[]')
        print("Contactos recibidos:", list(zip_longest(nombres_contacto, cargos_contacto, telefonos_contacto, emails_contacto, fillvalue='')))

        # Equipos
        equipos = request.POST.getlist('equipo[]')
        tipos_equipo = request.POST.getlist('tipo_equipo[]')
        imagenes_equipos = request.FILES.getlist('imagen_equipo[]')
        print("Equipos:", equipos)
        print("Tipos equipo:", tipos_equipo)
        print("Imagenes equipos:", [f.name for f in imagenes_equipos] if imagenes_equipos else [])

        equipos_completos = list(zip_longest(equipos, tipos_equipo, imagenes_equipos, fillvalue=None))

        variables_agua = [
            "alcalinidad_p","alcalinidad_m","alcalinidad_carbonatos","alcalinidad_bicarbonatos",
            "alcalinidad_hidroxidos","dureza_total","hierro","oxigeno_disuelto",
            "sulfito","fosfato","posca_residual","solidos_suspendidos",
            "solidos_totales","conductividad","cloruros","ph",
            "ciclos_concentracion","purga","silice","indice_langellier",
            "nitritos","turbidez","transporte_dureza","transporte_silice"
        ]

        provincia_obj = Provincia.objects.get(id=provincia) if provincia else None
        zona_obj = Zona.objects.get(id=zona_industrial) if zona_industrial else None
        tipo_cliente_obj = TipoCliente.objects.get(id=tipo_cliente) if tipo_cliente else None
        sector_obj = SectorIndustrial.objects.get(id=sector_industrial) if sector_industrial else None

        cliente = Clientes(
            nombre=nombre_comercial,
            ruc=ruc,
            provincia=provincia_obj,
            ciudad=ciudad,
            direccion=direccion,
            zona=zona_obj,
            tipo_cliente=tipo_cliente_obj,
            sector_industrial=sector_obj,
            logo=logo
        )
        cliente.save()
        print(f"[OK] Cliente creado id={cliente.id}")

        # Contactos (crear) — sólo si detectamos un modelo
        contactos_creados = 0
        if CONTACT_MODEL and CONTACT_FK:
            for nom, cargo, tel, email in zip_longest(
                nombres_contacto, cargos_contacto, telefonos_contacto, emails_contacto, fillvalue=""
            ):
                nom = (nom or "").strip()
                cargo = (cargo or "").strip()
                tel = (tel or "").strip()
                email = (email or "").strip()
                if nom or cargo or tel or email:
                    payload = {CONTACT_FK: cliente}
                    if "nombre" in CONTACT_FIELDS:   payload["nombre"] = nom
                    if "cargo" in CONTACT_FIELDS:    payload["cargo"] = cargo
                    if "telefono" in CONTACT_FIELDS: payload["telefono"] = tel
                    if "email" in CONTACT_FIELDS:    payload["email"] = email
                    CONTACT_MODEL.objects.create(**payload)
                    contactos_creados += 1
        print(f"[OK] Contactos creados: {contactos_creados}")

        # Equipos
        equipos_instancias = []
        for idx, (nombre_eq, tipo_eq, imagen_eq) in enumerate(equipos_completos, 1):
            nombre_eq = (nombre_eq or "").strip()
            if not nombre_eq:
                print(f"[Equipo #{idx}] vacío, se omite.")
                continue
            tipo_id = int(tipo_eq) if tipo_eq else None
            equipo = Equipo.objects.create(
                cliente=cliente,
                nombre=nombre_eq,
                tipo_id=tipo_id,
                imagen=imagen_eq or None
            )
            equipos_instancias.append(equipo)
            print(f"[Equipo #{idx}] creado -> id={equipo.id}, nombre={equipo.nombre}, tipo_id={tipo_id}, imagen={'sí' if imagen_eq else 'no'}")

        # Análisis por equipo
        total_detalles = 0
        for idx, equipo in enumerate(equipos_instancias, 1):
            detalles_equipo = 0
            for var in variables_agua:
                min_val = to_num(request.POST.get(f"min_{var}_{idx}", ""))
                max_val = to_num(request.POST.get(f"max_{var}_{idx}", ""))
                if min_val is not None or max_val is not None:
                    AnalisisAguaDetalle.objects.create(
                        equipo=equipo, variable=var, min_val=min_val, max_val=max_val
                    )
                    detalles_equipo += 1
                    total_detalles += 1
            print(f"[Equipo id={equipo.id}] detalles creados: {detalles_equipo}")
        print(f"[OK] TOTAL detalles AnalisisAguaDetalle: {total_detalles}")
        print("=========================================================\n")

        messages.success(request, "El cliente ha sido creado correctamente.")
        return redirect('lista_cliente')

    return redirect('informacion_cliente')


def ingreso_datos(request):
    return render(request, "ProyectoWebApp/ingreso_datos.html")


def generacion_reportes(request):
    return render(request, "ProyectoWebApp/generacion_reportes.html")


def datos_historicos(request):
    return render(request, "ProyectoWebApp/datos_historicos.html")


def planificacion(request):
    return render(request, "ProyectoWebApp/planificacion.html")


def _clientes_list_context(request):
    q = request.GET.get('q', '').strip()

    qs = (Clientes.objects
          .select_related('provincia','zona','tipo_cliente','sector_industrial'))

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

    print(f"[DEBUG lista_cliente] q={q!r} | count={qs.count()}")

    paginator = Paginator(qs, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # 👇 DEVUELVE DICCIONARIO (NO render)
    return {
        "clientes": page_obj,
        "page_obj": page_obj,
        "q": q,
    }


def obtener_analisis_variable(equipo_id, variable):
    analisis = AnalisisAguaDetalle.objects.filter(
        equipo__id=equipo_id, variable=variable
    ).first()
    if analisis:
        return {"min": analisis.min_val, "max": analisis.max_val}
    else:
        return {"min": None, "max": None}


def editar_cliente(request, cliente_id):
    cliente = get_object_or_404(Clientes, id=cliente_id)

    if request.method == "POST":
        print("\n========== [DEBUG] editar_cliente POST ==========")
        print("POST keys:", list(request.POST.keys()))
        print("FILES keys:", list(request.FILES.keys()))

        cliente.nombre = request.POST.get("nombre_comercial", cliente.nombre).strip() or cliente.nombre
        cliente.ruc = request.POST.get("ruc", cliente.ruc).strip() or cliente.ruc
        cliente.ciudad = request.POST.get("ciudad", cliente.ciudad).strip() or cliente.ciudad
        cliente.direccion = request.POST.get("direccion", cliente.direccion).strip() or cliente.direccion
        cliente.logo = request.FILES.get("logo_empresa", cliente.logo)

        provincia = request.POST.get("provincia")
        if provincia:
            cliente.provincia = Provincia.objects.get(id=provincia)

        zona = request.POST.get("zona_industrial")
        if zona:
            cliente.zona = Zona.objects.get(id=zona)

        tipo_cliente = request.POST.get("tipo_cliente")
        if tipo_cliente:
            cliente.tipo_cliente = TipoCliente.objects.get(id=tipo_cliente)

        sector = request.POST.get("sector_industrial")
        if sector:
            cliente.sector_industrial = SectorIndustrial.objects.get(id=sector)

        cliente.save()
        print(f"[OK] Cliente actualizado id={cliente.id}")

        # Contactos (reemplazar si detectamos el modelo)
        if CONTACT_MODEL and CONTACT_FK:
            deleted = CONTACT_MODEL.objects.filter(**{CONTACT_FK: cliente}).delete()
            print(f"[Contactos] eliminados: {deleted}")
            nombres_contacto = request.POST.getlist('nombre[]')
            cargos_contacto = request.POST.getlist('cargo[]')
            telefonos_contacto = request.POST.getlist('telefono[]')
            emails_contacto = request.POST.getlist('email_contacto[]')

            creados = 0
            for nom, cargo, tel, email in zip_longest(
                nombres_contacto, cargos_contacto, telefonos_contacto, emails_contacto, fillvalue=""
            ):
                nom = (nom or "").strip()
                cargo = (cargo or "").strip()
                tel = (tel or "").strip()
                email = (email or "").strip()
                if nom or cargo or tel or email:
                    payload = {CONTACT_FK: cliente}
                    if "nombre" in CONTACT_FIELDS:   payload["nombre"] = nom
                    if "cargo" in CONTACT_FIELDS:    payload["cargo"] = cargo
                    if "telefono" in CONTACT_FIELDS: payload["telefono"] = tel
                    if "email" in CONTACT_FIELDS:    payload["email"] = email
                    CONTACT_MODEL.objects.create(**payload)
                    creados += 1
            print(f"[Contactos] creados: {creados}")
        else:
            print("[WARN] No hay modelo de contactos detectado; se omite manejo de contactos.")

        # Reemplazar equipos
        deleted_eq = cliente.equipo_set.all().delete()
        print(f"[Equipos] eliminados: {deleted_eq}")

        equipos = request.POST.getlist("equipo[]")
        tipos_equipo = request.POST.getlist("tipo_equipo[]")
        imagenes_equipos = request.FILES.getlist("imagen_equipo[]")
        print("Equipos nuevos:", equipos)
        print("Tipos equipo nuevos:", tipos_equipo)
        print("Imagenes equipos nuevas:", [f.name for f in imagenes_equipos] if imagenes_equipos else [])
        equipos_completos = list(zip_longest(equipos, tipos_equipo, imagenes_equipos, fillvalue=None))

        variables_agua = [
            "alcalinidad_p","alcalinidad_m","alcalinidad_carbonatos","alcalinidad_bicarbonatos",
            "alcalinidad_hidroxidos","dureza_total","hierro","oxigeno_disuelto",
            "sulfito","fosfato","posca_residual","solidos_suspendidos",
            "solidos_totales","conductividad","cloruros","ph",
            "ciclos_concentracion","purga","silice","indice_langellier",
            "nitritos","turbidez","transporte_dureza","transporte_silice"
        ]

        total_eq_creados = 0
        total_detalles = 0
        for idx, (nombre_eq, tipo_eq, imagen_eq) in enumerate(equipos_completos, 1):
            nombre_eq = (nombre_eq or "").strip()
            if not nombre_eq:
                print(f"[Equipo #{idx}] vacío, se omite.")
                continue
            tipo_id = int(tipo_eq) if tipo_eq else None
            equipo = Equipo.objects.create(
                cliente=cliente, nombre=nombre_eq, tipo_id=tipo_id, imagen=imagen_eq or None
            )
            total_eq_creados += 1
            detalles_equipo = 0
            for var in variables_agua:
                min_raw = request.POST.get(f"min_{var}_{idx}", "")
                max_raw = request.POST.get(f"max_{var}_{idx}", "")
                min_val = to_num(min_raw)
                max_val = to_num(max_raw)
                if min_val is not None or max_val is not None:
                    AnalisisAguaDetalle.objects.create(
                        equipo=equipo, variable=var, min_val=min_val, max_val=max_val
                    )
                    detalles_equipo += 1
                    total_detalles += 1
            print(f"[Equipo nuevo id={equipo.id}] '{equipo.nombre}' detalles creados: {detalles_equipo}")
        print(f"[OK] Equipos creados: {total_eq_creados} | Detalles creados: {total_detalles}")
        print("=========================================================\n")

        messages.success(request, "El cliente ha sido actualizado correctamente.")
        return redirect('lista_cliente')

    # GET
    print(f"\n========== [DEBUG] editar_cliente GET (id={cliente.id}) ==========")
    variables_agua = [
        "alcalinidad_p","alcalinidad_m","alcalinidad_carbonatos","alcalinidad_bicarbonatos",
        "alcalinidad_hidroxidos","dureza_total","hierro","oxigeno_disuelto",
        "sulfito","fosfato","posca_residual","solidos_suspendidos",
        "solidos_totales","conductividad","cloruros","ph",
        "ciclos_concentracion","purga","silice","indice_langellier",
        "nitritos","turbidez","transporte_dureza","transporte_silice"
    ]

    labels_agua = {
        "alcalinidad_p": "Alcalinidad P, FENOFTALEÍNA (ppm CaCO3)",
        "alcalinidad_m": "Alcalinidad M, TOTAL (ppm CaCO3)",
        "alcalinidad_carbonatos": "Alcalinidad por CARBONATOS (ppm CaCO3)",
        "alcalinidad_bicarbonatos": "Alcalinidad por BICARBONATOS (ppm CaCO3)",
        "alcalinidad_hidroxidos": "Alcalinidad por HIDRÓXIDOS (ppm CaCO3)",
        "dureza_total": "Dureza Total (ppm CaCO3)",
        "hierro": "Hierro (ppm Fe)",
        "oxigeno_disuelto": "Oxígeno disuelto (ppm CO2)",
        "sulfito": "Sulfito (ppm SO3)",
        "fosfato": "Fosfato (ppm PO4)",
        "posca_residual": "Posca residual (ppm)",
        "solidos_suspendidos": "Sólidos suspendidos (ppm)",
        "solidos_totales": "Sólidos totales disueltos (ppm)",
        "conductividad": "Conductividad (μS/cm)",
        "cloruros": "Cloruros (ppm Cl)",
        "ph": "pH",
        "ciclos_concentracion": "Ciclos de concentración",
        "purga": "% Purga",
        "silice": "Sílice (ppm SiO2)",
        "indice_langellier": "Índice de Langelier",
        "nitritos": "Nitritos",
        "turbidez": "Turbidez",
        "transporte_dureza": "% Transporte de dureza",
        "transporte_silice": "% Transporte de sílice",
    }

    equipos = list(cliente.equipo_set.all().order_by("nombre"))
    print(f"[GET] equipos={len(equipos)}")

    detalles = AnalisisAguaDetalle.objects.filter(equipo__in=equipos)
    mapa = defaultdict(dict)
    for d in detalles:
        mapa[d.equipo_id][d.variable] = {"min": d.min_val, "max": d.max_val}
    print(f"[GET] detalles cargados={detalles.count()}")

    equipos_ctx = []
    for idx, eq in enumerate(equipos, start=1):
        analisis_list = []
        for var in variables_agua:
            vals = mapa[eq.id].get(var, {"min": None, "max": None})
            analisis_list.append({
                "var": var,
                "label": labels_agua.get(var, var.replace("_", " ").title()),
                "min": vals["min"],
                "max": vals["max"],
                "idx": idx,
            })
        equipos_ctx.append({
            "obj": eq,
            "idx": idx,
            "analisis": analisis_list,
        })
    print(f"[GET] equipos_ctx construidos={len(equipos_ctx)}")

    contactos = []
    if CONTACT_MODEL and CONTACT_FK:
        contactos = list(CONTACT_MODEL.objects.filter(**{CONTACT_FK: cliente}).order_by("id"))
    print(f"[GET] contactos detectados={len(contactos)} (modelo={getattr(CONTACT_MODEL, '__name__', None)}, fk={CONTACT_FK})")
    print("=========================================================\n")

    context = {
        "cliente": cliente,
        "provincias": Provincia.objects.all().order_by("nombre"),
        "zonas": Zona.objects.all().order_by("nombre"),
        "tipos_cliente": TipoCliente.objects.all().order_by("nombre"),
        "sectores": SectorIndustrial.objects.all().order_by("nombre"),
        "equipos": cliente.equipo_set.all().order_by("nombre"),
        "tipos_equipo": TipoEquipo.objects.all().order_by("nombre"),
        "equipos_ctx": equipos_ctx,
        "contactos": contactos,
    }
    return render(request, "ProyectoWebApp/editar_cliente.html", context)

def lista_cliente(request):
    ctx = _clientes_list_context(request)
    return render(request, "ProyectoWebApp/lista_cliente.html", ctx)

def ingreso_datos(request):
    ctx = _clientes_list_context(request)
    return render(request, "ProyectoWebApp/ingreso_datos.html", ctx)