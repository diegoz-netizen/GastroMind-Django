"""Lab 14, Ejercicio 4: pedido con detalle y pago. El dinero va en DecimalField y los estados, con choices."""
from django.contrib.auth.models import User
from django.db import models

from catalogo.models import Producto


class Cliente(models.Model):
    nombre = models.CharField(max_length=120)
    correo = models.EmailField(unique=True)
    # Lab 15: quién es el cliente al iniciar sesión. La contraseña vive en User (con hash), nunca aquí.
    # PROTECT: no se borra un usuario que tiene un cliente con pedidos.
    usuario = models.OneToOneField(User, on_delete=models.PROTECT, null=True, blank=True, related_name='cliente')

    def __str__(self):
        return self.nombre


class Pedido(models.Model):
    class Estado(models.TextChoices):
        PENDIENTE = 'PENDIENTE', 'Pendiente de pago'
        PAGADO = 'PAGADO', 'Pagado'
        ENTREGADO = 'ENTREGADO', 'Entregado'
        CANCELADO = 'CANCELADO', 'Cancelado'

    # PROTECT: un cliente con pedidos no se borra (los pedidos son historia de ventas)
    cliente = models.ForeignKey(Cliente, on_delete=models.PROTECT, related_name='pedidos')
    fecha = models.DateTimeField(auto_now_add=True)
    estado = models.CharField(max_length=10, choices=Estado.choices, default=Estado.PENDIENTE)
    # Lo calcula el servidor con los precios de la base de datos, nunca lo envía el navegador
    total = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    class Meta:
        ordering = ['-fecha']

    def __str__(self):
        return f'Pedido {self.pk} de {self.cliente} ({self.estado})'


class DetallePedido(models.Model):
    # CASCADE: el detalle no tiene sentido sin su pedido; si se borra el pedido, se van sus líneas
    pedido = models.ForeignKey(Pedido, on_delete=models.CASCADE, related_name='detalles')
    # PROTECT: un producto vendido no se puede borrar (se desactiva con activo=False)
    producto = models.ForeignKey(Producto, on_delete=models.PROTECT, related_name='detalles')
    cantidad = models.PositiveIntegerField()
    # Se copia el precio del momento: si mañana sube, el pedido de hoy no cambia
    precio_unitario = models.DecimalField(max_digits=8, decimal_places=2)
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f'{self.cantidad} x {self.producto.nombre}'


class Pago(models.Model):
    class Metodo(models.TextChoices):
        TARJETA = 'TARJETA', 'Tarjeta'
        YAPE = 'YAPE', 'Yape / Plin'
        EFECTIVO = 'EFECTIVO', 'Efectivo'

    class Estado(models.TextChoices):
        APROBADO = 'APROBADO', 'Aprobado'
        RECHAZADO = 'RECHAZADO', 'Rechazado'

    # PROTECT: un pedido con pagos no se borra (es un registro contable)
    pedido = models.ForeignKey(Pedido, on_delete=models.PROTECT, related_name='pagos')
    monto = models.DecimalField(max_digits=10, decimal_places=2)
    metodo = models.CharField(max_length=10, choices=Metodo.choices)
    estado = models.CharField(max_length=10, choices=Estado.choices)
    # Código de la operación que devuelve la pasarela. Nunca se guardan el número de tarjeta ni el CVV
    referencia = models.CharField(max_length=60)
    fecha = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'Pago {self.referencia} de S/ {self.monto} ({self.estado})'
