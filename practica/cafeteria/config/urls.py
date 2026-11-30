"""Lab 14, Ejercicio 6: rutas. El router crea las 5 rutas de cada ViewSet; las vistas sueltas van con path()."""
from django.contrib import admin
from django.urls import include, path
from rest_framework.authtoken.views import obtain_auth_token
from rest_framework.routers import DefaultRouter

from catalogo.api_views import CategoriaViewSet, ProductoViewSet
from pedidos.api_views import PedidoViewSet, crear_pedido, pagar_pedido

router = DefaultRouter()
router.register(r'productos', ProductoViewSet, basename='producto')
router.register(r'categorias', CategoriaViewSet, basename='categoria')
router.register(r'pedidos', PedidoViewSet, basename='pedido')

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/login/', obtain_auth_token, name='login'),  # POST usuario+clave → {"token": ...}
    path('api/crear-pedido/', crear_pedido, name='crear-pedido'),
    path('api/pedidos/<int:pk>/pagar/', pagar_pedido, name='pagar-pedido'),
    path('api/', include(router.urls)),
]
