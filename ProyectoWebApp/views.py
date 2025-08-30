from django.shortcuts import render, redirect
from InfoClientes.models import Clientes, Provincia, Ciudad, Zona, TipoCliente, Equipo, AnalisisAgua, SectorIndustrial, TipoEquipo
from itertools import zip_longest
from django.shortcuts import get_object_or_404


# Create your views here.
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

##mostrar en pagina web lo que esta guardado en la base de datos

def informacion_cliente(request):
    # Obtener listas para los selects o filtros
    provincias = Provincia.objects.all().order_by('nombre')
    ciudades = Ciudad.objects.all().order_by('nombre')
    zonas = Zona.objects.all().order_by('nombre')
    tipos_cliente = TipoCliente.objects.all().order_by('nombre')
    sectores = SectorIndustrial.objects.all().order_by('nombre')
    
    clientes = Clientes.objects.all().order_by('nombre')  # Lista de clientes
    equipos = Equipo.objects.all().order_by('nombre')     # Lista de equipos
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
        'equipos': equipos,             # ← **añadir esto**
    }
    return render(request, 'ProyectoWebApp/informacion_cliente.html', context)


### Guardar los datos de información cliente
def create_informacion_cliente(request):
    if request.method == 'POST':
        # Datos generales del cliente
        logo = request.FILES.get('logo_empresa')

        nombre_comercial = request.POST.get('nombre_comercial', '')
        razon_social = request.POST.get('razon_social', '')
        ruc = request.POST.get('ruc', '')
        provincia = request.POST.get('provincia', '')
        ciudad = request.POST.get('ciudad', '')
        direccion = request.POST.get('direccion', '')
        zona_industrial = request.POST.get('zona_industrial', '')
        tipo_cliente = request.POST.get('tipo_cliente', '')
        sector_industrial = request.POST.get('sector_industrial', '')

        # Contactos
        nombres_contacto = request.POST.getlist('nombre[]')
        cargos_contacto = request.POST.getlist('cargo[]')
        telefonos_contacto = request.POST.getlist('telefono[]')
        emails_contacto = request.POST.getlist('email_contacto[]')

        # Datos de equipos
        equipos = request.POST.getlist('equipo[]')
        tipos_equipo = request.POST.getlist('tipo_equipo[]')
        imagenes_equipos = request.FILES.getlist('imagen_equipo[]') 

        from itertools import zip_longest
        equipos_completos = list(zip_longest(equipos, tipos_equipo, imagenes_equipos, fillvalue=None))

        # Variables de análisis de agua
        variables_agua = [
            "alcalinidad_p", "alcalinidad_m", "alcalinidad_carbonatos", "alcalinidad_bicarbonatos",
            "alcalinidad_hidroxidos", "dureza_total", "hierro", "oxigeno_disuelto",
            "sulfito", "fosfato", "posca_residual", "solidos_suspendidos",
            "solidos_totales", "conductividad", "cloruros", "ph",
            "ciclos_concentracion", "purga", "silice", "indice_langellier",
            "nitritos", "turbidez", "transporte_dureza", "transporte_silice"
        ]

        # Debug antes de guardar
        print("Logo:", logo)
        print("Nombre Comercial:", nombre_comercial)
        print("Razón Social:", razon_social)
        print("RUC:", ruc)
        print("Provincia:", provincia)
        print("Ciudad:", ciudad)
        print("Dirección:", direccion)
        print("Zona Industrial:", zona_industrial)
        print("Tipo de Cliente:", tipo_cliente)
        print("Sector Industrial:", sector_industrial)
        print("Contactos:", list(zip(nombres_contacto, cargos_contacto, telefonos_contacto, emails_contacto)))
        print("Equipos:", list(zip(equipos, tipos_equipo)))
        print("Equipos1:", list(zip(equipos, tipos_equipo, imagenes_equipos)))

        # Crear y guardar cliente
        provincia_obj = Provincia.objects.get(id=provincia) if provincia else None
        zona_obj = Zona.objects.get(id=zona_industrial) if zona_industrial else None
        tipo_cliente_obj = TipoCliente.objects.get(id=tipo_cliente) if tipo_cliente else None
        sector_obj = SectorIndustrial.objects.get(id=sector_industrial) if sector_industrial else None

        # Crear y guardar cliente
        # Nota: se usan los nombres de campos correctos según tu modelo Clientes
        cliente = Clientes(
            nombre=nombre_comercial,  # En el modelo se llama 'nombre', usamos el valor de 'nombre_comercial' del formulario
            ruc=ruc,
            provincia=provincia_obj,
            ciudad=ciudad,            # 'ciudad' es CharField, pasamos directamente el texto del formulario
            direccion=direccion,
            zona=zona_obj,
            tipo_cliente=tipo_cliente_obj,
            sector_industrial=sector_obj,
            logo=logo

        )
        cliente.save()

        # Crear y guardar equipos, manteniendo debug
        equipos_instancias = []
        for idx, (nombre_eq, tipo_eq, imagen_eq) in enumerate(equipos_completos, 1):
            equipo = Equipo(
                cliente=cliente,
                nombre=nombre_eq,
                tipo_id=tipo_eq,       # ← usar *_id cuando recibes el id
                imagen=imagen_eq
            )
            equipo.save()
            equipos_instancias.append(equipo)

        # Crear análisis de agua por equipo, manteniendo debug
        analisis_agua = []
        for idx, equipo in enumerate(equipos_instancias, 1):
            equipo_agua = {}
            for var in variables_agua:
                min_val = request.POST.get(f"min_{var}_{idx}", "")
                max_val = request.POST.get(f"max_{var}_{idx}", "")
                equipo_agua[var] = {"min": min_val, "max": max_val}

                # Guardar cada análisis
                if min_val or max_val:
                    analisis = AnalisisAgua(
                        equipo=equipo,
                        variable=var,
                        min_val=min_val or None,
                        max_val=max_val or None
                    )
                    analisis.save()
            analisis_agua.append({
                "equipo": equipo.nombre,
                "tipo": equipo.tipo,
                "imagen": equipo.imagen,
                "analisis": equipo_agua
            })

        # Debug completo de análisis de agua
        for i, a in enumerate(analisis_agua, 1):
            print(f"Análisis de Agua Equipo {i}:", a)

        return redirect('/informacion_cliente/')

    return redirect('/informacion_cliente/')

