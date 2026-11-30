from datetime import datetime, time, timedelta
from decimal import Decimal

from django.db import IntegrityError, transaction
from django.db.models import Prefetch, Q
from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework import filters, mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Categoria, Ingrediente, Producto, Proveedor, ProveedorInsumo, RegistroIngresoProveedor
from .permissions import EsAdmin, EsAdminOAlmacenero, EsAdminOAlmaceneroParaEscribir, EsAdminParaEscribir
from .serializers import (ROLES_QUE_VEN_COSTO_INSUMO, AlertaStockSerializer, AlertaVencimientoSerializer,
                          CategoriaSerializer, ClasificarInsumoSerializer, EstadoProductoSerializer, GuardarRecetaSerializer,
                          IngredienteSerializer, KardexMovimientoSerializer, KardexOrigenes,
                          PrecioProveedorSerializer, ProductoRecetaSerializer, ProveedorSerializer)


class Conflicto(APIException):
    """409 CONFLICTO (HL-014): la acción choca con datos que dependen del recurso."""

    status_code = status.HTTP_409_CONFLICT
    default_detail = 'El recurso tiene datos que dependen de él.'
    default_code = 'conflicto'


class IngredienteViewSet(mixins.CreateModelMixin, viewsets.ReadOnlyModelViewSet):
    """
    GET  /api/catalogo/insumos/        lista los insumos del restaurante del token (?search=, ?ordering=)
    GET  /api/catalogo/insumos/{id}/   un insumo de otro restaurante responde 404 (no se revela que existe)
    POST /api/catalogo/insumos/        HU-05: registra un insumo (CA-05). Solo ADMINISTRADOR o ALMACENERO.
    GET  /api/catalogo/insumos/{id}/kardex/?desde=&hasta=   HU-15: sus movimientos. Solo ADMINISTRADOR o ALMACENERO.
    GET  /api/catalogo/insumos/stock-bajo/   Lab 08: los que están en el mínimo o debajo (acepta ?search= y ?ordering=).
                                              Solo ADMINISTRADOR o ALMACENERO.
    PATCH /api/catalogo/insumos/{id}/clasificacion/   HU-25: RECETA o LIBRE con su dotación. Solo ADMINISTRADOR.
    El costo_unitario solo lo ven el ADMINISTRADOR y el ALMACENERO (Review 2).
    """

    serializer_class = IngredienteSerializer
    permission_classes = [IsAuthenticated, EsAdminOAlmaceneroParaEscribir]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['nombre']

    @property
    def ordering_fields(self):
        # Quien no ve el costo tampoco puede ordenar por él: el orden lo delataría
        campos = ['nombre', 'stock_actual']
        if self.request.user.rol.upper() in ROLES_QUE_VEN_COSTO_INSUMO:
            campos.append('costo_unitario')
        return campos

    def get_queryset(self):
        # Multi-tenant: SIEMPRE filtrado por el restaurante del empleado autenticado
        return Ingrediente.objects.del_restaurante(self.request.user.restaurante_id)

    @action(detail=False, methods=['get'], url_path='stock-bajo', permission_classes=[IsAuthenticated, EsAdminOAlmacenero])
    def stock_bajo(self, request):
        # Reutiliza el QuerySet de Ingrediente; filter_queryset aplica ?search= y ?ordering=
        insumos = self.filter_queryset(self.get_queryset().bajo_stock_minimo())
        return Response(self.get_serializer(insumos, many=True).data)

    def perform_create(self, serializer):
        try:
            # El restaurante sale del token (de la BD), nunca del body
            with transaction.atomic():
                serializer.save(restaurante_id=self.request.user.restaurante_id)
        except IntegrityError:
            # Dos altas del mismo nombre a la vez: la segunda choca con el UNIQUE de la tabla
            raise ValidationError({'nombre': ['Ya existe un insumo con ese nombre en el restaurante.']})

    @action(detail=True, methods=['patch'], url_path='clasificacion',
            permission_classes=[IsAuthenticated, EsAdminParaEscribir])
    def clasificacion(self, request, pk=None):
        insumo = self.get_object()
        serializer = ClasificarInsumoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        for campo, valor in serializer.validated_data.items():
            setattr(insumo, campo, valor)
        insumo.save(update_fields=['tipo_control', 'dotacion_cantidad', 'dotacion_periodo'])
        return Response(self.get_serializer(insumo).data)

    @action(detail=True, methods=['get'], url_path='kardex', permission_classes=[IsAuthenticated, EsAdminOAlmacenero])
    def kardex(self, request, pk=None):
        """HU-15 (CA-15): ingresos, salidas por venta y mermas del insumo, del más antiguo al más nuevo."""
        insumo = self.get_object()
        desde = self._leer_fecha('desde')
        hasta = self._leer_fecha('hasta')
        if desde and hasta and desde > hasta:
            raise ValidationError({'desde': ['La fecha inicial no puede ser mayor que la final.']})

        movimientos = insumo.movimientos.select_related('empleado')
        # Las fechas son días de Perú (TIME_ZONE), con los dos extremos incluidos
        if desde:
            movimientos = movimientos.filter(fecha__gte=timezone.make_aware(datetime.combine(desde, time.min)))
        if hasta:
            siguiente = hasta + timedelta(days=1)
            movimientos = movimientos.filter(fecha__lt=timezone.make_aware(datetime.combine(siguiente, time.min)))

        movimientos = list(movimientos)
        filas = KardexMovimientoSerializer(movimientos, many=True,
                                           context={'origenes': KardexOrigenes(movimientos)}).data
        return Response({
            'insumo': {'id': insumo.id, 'nombre': insumo.nombre, 'unidad_medida': insumo.unidad_medida,
                       'stock_actual': str(insumo.stock_actual)},
            'movimientos': filas,
        })

    def _leer_fecha(self, nombre):
        valor = self.request.query_params.get(nombre)
        if not valor:
            return None
        try:
            fecha = parse_date(valor)
        except ValueError:
            fecha = None
        if fecha is None:
            raise ValidationError({nombre: ['Use el formato AAAA-MM-DD.']})
        return fecha


