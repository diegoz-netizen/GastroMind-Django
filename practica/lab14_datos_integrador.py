"""Lab 14, Ejercicio 10: datos de prueba del integrador creados con el ORM (manage.py shell).

Tres entidades relacionadas: Categoria → Producto (FK, PROTECT) → RecetaDetalle (tabla de detalle) ← Ingrediente.
Las tablas son las de la base compartida con Spring (managed = False), así que se crean registros, no tablas.
"""
from decimal import Decimal

from django.db import transaction

from catalogo.models import Categoria, Ingrediente, Producto, RecetaDetalle, Restaurante
from catalogo.serializers import costo_de

central = Restaurante.objects.get(nombre='GastroMind Demo - Sede Central')
with transaction.atomic():
    categoria, _ = Categoria.objects.get_or_create(restaurante=central, nombre='Pruebas Lab 14')
    platillo, creado = Producto.objects.get_or_create(
        categoria=categoria, nombre='Tiradito de prueba (Lab 14)',
        defaults={'precio': Decimal('28.00'), 'requiere_receta': True})
    for insumo, cantidad in [('Pescado', '0.180'), ('Limón', '0.120'), ('Ají amarillo', '0.020')]:
        RecetaDetalle.objects.get_or_create(producto=platillo, ingrediente=Ingrediente.objects.get(restaurante=central, nombre=insumo),
                                            defaults={'cantidad_requerida': Decimal(cantidad)})

print('Creado ahora:', creado)
print('Platillo:', platillo.id, platillo.nombre, '| precio', platillo.precio, '| categoría', platillo.categoria.nombre)
for d in platillo.detalles_receta.select_related('ingrediente'):
    print(f'  {d.ingrediente.nombre}: {d.cantidad_requerida} {d.ingrediente.unidad_medida} x S/ {d.ingrediente.costo_unitario}')
print('Costo de la receta (calculado en Django):', costo_de(platillo), '| margen:', platillo.precio - costo_de(platillo))
print('Platillos de la Sede Central:', Producto.objects.filter(categoria__restaurante=central).count())
print('\nSQL de Producto.objects.filter(categoria__restaurante=central):')
print(Producto.objects.filter(categoria__restaurante=central).query)
