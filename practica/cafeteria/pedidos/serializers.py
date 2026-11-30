"""Lab 14, Ejercicio 8: lo que manda React para pedir (solo ids y cantidades) y cómo se devuelve el pedido."""
from rest_framework import serializers

from .models import DetallePedido, Pago, Pedido


class ItemPedidoSerializer(serializers.Serializer):
    # El navegador solo dice QUÉ y CUÁNTO; el precio lo pone el servidor desde la base de datos
    producto_id = serializers.IntegerField()
    cantidad = serializers.IntegerField(min_value=1, max_value=50)


class CrearPedidoSerializer(serializers.Serializer):
    cliente_id = serializers.IntegerField()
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
