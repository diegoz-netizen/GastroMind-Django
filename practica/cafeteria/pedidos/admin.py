from django.contrib import admin

from .models import Cliente, DetallePedido, Pago, Pedido

admin.site.register([Cliente, Pedido, DetallePedido, Pago])
