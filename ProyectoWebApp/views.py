from itertools import zip_longest
from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Q
from django.db.models.functions import Lower
from django.core.paginator import Paginator
from django.contrib import messages



# IMPORTA TUS MODELOS (incluye AnalisisAguaDetalle)
from InfoClientes.models import (
    Clientes, Provincia, Ciudad, Zona, TipoCliente,
    Equipo, AnalisisAgua, SectorIndustrial, TipoEquipo,
    AnalisisAguaDetalle,
)

"""
Creación de Vistas del Proyecto:
1. Home
2. Información del Cliente
3. Ingreso de datos
4. Generación de reportes
5. Datos históricos y gráficos
6. Planificación – Cumplimiento
"""

def home(request):
    return render(request, "ProyectoWebApp/home.html")

# Mostrar en página lo que está en la BD
def informacion_cliente(request):
    provincias = Provincia.objects.all().order_by('nombre')
    ciudades = Ciudad.objects.all().order_by('nombre')  # (no usado en template actual, pero ok)
    zonas = Zona.objects.all().order_by('nombre')
    tipos_cliente = TipoCliente.objects.all().order_by('nombre')
    sectores = SectorIndustrial.objects.all().order_by('nombre')

    clientes = Clientes.objects.all().order_by('nombre')  # (no usado en template actual, pero ok)
    equipos = Equipo.objects.all().order_by('nombre')     # se usa en el <select> de “Nombre del Equipo”
    analisis = AnalisisAgua.objects.all().order_by('fecha')  # (no usado, pero ok)
    tipos_equipo = TipoEquipo.objects.all().order_by('nombre')  # se usa en el <select> de Tipo de Equipo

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


# Guardar los datos de información cliente
def create_informacion_cliente(request):
    if request.method == 'POST':

        # === DEBUG ===
        print("\n========== [DEBUG] create_informacion_cliente ==========")
        print("POST keys:", list(request.POST.keys()))
        print("FILES keys:", list(request.FILES.keys()))
        # =====================================================

        # Datos generales del cliente
        logo = request.FILES.get('logo_empresa')

        nombre_comercial = request.POST.get('nombre_comercial', '').strip()
        ruc = request.POST.get('ruc', '').strip()
        provincia = request.POST.get('provincia', '')
        ciudad = request.POST.get('ciudad', '').strip()
        direccion = request.POST.get('direccion', '').strip()
        zona_industrial = request.POST.get('zona_industrial', '')
        tipo_cliente = request.POST.get('tipo_cliente', '')
        sector_industrial = request.POST.get('sector_industrial', '')

        # Contactos
        nombres_contacto = request.POST.getlist('nombre[]')
        cargos_contacto = request.POST.getlist('cargo[]')
        telefonos_contacto = request.POST.getlist('telefono[]')
        emails_contacto = request.POST.getlist('email_contacto[]')

        # Equipos
        equipos = request.POST.getlist('equipo[]')
        tipos_equipo = request.POST.getlist('tipo_equipo[]')
        imagenes_equipos = request.FILES.getlist('imagen_equipo[]')

        # === DEBUG ===
        print("Cliente -> nombre:", nombre_comercial, "| ruc:", ruc, "| provincia_id:", provincia,
              "| ciudad:", ciudad, "| direccion:", direccion, "| zona_id:", zona_industrial,
              "| tipo_cliente_id:", tipo_cliente, "| sector_id:", sector_industrial)
        print("Contactos (nombre, cargo, tel, email):",
              list(zip_longest(nombres_contacto, cargos_contacto, telefonos_contacto, emails_contacto, fillvalue='')))
        print("Equipos (nombres):", equipos)
        print("Tipos equipo (ids):", tipos_equipo)
        print("Imagenes equipos:", [f.name for f in imagenes_equipos] if imagenes_equipos else [])
        # =================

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

        # === DEBUG ===
        print(f"Cliente creado: id={cliente.id}, nombre={cliente.nombre}")
        # ==============

        # Equipos
        equipos_instancias = []
        for idx, (nombre_eq, tipo_eq, imagen_eq) in enumerate(equipos_completos, 1):
            nombre_eq = (nombre_eq or "").strip()
            if not nombre_eq:
                # === DEBUG ===
                print(f"[Equipo #{idx}] vacío, se omite.")
                # ==============
                continue

            tipo_id = int(tipo_eq) if tipo_eq else None

            equipo = Equipo.objects.create(
                cliente=cliente,
                nombre=nombre_eq,
                tipo_id=tipo_id,
                imagen=imagen_eq or None
            )
            equipos_instancias.append(equipo)

            # === DEBUG (AÑADIDO) ===
            print(f"[Equipo #{idx}] creado -> id={equipo.id}, nombre={equipo.nombre}, tipo_id={tipo_id}, imagen={'sí' if imagen_eq else 'no'}")
            # =======================

        # Análisis por equipo (detalle min/max)
        total_detalles = 0  # === DEBUG (AÑADIDO) ===
        for idx, equipo in enumerate(equipos_instancias, 1):
            detalles_equipo = 0  # === DEBUG (AÑADIDO) ===
            for var in variables_agua:
                min_val = request.POST.get(f"min_{var}_{idx}", "")
                max_val = request.POST.get(f"max_{var}_{idx}", "")
                if min_val or max_val:
                    AnalisisAguaDetalle.objects.create(
                        equipo=equipo,
                        variable=var,
                        min_val=min_val or None,
                        max_val=max_val or None
                    )
                    detalles_equipo += 1   # === DEBUG (AÑADIDO) ===
                    total_detalles += 1     # === DEBUG (AÑADIDO) ===
            # === DEBUG (AÑADIDO) ===
            print(f"[Equipo id={equipo.id}] detalles creados: {detalles_equipo}")
            # =======================

        # === DEBUG (AÑADIDO) ===
        print(f"TOTAL detalles AnalisisAguaDetalle creados: {total_detalles}")
        print("=========================================================\n")
        # =======================        

        messages.success(request, "El cliente ha sido creado correctamente.")
        return redirect('lista_cliente')

    # al final de create_informacion_cliente
    return redirect('informacion_cliente')  # en vez de '/informacion_cliente/'