class ProveedorViewSet(mixins.CreateModelMixin, mixins.UpdateModelMixin, viewsets.ReadOnlyModelViewSet):
    """
    HU-22 ("yo como gerente"): solo ADMINISTRADOR, también para leer.
    GET   /api/catalogo/proveedores/              los proveedores del restaurante con sus precios (?search=)
    POST  /api/catalogo/proveedores/              registra un proveedor {nombre, contacto}
    PATCH /api/catalogo/proveedores/{id}/         cambia su nombre o contacto
    POST  /api/catalogo/proveedores/{id}/precios/ {insumo_id, precio_unitario, tiempo_entrega_dias, flete}:
          guarda el precio del insumo con ese proveedor; si ya tenía uno, lo reemplaza (201 nuevo, 200 cambiado)
    No se borran: las compras (HU-14) quedan ligadas a su proveedor.
    El de menor costo total para un insumo está en /api/catalogo/reportes/proveedores/ (CA-22).
    """

    serializer_class = ProveedorSerializer
    permission_classes = [IsAuthenticated, EsAdmin]
    http_method_names = ['get', 'post', 'patch', 'head', 'options']
    filter_backends = [filters.SearchFilter]
    search_fields = ['nombre']

    def get_queryset(self):
        # Multi-tenant: SIEMPRE filtrado por el restaurante del empleado autenticado
        return (Proveedor.objects.filter(restaurante_id=self.request.user.restaurante_id)
                .prefetch_related(Prefetch('precios', queryset=ProveedorInsumo.objects.select_related('ingrediente')
                                           .order_by('ingrediente__nombre')))
                .order_by('nombre'))

    def perform_create(self, serializer):
        # El restaurante sale del token (de la BD), nunca del body
        serializer.save(restaurante_id=self.request.user.restaurante_id)

    @action(detail=True, methods=['post'], url_path='precios')
    def precios(self, request, pk=None):
        proveedor = self.get_object()
        entrada = PrecioProveedorSerializer(data=request.data, context=self.get_serializer_context())
        entrada.is_valid(raise_exception=True)
        datos = entrada.validated_data
        with transaction.atomic():
            precio, creado = ProveedorInsumo.objects.update_or_create(
                proveedor=proveedor, ingrediente=datos['ingrediente'],
                defaults={'precio_unitario': datos['precio_unitario'],
                          'tiempo_entrega_dias': datos['tiempo_entrega_dias'],
                          'flete': datos.get('flete', Decimal('0'))})
        return Response(PrecioProveedorSerializer(precio).data,
                        status=status.HTTP_201_CREATED if creado else status.HTTP_200_OK)


class CategoriaViewSet(viewsets.ModelViewSet):
    """
    GET    /api/catalogo/categorias/        categorías del restaurante del token (?search= por nombre, ?ordering=)
    POST, PUT/PATCH                          el nombre es obligatorio y no se repite en el restaurante (400)
    DELETE /api/catalogo/categorias/{id}/   solo si no tiene platillos (409): borrarla se llevaría
    sus platillos y recetas (CA-07: un platillo se desactiva, nunca se borra).
    """

    permission_classes = [IsAuthenticated, EsAdminParaEscribir]
    serializer_class = CategoriaSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['nombre']
    ordering_fields = ['nombre', 'id']
    ordering = ['nombre']

    def get_queryset(self):
        restaurante_id = self.request.user.restaurante_id
        return Categoria.objects.filter(restaurante_id=restaurante_id)

    def perform_create(self, serializer):
        # El restaurante sale del token (de la BD), nunca del body
        serializer.save(restaurante_id=self.request.user.restaurante_id)

    def perform_destroy(self, instance):
        if instance.productos.exists():
            raise Conflicto('La categoría tiene platillos: muévelos a otra categoría o desactívalos antes de borrarla.')
        instance.delete()


