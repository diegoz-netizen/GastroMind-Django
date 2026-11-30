"""Lab 14, Ejercicio 8: las reglas del pedido se prueban contra la API (python manage.py test)."""
from decimal import Decimal

from django.contrib.auth.models import User
from django.db.models import ProtectedError
from rest_framework.test import APITestCase

from catalogo.models import Categoria, Producto
from .models import Cliente, Pedido


class PedidoTest(APITestCase):
    def setUp(self):
        bebidas = Categoria.objects.create(nombre='Bebidas')
        self.cafe = Producto.objects.create(nombre='Café americano', precio=Decimal('6.50'), stock=10, categoria=bebidas)
        self.torta = Producto.objects.create(nombre='Torta de chocolate', precio=Decimal('9.00'), stock=2, categoria=bebidas)
        # Lab 15: ahora la API exige sesión; el cliente es quien inicia sesión
        self.usuario = User.objects.create_user('ana', 'ana@cafeteria.demo', 'clave-de-prueba-123')
        self.cliente = Cliente.objects.create(nombre='Ana Torres', correo='ana@cafeteria.demo', usuario=self.usuario)
        self.client.force_authenticate(self.usuario)

    def pedir(self, *items):
        return self.client.post('/api/crear-pedido/', {'items': [
            {'producto_id': p.id, 'cantidad': c} for p, c in items]}, format='json')

    def test_con_stock_crea_el_pedido_y_descuenta(self):
        r = self.pedir((self.cafe, 3), (self.torta, 1))
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(r.json()['total'], '28.50')   # 3 x 6.50 + 9.00, calculado en el servidor
        self.cafe.refresh_from_db(); self.torta.refresh_from_db()
        self.assertEqual((self.cafe.stock, self.torta.stock), (7, 1))

    def test_sin_stock_responde_400_y_no_toca_nada(self):
        r = self.pedir((self.cafe, 3), (self.torta, 5))   # el café alcanza, la torta no
        self.assertEqual(r.status_code, 400)
        self.cafe.refresh_from_db(); self.torta.refresh_from_db()
        self.assertEqual((self.cafe.stock, self.torta.stock), (10, 2))   # transaction.atomic deshizo el café
        self.assertEqual(Pedido.objects.count(), 0)

    def test_el_precio_lo_pone_el_servidor(self):
        r = self.client.post('/api/crear-pedido/', {'items': [
            {'producto_id': self.cafe.id, 'cantidad': 1, 'precio': '0.01'}]}, format='json')
        self.assertEqual(r.json()['total'], '6.50')

    def test_pago_simulado_pasa_el_pedido_a_pagado(self):
        pedido_id = self.pedir((self.cafe, 2)).json()['id']
        r = self.client.post(f'/api/pedidos/{pedido_id}/pagar/', {'metodo': 'YAPE'}, format='json')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['estado'], 'PAGADO')
        self.assertEqual(r.json()['pagos'][0]['monto'], '13.00')
        self.assertEqual(self.client.post(f'/api/pedidos/{pedido_id}/pagar/').status_code, 409)   # no se paga dos veces

    def test_precio_cero_es_400(self):
        self.client.force_authenticate(User.objects.create_superuser('jefe', 'jefe@cafeteria.demo', 'clave-de-prueba-123'))
        r = self.client.post('/api/productos/', {'nombre': 'Gratis', 'precio': '0', 'stock': 1,
                                                 'categoria': self.cafe.categoria_id}, format='json')
        self.assertEqual(r.status_code, 400)
        self.assertIn('precio', r.json())

    def test_no_se_borra_una_categoria_con_productos(self):
        with self.assertRaises(ProtectedError):
            self.cafe.categoria.delete()
