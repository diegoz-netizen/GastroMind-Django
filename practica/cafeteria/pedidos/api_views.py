"""Lab 14, Ejercicio 8: registrar un pedido con reglas de negocio y pagarlo (pago simulado).

Reglas que solo puede cumplir el servidor (el navegador se puede alterar):
- el precio sale de la base de datos, no del JSON que manda React;
- el stock se descuenta con F() en la misma sentencia UPDATE (sin leer, restar y guardar: dos compras a la vez
  no venden la última unidad dos veces);
- todo va en transaction.atomic(): si un producto no alcanza, no se guarda nada (ni el pedido ni el descuento);
- el total lo calcula Django.
"""
import uuid
from decimal import Decimal

from django.db import transaction
from django.db.models import F
from rest_framework import status, viewsets
from rest_framework.decorators import api_view
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from catalogo.models import Producto
from .models import Cliente, DetallePedido, Pago, Pedido
from .serializers import CrearPedidoSerializer, PedidoSerializer


def pedidos_visibles(usuario, consulta):
    """Un cliente solo ve sus pedidos; el administrador (is_staff) ve todos."""
    return consulta if usuario.is_staff else consulta.filter(cliente__usuario=usuario)


class SinStock(Exception):
    """Se lanza dentro de la transacción para deshacerla entera."""


@api_view(['POST'])
def crear_pedido(request):
    """POST /api/crear-pedido/  {"items": [{"producto_id": 2, "cantidad": 3}]}  → 201 o 400 (requiere token)."""
    entrada = CrearPedidoSerializer(data=request.data)
    entrada.is_valid(raise_exception=True)
    datos = entrada.validated_data

    # Lab 15: el dueño del pedido lo decide el servidor con el usuario del token (si no, un cliente podría pedir a nombre de otro)
    cliente = Cliente.objects.filter(usuario=request.user).first()
    if cliente is None:
        return Response({'detail': 'Este usuario no tiene un cliente asociado.'}, status=status.HTTP_403_FORBIDDEN)

    try:
        with transaction.atomic():
            pedido = Pedido.objects.create(cliente=cliente)
            total = Decimal('0')
            for item in datos['items']:
                producto = Producto.objects.filter(pk=item['producto_id'], activo=True).first()
                if producto is None:
                    raise SinStock(f'El producto {item["producto_id"]} no existe o no está a la venta.')
                # UPDATE ... SET stock = stock - cantidad WHERE id = ... AND stock >= cantidad
                vendidos = (Producto.objects.filter(pk=producto.pk, stock__gte=item['cantidad'])
                            .update(stock=F('stock') - item['cantidad']))
                if vendidos == 0:
                    raise SinStock(f'No hay stock suficiente de {producto.nombre}.')
                subtotal = producto.precio * item['cantidad']
                DetallePedido.objects.create(pedido=pedido, producto=producto, cantidad=item['cantidad'],
                                             precio_unitario=producto.precio, subtotal=subtotal)
                total += subtotal
            pedido.total = total
            pedido.save(update_fields=['total'])
    except SinStock as error:
        # La transacción se deshizo: el stock quedó como estaba y no existe el pedido
        return Response({'detail': str(error)}, status=status.HTTP_400_BAD_REQUEST)

    return Response(PedidoSerializer(pedido).data, status=status.HTTP_201_CREATED)


@api_view(['POST'])
def pagar_pedido(request, pk):
    """POST /api/pedidos/<id>/pagar/  {"metodo": "TARJETA"}  → pago SIMULADO (la pasarela real va en la Semana 16)."""
    with transaction.atomic():
        # Lab 15: se busca solo entre los pedidos del usuario (el administrador ve todos): el ajeno da 404, no datos
        pedido = pedidos_visibles(request.user, Pedido.objects.select_for_update()).filter(pk=pk).first()
        if pedido is None:
            return Response({'detail': 'No existe ese pedido.'}, status=status.HTTP_404_NOT_FOUND)
        if pedido.estado != Pedido.Estado.PENDIENTE:
            return Response({'detail': f'El pedido está {pedido.estado}: solo se paga uno PENDIENTE.'},
                            status=status.HTTP_409_CONFLICT)
        metodo = request.data.get('metodo', Pago.Metodo.TARJETA)
        if metodo not in Pago.Metodo.values:
            return Response({'metodo': [f'Debe ser {", ".join(Pago.Metodo.values)}.']}, status=status.HTTP_400_BAD_REQUEST)
        # En la Semana 16 aquí se llama a la pasarela (Culqi, Niubiz, Mercado Pago): ella cobra y devuelve la referencia
        Pago.objects.create(pedido=pedido, monto=pedido.total, metodo=metodo, estado=Pago.Estado.APROBADO,
                            referencia=f'SIM-{uuid.uuid4().hex[:10].upper()}')
        pedido.estado = Pedido.Estado.PAGADO
        pedido.save(update_fields=['estado'])
    return Response(PedidoSerializer(pedido).data)


class PedidoViewSet(viewsets.ReadOnlyModelViewSet):
    """Pedidos con su detalle y sus pagos (solo lectura: se crean con crear_pedido)."""

    permission_classes = [IsAuthenticated]
    serializer_class = PedidoSerializer

    def get_queryset(self):
        consulta = Pedido.objects.select_related('cliente').prefetch_related('detalles__producto', 'pagos')
        return pedidos_visibles(self.request.user, consulta)