class ProductoViewSet(viewsets.ModelViewSet):
    """
    HU-07 Gestionar la carta (escribe solo el ADMINISTRADOR):
    GET   /api/catalogo/productos/               platillos del restaurante del token (?estado=ACTIVO para la toma de pedidos)
    POST  /api/catalogo/productos/               crea un platillo (nace ACTIVO)
    PUT/PATCH /api/catalogo/productos/{id}/      edita nombre, precio, categoría o requiere_receta
    PATCH /api/catalogo/productos/{id}/estado/   activa o desactiva (CA-07)
    DELETE no existe (405): un platillo desactivado se conserva en el historial de ventas.
    HU-08: cada platillo trae costo, margen y porcentaje_costo, calculados con su receta (CA-08).
    Solo los ve el ADMINISTRADOR, y salen en null si el platillo no lleva receta o aún no la tiene (Review 2).
    """

    permission_classes = [IsAuthenticated, EsAdminParaEscribir]
    serializer_class = ProductoRecetaSerializer
    http_method_names = ['get', 'post', 'put', 'patch', 'head', 'options']
    # Lab 14: ?search= busca por nombre del platillo o de su categoría (el listado de React lo usa)
    filter_backends = [filters.SearchFilter]
    search_fields = ['nombre', 'categoria__nombre']

    def get_queryset(self):
        restaurante_id = self.request.user.restaurante_id
        # La receta con sus insumos se trae en una sola consulta: el costo (HU-08) se calcula con ella
        productos = (Producto.objects.filter(categoria__restaurante_id=restaurante_id)
                     .select_related('categoria').prefetch_related('detalles_receta__ingrediente')
                     .order_by('categoria__nombre', 'nombre'))
        estado = self.request.query_params.get('estado')
        if estado is not None and self.action == 'list':
            if estado not in Producto.ESTADOS:
                raise ValidationError({'estado': [f'Debe ser {" o ".join(Producto.ESTADOS)}.']})
            productos = productos.filter(estado=estado)
        return productos

    @action(detail=True, methods=['patch'], url_path='estado')
    def estado(self, request, pk=None):
        producto = self.get_object()
        serializer = EstadoProductoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        producto.estado = serializer.validated_data['estado']
        producto.save(update_fields=['estado'])
        return Response(self.get_serializer(producto).data)

    @action(detail=True, methods=['post', 'get'], url_path='receta')
    def receta(self, request, pk=None):
        producto = self.get_object()

        if request.method == 'GET':
            serializer = self.get_serializer(producto)
            return Response(serializer.data)

        if request.method == 'POST':
            serializer = GuardarRecetaSerializer(
                data=request.data, 
                context={'producto': producto, 'request': request}
            )
            # HL-014: los errores pasan por config/errores.py como el resto de la API
            serializer.is_valid(raise_exception=True)
            serializer.save()
            # Se vuelve a leer: el producto trae la receta anterior ya cargada (prefetch) y el costo saldría viejo
            producto = self.get_queryset().get(pk=producto.pk)
            res_serializer = self.get_serializer(producto)
            return Response(res_serializer.data, status=status.HTTP_200_OK)


# CA-16: avisar 3 días antes del vencimiento
DIAS_AVISO_VENCIMIENTO = 3


class AlertasView(APIView):
    """
    GET /api/catalogo/alertas/   HU-16 (CA-16), solo del restaurante del token:
      - stock_minimo: insumos con stock_actual <= stock_minimo
      - vencimiento: lotes que vencen en 3 días o menos. Los ya vencidos salen mientras el insumo tenga stock
        (no se lleva stock por lote: con stock 0 ya no queda nada de ese lote que revisar)
    Solo ADMINISTRADOR o ALMACENERO.
    """

    permission_classes = [IsAuthenticated, EsAdminOAlmacenero]

    def get(self, request):
        restaurante_id = request.user.restaurante_id
        hoy = timezone.localdate()  # hora de Perú (TIME_ZONE), no UTC: el día cambia a medianoche de Lima

        insumos = Ingrediente.objects.del_restaurante(restaurante_id).bajo_stock_minimo()
        lotes = (RegistroIngresoProveedor.objects
                 .filter(ingrediente__restaurante_id=restaurante_id,
                         fecha_vencimiento__lte=hoy + timedelta(days=DIAS_AVISO_VENCIMIENTO))
                 .filter(Q(fecha_vencimiento__gte=hoy) | Q(ingrediente__stock_actual__gt=0))
                 .select_related('ingrediente', 'proveedor')
                 .order_by('fecha_vencimiento', 'ingrediente__nombre'))

        stock = AlertaStockSerializer(insumos, many=True).data
        vencimiento = AlertaVencimientoSerializer(lotes, many=True, context={'hoy': hoy}).data
        return Response({'total': len(stock) + len(vencimiento), 'stock_minimo': stock, 'vencimiento': vencimiento})
