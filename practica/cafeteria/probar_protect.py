"""Lab 14, Ejercicio 4: qué pasa al borrar una categoría con productos (on_delete=PROTECT)."""
from django.db.models import ProtectedError
from catalogo.models import Categoria
bebidas = Categoria.objects.get(nombre='Bebidas')
print('Productos de Bebidas:', bebidas.productos.count())
try:
    bebidas.delete()
except ProtectedError as error:
    print('ProtectedError:', error.args[0])
    print('Lo impiden:', ', '.join(sorted(p.nombre for p in error.protected_objects)))
print('¿Sigue la categoría?', Categoria.objects.filter(nombre='Bebidas').exists())
