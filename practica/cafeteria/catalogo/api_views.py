"""Lab 14, Ejercicio 5: el controlador (en Django, la «view»). Recibe la petición, usa el serializer y responde."""
from rest_framework import filters, viewsets
from rest_framework.permissions import AllowAny, IsAdminUser

from .models import Categoria, Producto
from .serializers import CategoriaSerializer, ProductoSerializer


class CategoriaViewSet(viewsets.ModelViewSet):
    queryset = Categoria.objects.all()
    serializer_class = CategoriaSerializer

    def get_permissions(self):
        # Lab 15: ver el catálogo es público; crear, editar o borrar solo lo hace un administrador (is_staff)
        if self.action in ('list', 'retrieve'):
            return [AllowAny()]
        return [IsAdminUser()]


class ProductoViewSet(viewsets.ModelViewSet):
    """Listar, ver, crear, editar y borrar productos. ?search= busca por nombre o categoría."""

    # select_related: la categoría viene en la misma consulta (sin una consulta extra por producto)
    queryset = Producto.objects.select_related('categoria')
    serializer_class = ProductoSerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ['nombre', 'categoria__nombre']

    def get_permissions(self):
        # Lab 15: ver el catálogo es público; crear, editar o borrar solo lo hace un administrador (is_staff)
        if self.action in ('list', 'retrieve'):
            return [AllowAny()]
        return [IsAdminUser()]
