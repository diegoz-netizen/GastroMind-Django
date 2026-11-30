from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction
from rest_framework import serializers

from .models import (Categoria, Ingrediente, MovimientoInventario, PedidoDetalle, Producto, Proveedor,
                     ProveedorInsumo, RecetaDetalle, RegistroIngresoProveedor, RegistroMerma)

# Las de la tabla ingrediente (comentario de unidad_medida en script_database.sql)
UNIDADES = ['g', 'kg', 'ml', 'l', 'unidades']
MAYOR_QUE_CERO = 'Debe ser mayor que 0.'
# Review 2: el costo de un insumo solo lo ven quienes compran o costean (HU-05 y HU-14)
ROLES_QUE_VEN_COSTO_INSUMO = {'ADMINISTRADOR', 'ALMACENERO'}


def rol_de(context):
    request = context.get('request')
    return getattr(getattr(request, 'user', None), 'rol', '').upper()


def validar_dotacion(datos):
    # Igual que el CHECK chk_dotacion_libre: un insumo LIBRE necesita su dotación; uno de RECETA no la usa
    if datos.get('tipo_control', 'RECETA') == 'LIBRE':
        faltan = {campo: 'Obligatorio si tipo_control es LIBRE.'
                  for campo in ('dotacion_cantidad', 'dotacion_periodo') if not datos.get(campo)}
        if faltan:
            raise serializers.ValidationError(faltan)
    else:
        datos['dotacion_cantidad'] = None
        datos['dotacion_periodo'] = None
    return datos


class IngredienteSerializer(serializers.ModelSerializer):
    """
    HU-05. El restaurante no se expone ni se acepta del cliente: sale del token.

    CA-05: nombre, unidad y costo obligatorios; costo y stock mínimo > 0. La BD acepta 0
    (CHECK >= 0 y DEFAULT 0), pero manda el CA del Excel oficial: se valida aquí, antes de guardar.
    """

    nombre = serializers.CharField(max_length=150, trim_whitespace=True)
    unidad_medida = serializers.ChoiceField(choices=UNIDADES)
    costo_unitario = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal('0.01'),
                                              error_messages={'min_value': MAYOR_QUE_CERO})
    # Stock con 3 decimales (migración 005): con 2, la API redondeaba un saldo de 1,995 kg a 2,00
    stock_minimo = serializers.DecimalField(max_digits=10, decimal_places=3, min_value=Decimal('0.001'),
                                            error_messages={'min_value': MAYOR_QUE_CERO})
    # Solo lectura (PO, 28/10): un insumo nace con stock 0 y el stock solo cambia por InventarioService de Spring
    # (compras HU-14, consumo HU-13, mermas), que deja su movimiento. Si se aceptara aquí, el kardex no cuadraría
    stock_actual = serializers.DecimalField(max_digits=10, decimal_places=3, read_only=True)
    dotacion_cantidad = serializers.DecimalField(max_digits=10, decimal_places=3, min_value=Decimal('0.001'),
                                                 required=False, allow_null=True,
                                                 error_messages={'min_value': MAYOR_QUE_CERO})
    bajo_stock_minimo = serializers.BooleanField(read_only=True)

    class Meta:
        model = Ingrediente
        fields = ['id', 'nombre', 'unidad_medida', 'stock_actual', 'stock_minimo', 'costo_unitario',
                  'tipo_control', 'dotacion_cantidad', 'dotacion_periodo', 'bajo_stock_minimo']
        # El UNIQUE (restaurante, nombre) se valida a mano en validate_nombre: el restaurante no viene en el body
        validators = []

    def to_representation(self, insumo):
        datos = super().to_representation(insumo)
        if rol_de(self.context) not in ROLES_QUE_VEN_COSTO_INSUMO:
            datos.pop('costo_unitario', None)
        return datos

    def validate_nombre(self, nombre):
        restaurante_id = self.context['request'].user.restaurante_id
        if Ingrediente.objects.filter(restaurante_id=restaurante_id, nombre__iexact=nombre).exists():
            raise serializers.ValidationError('Ya existe un insumo con ese nombre en el restaurante.')
        return nombre

    def validate(self, datos):
        return validar_dotacion(datos)


class ClasificarInsumoSerializer(serializers.Serializer):
    """HU-25: RECETA se descuenta al servir; LIBRE se controla por su dotación y por conteo."""

    tipo_control = serializers.ChoiceField(choices=Ingrediente.TIPO_CONTROL)
    dotacion_cantidad = serializers.DecimalField(max_digits=10, decimal_places=3, min_value=Decimal('0.001'),
                                                 required=False, allow_null=True,
                                                 error_messages={'min_value': MAYOR_QUE_CERO})
    dotacion_periodo = serializers.ChoiceField(choices=Ingrediente.DOTACION_PERIODO, required=False, allow_null=True)

    def validate(self, datos):
        return validar_dotacion(datos)