def ingreso_datos(request):
    return render(request, "ProyectoWebApp/ingreso_datos.html")

def generacion_reportes(request):
    return render(request, "ProyectoWebApp/generacion_reportes.html")

def datos_historicos(request):
    return render(request, "ProyectoWebApp/datos_historicos.html")

def planificacion(request):
    return render(request, "ProyectoWebApp/planificacion.html")


def lista_cliente(request):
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

    # Orden alfabético (case-insensitive)
    qs = qs.order_by(Lower('nombre'), 'id')

    # Paginación (10 por página)
    paginator = Paginator(qs, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)  # maneja errores solo

    return render(request, "ProyectoWebApp/lista_cliente.html", {
        "clientes": page_obj,   # iteras sobre page_obj en el template
        "page_obj": page_obj,   # por si quieres usar sus props
        "q": q,                 # para conservar el término de búsqueda
    })





def obtener_analisis_variable(equipo_id, variable):
    analisis = AnalisisAguaDetalle.objects.filter(
        equipo__id=equipo_id,
        variable=variable
    ).first()

    if analisis:
        return {"min": analisis.min_val, "max": analisis.max_val}
    else:
        return {"min": None, "max": None}


# -------------------------------
# EDITAR CLIENTE
# -------------------------------
def editar_cliente(request, cliente_id):
    cliente = get_object_or_404(Clientes, id=cliente_id)

    if request.method == "POST":
        # --- Datos del cliente ---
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

        # --- Reemplazar equipos + análisis (borrado y recreado) ---
        cliente.equipo_set.all().delete()

        equipos = request.POST.getlist("equipo[]")
        tipos_equipo = request.POST.getlist("tipo_equipo[]")
        imagenes_equipos = request.FILES.getlist("imagen_equipo[]")

        equipos_completos = list(zip_longest(equipos, tipos_equipo, imagenes_equipos, fillvalue=None))

        variables_agua = [
            "alcalinidad_p", "alcalinidad_m", "alcalinidad_carbonatos", "alcalinidad_bicarbonatos",
            "alcalinidad_hidroxidos", "dureza_total", "hierro", "oxigeno_disuelto",
            "sulfito", "fosfato", "posca_residual", "solidos_suspendidos",
            "solidos_totales", "conductividad", "cloruros", "ph",
            "ciclos_concentracion", "purga", "silice", "indice_langellier",
            "nitritos", "turbidez", "transporte_dureza", "transporte_silice"
        ]

        for idx, (nombre_eq, tipo_eq, imagen_eq) in enumerate(equipos_completos, 1):
            nombre_eq = (nombre_eq or "").strip()
            if not nombre_eq:
                continue

            tipo_id = int(tipo_eq) if tipo_eq else None

            equipo = Equipo.objects.create(
                cliente=cliente,
                nombre=nombre_eq,
                tipo_id=tipo_id,
                imagen=imagen_eq or None
            )

            for var in variables_agua:
                min_val = request.POST.get(f"min_{var}_{idx}", "")
                max_val = request.POST.get(f"max_{var}_{idx}", "")
                if min_val or max_val:
                    AnalisisAguaDetalle.objects.create(
                        equipo=equipo,
                        variable=var,
                        min_val=min_val or None,
                        max_val=max_val or None
                    )

        # 👇 SIEMPRE se ejecuta (haya o no equipos)
        messages.success(request, "El cliente ha sido actualizado correctamente.")
        return redirect('lista_cliente')

    # GET
    context = {
        "cliente": cliente,
        "provincias": Provincia.objects.all().order_by("nombre"),
        "zonas": Zona.objects.all().order_by("nombre"),
        "tipos_cliente": TipoCliente.objects.all().order_by("nombre"),
        "sectores": SectorIndustrial.objects.all().order_by("nombre"),
        "equipos": cliente.equipo_set.all().order_by("nombre"),
        "tipos_equipo": TipoEquipo.objects.all().order_by("nombre"),
    }
    return render(request, "ProyectoWebApp/editar_cliente.html", context)
