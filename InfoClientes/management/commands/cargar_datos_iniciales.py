# ProyectoWebApp/management/commands/loaddata_initial.py
from django.core.management.base import BaseCommand
from InfoClientes.models import Provincia, Zona, SectorIndustrial, TipoCliente, Clientes, Equipo, TipoEquipo

class Command(BaseCommand):
    help = 'Carga datos iniciales y equipos genéricos con tipos A-D'

    def handle(self, *args, **options):
        # -------------------
        # Provincias
        # -------------------
        provincias = [
            "Azuay", "Bolívar", "Cañar", "Carchi", "Chimborazo", "Cotopaxi",
            "El Oro", "Esmeraldas", "Galápagos", "Guayas", "Imbabura", "Loja",
            "Los Ríos", "Manabí", "Morona Santiago", "Napo", "Orellana",
            "Pastaza", "Pichincha", "Santa Elena", "Santo Domingo de los Tsáchilas",
            "Sucumbíos", "Tungurahua", "Zamora Chinchipe"
        ]
        for p in provincias:
            Provincia.objects.get_or_create(nombre=p)

        # -------------------
        # Sectores industriales
        # -------------------
        sectores = [
            "ACEITES, GRASAS Y JABONES",
            "AGROINDUSTRIA",
            "ALIMENTOS",
            "CAUCHO",
            "CEMENTO",
            "HIDROCARBUROS",
            "HOSPITALES",
            "HOTELES",
            "INSTITUCIONES",
            "MADERERA",
            "METALMECANICA",
            "OTROS",
            "PAPELERA",
            "PLASTICOS",
            "TEXTILERA"
        ]
        for s in sectores:
            SectorIndustrial.objects.get_or_create(nombre=s)

        # -------------------
        # Tipos de cliente
        # -------------------
        tipos_cliente = ["A", "B", "C"]
        for t in tipos_cliente:
            TipoCliente.objects.get_or_create(nombre=t)

        # -------------------
        # Zonas industriales
        # -------------------
        zonas = [
            "COTUCH", "GUAYAS CENTRO", "GUAYAS DURAN", "GUAYAS NORTE", "GUAYAS SUR",
            "MANABI", "PROVINCIAS DEL NORTE", "PROVINCIAS DEL SUR", "QUITO CENTRO",
            "QUITO NORESTE", "QUITO NOROESTE", "QUITO SURESTE", "QUITO SUROESTE",
            "SANTA ELENA", "SANTO DOMINGO", "VALLE DE LOS CHILLOS",
            "VALLE DE TUMBACO", "ORIENTE"
        ]
        for z in zonas:
            Zona.objects.get_or_create(nombre=z)

        # -------------------
        # Cliente genérico
        # -------------------
        cliente, created = Clientes.objects.get_or_create(
            nombre="ClienteGenérico",
            defaults={"ciudad": "CiudadGenérica"}
        )

        # -------------------
        # Equipos genéricos y tipos A-D
        # -------------------
        for i in range(1, 11):
            equipo_nombre = f"Equipo{i}"

            equipo, created = Equipo.objects.get_or_create(
                nombre=equipo_nombre,
                cliente=cliente
            )

            for tipo_letra in ['A', 'B', 'C', 'D']:
                tipo_nombre = f"{equipo_nombre}-Tipo{tipo_letra}"
                tipo, created = TipoEquipo.objects.get_or_create(nombre=tipo_nombre)

                # Asociamos el tipo al equipo si no tiene tipo aún
                if not equipo.tipo:
                    equipo.tipo = tipo
                    equipo.save()

        self.stdout.write(self.style.SUCCESS("Datos iniciales y equipos genéricos creados correctamente."))