def costo_de(producto):
    """HU-08 / CA-08: costo de insumos = Σ (cantidad de la receta × costo unitario del insumo), a 2 decimales.
    Un platillo sin receta cuesta 0. Se redondea una sola vez, al final."""
    total = sum((linea.cantidad_requerida * linea.ingrediente.costo_unitario
                 for linea in producto.detalles_receta.all()), Decimal('0'))
    return total.quantize(Decimal('0.01'), ROUND_HALF_UP)


# --- HU-06: Categorías y Productos con Receta ---
class CategoriaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Categoria
        fields = ['id', 'nombre']

    def validate_nombre(self, nombre):
        # Lab 12 (error 400): sin espacios a los lados y sin repetir el nombre en el mismo restaurante
        nombre = nombre.strip()
        if not nombre:
            raise serializers.ValidationError('El nombre de la categoría es obligatorio.')
        request = self.context.get('request')
        repetidas = Categoria.objects.filter(restaurante_id=request.user.restaurante_id, nombre__iexact=nombre)
        if self.instance is not None:
            repetidas = repetidas.exclude(pk=self.instance.pk)
        if repetidas.exists():
            raise serializers.ValidationError('Ya existe una categoría con ese nombre en el restaurante.')
        return nombre


class RecetaDetalleReadSerializer(serializers.ModelSerializer):
    ingrediente_id = serializers.ReadOnlyField(source='ingrediente.id')
    ingrediente_nombre = serializers.ReadOnlyField(source='ingrediente.nombre')
    unidad_medida = serializers.ReadOnlyField(source='ingrediente.unidad_medida')
    costo_unitario = serializers.ReadOnlyField(source='ingrediente.costo_unitario')

    class Meta:
        model = RecetaDetalle
        fields = ['id', 'ingrediente_id', 'ingrediente_nombre', 'cantidad_requerida', 'unidad_medida', 'costo_unitario']


class RecetaDetalleWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = RecetaDetalle
        fields = ['ingrediente', 'cantidad_requerida']

    def get_fields(self):
        # Solo los insumos del restaurante del token: uno de otra sede responde igual que uno inexistente
        fields = super().get_fields()
        request = self.context.get('request')
        if request is not None:
            fields['ingrediente'].queryset = Ingrediente.objects.filter(restaurante_id=request.user.restaurante_id)
        return fields

    def validate_cantidad_requerida(self, value):
        if value is None or value <= 0:
            raise serializers.ValidationError("La cantidad requerida debe ser mayor a cero.")
        return value


class ProductoRecetaSerializer(serializers.ModelSerializer):
    """
    HU-07: el gerente crea y edita platillos con su precio. El estado no se cambia aquí:
    va por PATCH /productos/{id}/estado/ (CA-07: desactivar, nunca borrar).
    """

    nombre = serializers.CharField(max_length=150, trim_whitespace=True)
    # La BD acepta 0 (CHECK precio >= 0), pero un platillo de la carta se vende: precio > 0
    precio = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal('0.01'),
                                      error_messages={'min_value': MAYOR_QUE_CERO})
    categoria_nombre = serializers.ReadOnlyField(source='categoria.nombre')
    detalles_receta = RecetaDetalleReadSerializer(many=True, read_only=True)
    # HU-08 (CA-08): se calculan al vuelo con la receta y el costo actual de cada insumo; no se guardan
    costo = serializers.SerializerMethodField()
    margen = serializers.SerializerMethodField()
    porcentaje_costo = serializers.SerializerMethodField()

    class Meta:
        model = Producto
        fields = ['id', 'nombre', 'precio', 'categoria', 'categoria_nombre', 'requiere_receta', 'estado', 'detalles_receta',
                  'costo', 'margen', 'porcentaje_costo']
        read_only_fields = ['estado']

    # Review 2: el costo es dato del negocio; los demás roles ven la carta y la receta sin él
    CAMPOS_DE_COSTO = ('costo', 'margen', 'porcentaje_costo')

    def to_representation(self, producto):
        datos = super().to_representation(producto)
        if rol_de(self.context) != 'ADMINISTRADOR':
            for campo in self.CAMPOS_DE_COSTO:
                datos.pop(campo, None)
            for linea in datos['detalles_receta']:
                linea.pop('costo_unitario', None)
        return datos

    @staticmethod
    def tiene_costo(producto):
        # Review 2: lo que no lleva receta (o aún no la tiene) sale sin costo, no con 0.00 y 100 % de margen
        return producto.requiere_receta and len(producto.detalles_receta.all()) > 0

    def get_costo(self, producto):
        return str(costo_de(producto)) if self.tiene_costo(producto) else None

    def get_margen(self, producto):
        return str(producto.precio - costo_de(producto)) if self.tiene_costo(producto) else None

    def get_porcentaje_costo(self, producto):
        # Qué parte del precio se va en insumos (food cost)
        if not producto.precio or not self.tiene_costo(producto):
            return None
        return str((costo_de(producto) / producto.precio * 100).quantize(Decimal('0.1'), ROUND_HALF_UP))

    def validate_nombre(self, nombre):
        # Lab 14: un platillo no se repite en la carta del mismo restaurante (sin distinguir mayúsculas); al editar,
        # se ignora a sí mismo. Si se repite, la API responde 400 con el error en el campo nombre.
        request = self.context.get('request')
        restaurante_id = getattr(getattr(request, 'user', None), 'restaurante_id', None)
        if restaurante_id is not None:
            repetidos = Producto.objects.filter(categoria__restaurante_id=restaurante_id, nombre__iexact=nombre)
            if self.instance is not None:
                repetidos = repetidos.exclude(pk=self.instance.pk)
            if repetidos.exists():
                raise serializers.ValidationError('Ya existe un platillo con ese nombre en tu carta.')
        return nombre

    def validate_categoria(self, value):
        # Valida que la categoría seleccionada pertenezca al restaurante del usuario autenticado
        request = self.context.get('request')
        if request and hasattr(request, 'user') and hasattr(request.user, 'restaurante_id'):
            if value.restaurante_id != request.user.restaurante_id:
                raise serializers.ValidationError("La categoría seleccionada no pertenece a tu restaurante.")
        return value


