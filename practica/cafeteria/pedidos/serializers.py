"""Lab 14, Ejercicio 8: lo que manda React para pedir (solo ids y cantidades) y cómo se devuelve el pedido."""
from rest_framework import serializers

from catalogo.models import Producto
from .models import DetallePedido, Pago, Pedido


class ItemPedidoSerializer(serializers.Serializer):
    # El navegador solo dice QUÉ y CUÁNTO; el precio lo pone el servidor desde la base de datos.
    # Lab 15: cantidad entre 1 y 20. Un campo "total" o "precio" que llegue en el JSON se ignora (no está declarado).
    producto_id = serializers.IntegerField()
    cantidad = serializers.IntegerField(min_value=1, max_value=20)

    def validate_producto_id(self, producto_id):
        if not Producto.objects.filter(pk=producto_id, activo=True).exists():
            raise serializers.ValidationError('El producto no existe o no está a la venta.')
        return producto_id

    def validate(self, datos):
        # Revisión temprana para dar un 400 claro; la que de verdad protege es el UPDATE con F() de la vista
        producto = Producto.objects.get(pk=datos['producto_id'])
        if producto.stock < datos['cantidad']:
            raise serializers.ValidationError(f'No hay stock suficiente de {producto.nombre}.')
        return datos


class CrearPedidoSerializer(serializers.Serializer):
    # Lab 15: ya no llega cliente_id. El cliente es quien inició sesión (request.user), nunca lo que diga el JSON.
    items = ItemPedidoSerializer(many=True)

    def validate_items(self, items):
        if not items:
            raise serializers.ValidationError('El pedido debe tener al menos un producto.')
        ids = [item['producto_id'] for item in items]
        if len(ids) != len(set(ids)):
            raise serializers.ValidationError('Un producto no se repite: sume la cantidad en una sola línea.')
        return items


class DetallePedidoSerializer(serializers.ModelSerializer):
    producto = serializers.ReadOnlyField(source='producto.nombre')

    class Meta:
        model = DetallePedido
        fields = ['producto', 'cantidad', 'precio_unitario', 'subtotal']


class PagoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Pago
        fields = ['id', 'monto', 'metodo', 'estado', 'referencia', 'fecha']


class PedidoSerializer(serializers.ModelSerializer):
    cliente = serializers.ReadOnlyField(source='cliente.nombre')
    detalles = DetallePedidoSerializer(many=True, read_only=True)
    pagos = PagoSerializer(many=True, read_only=True)

    class Meta:
        model = Pedido
        fields = ['id', 'cliente', 'fecha', 'estado', 'total', 'detalles', 'pagos']
