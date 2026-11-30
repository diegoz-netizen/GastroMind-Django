"""Lab 14, Ejercicio 3: datos de prueba creados con el ORM en el shell de Django (sobre una base recién migrada)."""
from decimal import Decimal

from catalogo.models import Categoria, Producto
from pedidos.models import Cliente

# Dos categorías
bebidas = Categoria.objects.create(nombre='Bebidas')
postres = Categoria.objects.create(nombre='Postres')

# Cinco productos (el precio va como Decimal: dinero exacto)
Producto.objects.create(nombre='Café americano', precio=Decimal('6.50'), stock=40, categoria=bebidas)
Producto.objects.create(nombre='Capuccino', precio=Decimal('8.50'), stock=25, categoria=bebidas)
Producto.objects.create(nombre='Limonada frozen', precio=Decimal('9.00'), stock=15, categoria=bebidas)
Producto.objects.create(nombre='Torta de chocolate', precio=Decimal('12.00'), stock=8, categoria=postres)
Producto.objects.create(nombre='Alfajor de maicena', precio=Decimal('4.50'), stock=0, categoria=postres)

# Un cliente para los pedidos del Ejercicio 8
Cliente.objects.create(nombre='Ana Torres', correo='ana.torres@cafeteria.demo')

# Producto.objects.all(): todos los productos (orden por nombre, definido en Meta.ordering)
for p in Producto.objects.all():
    print(p.id, p.nombre, p.precio, p.stock, p.categoria.nombre, sep=' | ')

print('\nSQL que genera Producto.objects.all():')
print(Producto.objects.all().query)