class EstadoProductoSerializer(serializers.Serializer):
    """HU-07 / CA-07: un platillo se activa o se desactiva; nunca se borra (queda en el historial de ventas)."""

    estado = serializers.ChoiceField(choices=Producto.ESTADOS)


class GuardarRecetaSerializer(serializers.Serializer):
    detalles = RecetaDetalleWriteSerializer(many=True)

    def validate_detalles(self, value):
        if not value:
            raise serializers.ValidationError("La receta debe tener al menos un insumo.")

        ingredientes_ids = [item['ingrediente'].id for item in value]
        if len(ingredientes_ids) != len(set(ingredientes_ids)):
            raise serializers.ValidationError("No se pueden repetir insumos en la misma receta.")

        return value

    def validate(self, attrs):
        if not self.context['producto'].requiere_receta:
            raise serializers.ValidationError("Este platillo no requiere receta.")
        return attrs

    def create(self, validated_data):
        producto = self.context['producto']
        
        with transaction.atomic():
            RecetaDetalle.objects.filter(producto=producto).delete()
            
            detalles_creados = []
            for item in validated_data['detalles']:
                detalle = RecetaDetalle.objects.create(
                    producto=producto,
                    ingrediente=item['ingrediente'],
                    cantidad_requerida=item['cantidad_requerida']
                )
                detalles_creados.append(detalle)
            
            return detalles_creados


class AlertaStockSerializer(serializers.ModelSerializer):
    """HU-16: insumo en su stock mínimo o debajo, con cuánto falta para llegar al mínimo."""

    faltante = serializers.SerializerMethodField()

    class Meta:
        model = Ingrediente
        fields = ['id', 'nombre', 'unidad_medida', 'stock_actual', 'stock_minimo', 'faltante']

    def get_faltante(self, insumo):
        return str(insumo.stock_minimo - insumo.stock_actual)


class AlertaVencimientoSerializer(serializers.ModelSerializer):
    """HU-16: lote que vence en 3 días o menos (o ya vencido). dias_restantes < 0 = vencido."""

    insumo = serializers.CharField(source='ingrediente.nombre')
    unidad_medida = serializers.CharField(source='ingrediente.unidad_medida')
    proveedor = serializers.CharField(source='proveedor.nombre')
    dias_restantes = serializers.SerializerMethodField()
    vencido = serializers.SerializerMethodField()

    class Meta:
        model = RegistroIngresoProveedor
        fields = ['id', 'insumo', 'unidad_medida', 'proveedor', 'lote', 'cantidad_recibida', 'fecha_vencimiento',
                  'dias_restantes', 'vencido']

    def get_dias_restantes(self, ingreso):
        return (ingreso.fecha_vencimiento - self.context['hoy']).days

    def get_vencido(self, ingreso):
        return ingreso.fecha_vencimiento < self.context['hoy']


