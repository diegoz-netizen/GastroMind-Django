"""Lab 14, Ejercicio 5: el serializer valida lo que llega y convierte el modelo a JSON (y el JSON a modelo)."""
from rest_framework import serializers

from .models import Categoria, Producto


class CategoriaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Categoria
        fields = ['id', 'nombre']


class ProductoSerializer(serializers.ModelSerializer):
    # Solo lectura: el nombre de la categoría para mostrarlo en React sin otra petición
    categoria_nombre = serializers.ReadOnlyField(source='categoria.nombre')

    class Meta:
        model = Producto
        fields = ['id', 'nombre', 'precio', 'stock', 'activo', 'categoria', 'categoria_nombre']

    def validate_precio(self, precio):
        # Regla de negocio: nada se vende gratis ni con precio negativo (si falla, la API responde 400)
        if precio <= 0:
            raise serializers.ValidationError('El precio debe ser mayor que cero.')
        return precio
