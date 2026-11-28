"""
Ingeniería de menú (rediseño v2): cada platillo de la carta en una matriz de popularidad × margen, con el método
de Kasavana y Smith. Es un análisis sobre lo que Spring registró (platillos servidos) y lo que el Catálogo calcula
(costo por receta, HU-08): Spring anota que se vendieron 40 lomos; aquí se ve si el lomo conviene o no.

- Popular: vendió al menos el 70 % de lo que le tocaría si todos los platillos vendieran igual (total ÷ n × 0,7).
- Rentable: su margen por porción (precio − costo de receta) es mayor o igual al margen promedio ponderado por lo vendido.
- Estrella = popular y rentable; Caballo = popular, poco margen; Rompecabezas = buen margen, se vende poco; Perro = ninguno.
Los platillos sin receta (bebidas embotelladas) no tienen costo calculado: van aparte, en `sin_costo`.
"""
from decimal import Decimal

from django.db.models import Prefetch, Sum
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from catalogo.models import PedidoDetalle, Producto, RecetaDetalle
from catalogo.permissions import EsAdmin
from catalogo.serializers import costo_de
from .comun import pedidos_entre, periodo, soles

FACTOR_POPULARIDAD = Decimal('0.7')

CLASES = {
    ('popular', 'rentable'): ('ESTRELLA', 'Se vende mucho y deja buen margen: mantenerlo y cuidar su calidad.'),
    ('popular', 'poco'): ('CABALLO', 'Se vende mucho pero deja poco: revisar su receta o subir un poco el precio.'),
    ('poco', 'rentable'): ('ROMPECABEZAS', 'Deja buen margen pero se pide poco: recomendarlo o darle mejor lugar en la carta.'),
    ('poco', 'poco'): ('PERRO', 'Se pide poco y deja poco: reemplazarlo o sacarlo de la carta.'),
}


def ingenieria_de_menu(restaurante_id, desde, hasta):
    vendidos = dict(PedidoDetalle.objects
                    .filter(pedido_id__in=pedidos_entre(restaurante_id, desde, hasta).values('id'), estado='SERVIDO')
                    .values('producto_id').annotate(porciones=Sum('cantidad')).values_list('producto_id', 'porciones'))
    productos = (Producto.objects.filter(categoria__restaurante_id=restaurante_id, estado='ACTIVO')
                 .select_related('categoria')
                 .prefetch_related(Prefetch('detalles_receta', queryset=RecetaDetalle.objects.select_related('ingrediente')))
                 .order_by('nombre'))

    con_costo, sin_costo = [], []
    for p in productos:
        costo = costo_de(p) if p.requiere_receta and p.detalles_receta.all() else None
        fila = {'id': p.id, 'nombre': p.nombre, 'categoria': p.categoria.nombre, 'precio': p.precio,
                'vendidos': vendidos.get(p.id, 0)}
        if costo is None:
            sin_costo.append({**fila, 'precio': str(p.precio)})
        else:
            con_costo.append({**fila, 'costo': costo, 'margen': soles(p.precio - costo)})

    total = sum(f['vendidos'] for f in con_costo)
    n = len(con_costo)
    umbral_popularidad = (Decimal(total) / n * FACTOR_POPULARIDAD) if n else Decimal('0')
    if total:
        umbral_margen = soles(sum(f['margen'] * f['vendidos'] for f in con_costo) / total)
    else:
        umbral_margen = soles(sum(f['margen'] for f in con_costo) / n) if n else Decimal('0')

    platillos = []
    for f in con_costo:
        popular = 'popular' if total and f['vendidos'] >= umbral_popularidad else 'poco'
        rentable = 'rentable' if f['margen'] >= umbral_margen else 'poco'
        clase, recomendacion = CLASES[(popular, rentable)]
        platillos.append({
            'id': f['id'], 'nombre': f['nombre'], 'categoria': f['categoria'],
            'precio': str(f['precio']), 'costo': str(f['costo']), 'margen': str(f['margen']),
            'vendidos': f['vendidos'],
            'participacion': str((Decimal(f['vendidos']) * 100 / total).quantize(Decimal('0.1'))) if total else '0.0',
            'margen_total': str(soles(f['margen'] * f['vendidos'])),
            'clase': clase, 'recomendacion': recomendacion,
        })
    orden = {'ESTRELLA': 0, 'CABALLO': 1, 'ROMPECABEZAS': 2, 'PERRO': 3}
    platillos.sort(key=lambda x: (orden[x['clase']], -x['vendidos'], x['nombre']))
    return {
        'desde': desde, 'hasta': hasta,
        'total_vendidos': total,
        'umbral_popularidad': str(umbral_popularidad.quantize(Decimal('0.1'))),
        'umbral_margen': str(umbral_margen),
        'platillos': platillos,
        'sin_costo': sin_costo,
    }


class IngenieriaMenuView(APIView):
    """GET /api/catalogo/reportes/menu/?desde=&hasta=   Solo ADMINISTRADOR."""

    permission_classes = [IsAuthenticated, EsAdmin]

    def get(self, request):
        desde, hasta = periodo(request)
        return Response(ingenieria_de_menu(request.user.restaurante_id, desde, hasta))