#######################################

def ingreso_datos(request):
    return render(request, "ProyectoWebApp/ingreso_datos.html")

def generacion_reportes(request):
    return render(request, "ProyectoWebApp/generacion_reportes.html")

def datos_historicos(request):
    return render(request, "ProyectoWebApp/datos_historicos.html")

def planificacion(request):
    return render(request, "ProyectoWebApp/planificacion.html")

def lista_cliente(request):
    clientes = Clientes.objects.all()  # Trae todos los clientes
    return render(request, "ProyectoWebApp/lista_cliente.html", {"clientes": clientes})

def obtener_analisis_variable(equipo_id, variable):
    """
    Retorna un diccionario con los valores 'min' y 'max' de la variable de análisis
    para un equipo específico. Si no existe, devuelve None.
    """
    analisis = AnalisisAgua.objects.filter(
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
        # -----------------------------
        # DATOS DEL CLIENTE
        # -----------------------------
        cliente.nombre = request.POST.get("nombre_comercial", cliente.nombre)
        cliente.ruc = request.POST.get("ruc", cliente.ruc)
        cliente.ciudad = request.POST.get("ciudad", cliente.ciudad)
        cliente.direccion = request.POST.get("direccion", cliente.direccion)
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

        # -----------------------------
        # REEMPLAZAR EQUIPOS + ANÁLISIS
        # -----------------------------
        cliente.equipo_set.all().delete()  # borramos equipos y sus análisis

        equipos = request.POST.getlist("equipo[]")
        tipos_equipo = request.POST.getlist("tipo_equipo[]")
        imagenes_equipos = request.FILES.getlist("imagen_equipo[]")

        from itertools import zip_longest
        equipos_completos = list(zip_longest(equipos, tipos_equipo, imagenes_equipos, fillvalue=None))

        variables_agua = [
            "alcalinidad_p", "alcalinidad_m", "alcalinidad_carbonatos", "alcalinidad_bicarbonatos",
            "alcalinidad_hidroxidos", "dureza_total", "hierro", "oxigeno_disuelto",
            "sulfito", "fosfato", "posca_residual", "solidos_suspendidos",
            "solidos_totales", "conductividad", "cloruros", "ph",
            "ciclos_concentracion", "purga", "silice", "indice_langellier",
            "nitritos", "turbidez", "transporte_dureza", "transporte_silice"
        ]

        # crear equipos
        for idx, (nombre_eq, tipo_eq, imagen_eq) in enumerate(equipos_completos, 1):
            if not nombre_eq:
                continue

            equipo = Equipo.objects.create(
                cliente=cliente,
                nombre=nombre_eq,
                tipo_id=tipo_eq,
                imagen=imagen_eq
            )

            # crear análisis asociados a ese equipo
            for var in variables_agua:
                min_val = request.POST.get(f"min_{var}_{idx}", "")
                max_val = request.POST.get(f"max_{var}_{idx}", "")

                if min_val or max_val:
                    AnalisisAgua.objects.create(
                        equipo=equipo,
                        variable=var,
                        min_val=min_val or None,
                        max_val=max_val or None
                    )

        return redirect("/informacion_cliente/")

    # -----------------------------
    # GET → Renderizar formulario con datos actuales
    # -----------------------------
    context = {
        "cliente": cliente,
        "provincias": Provincia.objects.all(),
        "zonas": Zona.objects.all(),
        "tipos_cliente": TipoCliente.objects.all(),
        "sectores": SectorIndustrial.objects.all(),
        "equipos": cliente.equipo_set.all()
    }
    return render(request, "ProyectoWebApp/editar_cliente.html", context)