class KardexOrigenes:
    """
    HU-15: de dónde salió cada movimiento. Trae de una sola vez las compras, las mermas y los platillos
    de la lista, así el kardex no hace una consulta por fila.
    """

    def __init__(self, movimientos):
        self.compras = RegistroIngresoProveedor.objects.select_related('proveedor').in_bulk(
            [m.registro_ingreso_id for m in movimientos if m.registro_ingreso_id])
        self.mermas = RegistroMerma.objects.select_related('motivo').in_bulk(
            [m.registro_merma_id for m in movimientos if m.registro_merma_id])
        self.platillos = PedidoDetalle.objects.select_related('producto').in_bulk(
            [m.pedido_detalle_id for m in movimientos if m.pedido_detalle_id])

    def de(self, movimiento):
        if movimiento.registro_ingreso_id:
            compra = self.compras[movimiento.registro_ingreso_id]
            return {'proveedor': compra.proveedor.nombre, 'lote': compra.lote, 'costo_total': str(compra.costo_total)}
        if movimiento.registro_merma_id:
            return {'motivo': self.mermas[movimiento.registro_merma_id].motivo.nombre}
        if movimiento.pedido_detalle_id:
            platillo = self.platillos[movimiento.pedido_detalle_id]
            return {'pedido_id': platillo.pedido_id, 'platillo': platillo.producto.nombre}
        return None  # AJUSTE: saldo inicial o conteo físico


class KardexMovimientoSerializer(serializers.ModelSerializer):
    """
    HU-15: una fila del kardex. La cantidad va en entrada o en salida, siempre en positivo.
    origen sale del contexto (se busca una sola vez para todos los movimientos, ver KardexOrigenes).
    """

    entrada = serializers.SerializerMethodField()
    salida = serializers.SerializerMethodField()
    empleado = serializers.CharField(source='empleado.nombre_completo', default=None)
    origen = serializers.SerializerMethodField()

    class Meta:
        model = MovimientoInventario
        fields = ['id', 'fecha', 'tipo', 'entrada', 'salida', 'saldo', 'empleado', 'origen']

    def get_entrada(self, movimiento):
        return str(movimiento.cantidad) if movimiento.cantidad > 0 else None

    def get_salida(self, movimiento):
        return str(-movimiento.cantidad) if movimiento.cantidad < 0 else None

    def get_origen(self, movimiento):
        return self.context['origenes'].de(movimiento)


class PrecioProveedorSerializer(serializers.ModelSerializer):
    """
    HU-22: el precio de un insumo con un proveedor, su tiempo de entrega y el flete.
    Al guardar, si ya había un precio para ese insumo, se reemplaza (uno vigente por proveedor e insumo).
    """

    insumo_id = serializers.PrimaryKeyRelatedField(source='ingrediente', queryset=Ingrediente.objects.none())
    insumo = serializers.CharField(source='ingrediente.nombre', read_only=True)
    unidad = serializers.CharField(source='ingrediente.unidad_medida', read_only=True)
    precio_unitario = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal('0.01'),
                                               error_messages={'min_value': MAYOR_QUE_CERO})
    tiempo_entrega_dias = serializers.IntegerField(min_value=0, max_value=365)
    flete = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal('0'), required=False,
                                     error_messages={'min_value': 'No puede ser negativo.'})

    class Meta:
        model = ProveedorInsumo
        fields = ['id', 'insumo_id', 'insumo', 'unidad', 'precio_unitario', 'tiempo_entrega_dias', 'flete']
        # El UNIQUE (proveedor, insumo) no es un error: guardar de nuevo actualiza el precio
        validators = []

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get('request')
        if request is not None:
            # Un insumo de otro restaurante se trata como inexistente
            self.fields['insumo_id'].queryset = Ingrediente.objects.filter(restaurante_id=request.user.restaurante_id)


class ProveedorSerializer(serializers.ModelSerializer):
    """HU-22: el proveedor con sus precios (solo lectura aquí; se cargan con POST .../precios/)."""

    nombre = serializers.CharField(max_length=150, trim_whitespace=True)
    contacto = serializers.CharField(max_length=150, trim_whitespace=True, required=False, allow_blank=True,
                                     allow_null=True)
    precios = PrecioProveedorSerializer(many=True, read_only=True)

    class Meta:
        model = Proveedor
        fields = ['id', 'nombre', 'contacto', 'precios']

    def validate_nombre(self, nombre):
        restaurante_id = self.context['request'].user.restaurante_id
        repetidos = Proveedor.objects.filter(restaurante_id=restaurante_id, nombre__iexact=nombre)
        if self.instance is not None:
            repetidos = repetidos.exclude(id=self.instance.id)
        if repetidos.exists():
            raise serializers.ValidationError('Ya existe un proveedor con ese nombre en el restaurante.')
        return nombre

    def validate_contacto(self, contacto):
        return contacto or None
