from django.core.management.base import BaseCommand
from InfoClientes.models import Provincia, Ciudad, TipoCliente, Zona, SectorIndustrial

class Command(BaseCommand):
    help = 'Carga datos iniciales: provincias, ciudades, tipos de cliente, zonas y sectores industriales'

    def handle(self, *args, **options):
        # Provincias y ciudades principales
        datos = {
            "Azuay": ["Cuenca"],
            "Bolívar": ["Guaranda"],
            "Cañar": ["Azogues"],
            "Carchi": ["Tulcán"],
            "Chimborazo": ["Riobamba"],
            "Cotopaxi": ["Latacunga"],
            "El Oro": ["Machala"],
            "Esmeraldas": ["Esmeraldas"],
            "Galápagos": ["Puerto Baquerizo Moreno"],
            "Guayas": ["Guayaquil"],
            "Imbabura": ["Ibarra", "Otavalo", "Cotacachi", "Pimampiro", "Atuntaqui", "Urcuquí"],
            "Loja": ["Loja"],
            "Los Ríos": ["Babahoyo"],
            "Manabí": ["Portoviejo", "Manta"],
            "Morona Santiago": ["Macas"],
            "Napo": ["Tena"],
            "Orellana": ["Puerto Francisco de Orellana"],
            "Pastaza": ["Puyo"],
            "Pichincha": ["Quito"],
            "Santa Elena": ["Santa Elena"],
            "Santo Domingo de los Tsáchilas": ["Santo Domingo"],
            "Sucumbíos": ["Nueva Loja"],
            "Tungurahua": ["Ambato"],
            "Zamora Chinchipe": ["Zamora"],
        }

        for prov, ciudades in datos.items():
            provincia, _ = Provincia.objects.get_or_create(provincia=prov)
            for ciudad in ciudades:
                Ciudad.objects.get_or_create(ciudad=ciudad, provincia=provincia)

        # Tipos de cliente
        tipos = ["Tipo A", "Tipo B", "Tipo C"]
        for tipo in tipos:
            TipoCliente.objects.get_or_create(tipo_cliente=tipo)

        # Zonas reales de CNT
        zonas = [
            "COTUCH",
            "GUAYAS CENTRO",
            "GUAYAS DURAN",
            "GUAYAS NORTE",
            "GUAYAS SUR",
            "MANABI",
            "PROVINCIAS DEL NORTE",
            "PROVINCIAS DEL SUR",
            "QUITO CENTRO",
            "QUITO NORESTE",
            "QUITO NOROESTE",
            "QUITO SURESTE",
            "QUITO SUROESTE",
            "SANTA ELENA",
            "SANTO DOMINGO",
            "VALLE DE LOS CHILLOS",
            "VALLE DE TUMBACO",
            "ORIENTE",
        ]

        for z in zonas:
            Zona.objects.get_or_create(nombre=z)

        # Sectores industriales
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
            "TEXTILERA",
        ]

        for sector in sectores:
            SectorIndustrial.objects.get_or_create(sector_industrial=sector)

        self.stdout.write(self.style.SUCCESS('✅ Datos iniciales cargados correctamente'))
