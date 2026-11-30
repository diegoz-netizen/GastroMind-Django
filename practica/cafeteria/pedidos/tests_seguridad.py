"""Lab 15: pruebas de seguridad de Café Andino (login con token, permisos, datos propios y validación)."""
from decimal import Decimal

from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.db.models import ProtectedError
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient, APITestCase

from catalogo.models import Categoria, Producto
from .models import Cliente, Pedido

CLAVE = 'clave-de-prueba-123'


class SeguridadTest(APITestCase):
    def setUp(self):
        bebidas = Categoria.objects.create(nombre='Bebidas')
        self.cafe = Producto.objects.create(nombre='Café americano', precio=Decimal('6.50'), stock=10, categoria=bebidas)
        self.agotado = Producto.objects.create(nombre='Alfajor', precio=Decimal('4.50'), stock=0, categoria=bebidas)
        self.inactivo = Producto.objects.create(nombre='Retirado', precio=Decimal('5.00'), stock=9, activo=False,
                                                categoria=bebidas)

        def cliente(usuario, correo):
            u = User.objects.create_user(usuario, correo, CLAVE)
            return u, Cliente.objects.create(nombre=usuario.title(), correo=correo, usuario=u)

        self.ana, self.c_ana = cliente('ana', 'ana@cafeteria.demo')
        self.luis, self.c_luis = cliente('luis', 'luis@cafeteria.demo')
        self.admin = User.objects.create_superuser('admin', 'admin@cafeteria.demo', CLAVE)
        self.p_ana = Pedido.objects.create(cliente=self.c_ana)
        self.p_luis = Pedido.objects.create(cliente=self.c_luis)

    def como(self, usuario):
        """Cliente de API autenticado con el token real del usuario (la misma cabecera que manda React)."""
        api = APIClient()
        token, _ = Token.objects.get_or_create(user=usuario)
        api.credentials(HTTP_AUTHORIZATION=f'Token {token.key}')
        return api

    # --- Ejercicios 2 y 3: contraseñas con hash ---
    def test_la_clave_se_guarda_con_hash_no_en_texto_plano(self):
        self.assertNotEqual(self.ana.password, CLAVE)
        self.assertTrue(self.ana.password.startswith('pbkdf2_sha256$'))

    def test_authenticate_correcta_devuelve_usuario_e_incorrecta_none(self):
        self.assertEqual(authenticate(username='ana', password=CLAVE), self.ana)
        self.assertIsNone(authenticate(username='ana', password='otra'))

    # --- Ejercicio 4: login con token ---
    def test_login_correcto_devuelve_token_e_incorrecto_400(self):
        r = self.client.post('/api/login/', {'username': 'ana', 'password': CLAVE}, format='json')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['token'], Token.objects.get(user=self.ana).key)
        r = self.client.post('/api/login/', {'username': 'ana', 'password': 'mala'}, format='json')
        self.assertEqual(r.status_code, 400)

    def test_sin_token_o_con_token_falso_es_401(self):
        self.assertEqual(self.client.get('/api/pedidos/').status_code, 401)
        self.client.credentials(HTTP_AUTHORIZATION='Token 0000000000000000000000000000000000000000')
        self.assertEqual(self.client.get('/api/pedidos/').status_code, 401)

    # --- Ejercicio 5: permisos por perfil y datos propios ---
    def test_catalogo_es_publico_para_leer(self):
        self.assertEqual(self.client.get('/api/productos/').status_code, 200)
        self.assertEqual(self.client.get(f'/api/productos/{self.cafe.id}/').status_code, 200)

    def test_escribir_productos_sin_sesion_401_cliente_403_admin_201(self):
        datos = {'nombre': 'Té', 'precio': '5.00', 'stock': 3, 'categoria': self.cafe.categoria_id}
        self.assertEqual(self.client.post('/api/productos/', datos, format='json').status_code, 401)
        self.assertEqual(self.como(self.ana).post('/api/productos/', datos, format='json').status_code, 403)
        self.assertEqual(self.como(self.admin).post('/api/productos/', datos, format='json').status_code, 201)

    def test_cliente_edita_y_borra_producto_es_403(self):
        api = self.como(self.ana)
        self.assertEqual(api.patch(f'/api/productos/{self.cafe.id}/', {'precio': '1.00'}, format='json').status_code, 403)
        self.assertEqual(api.delete(f'/api/productos/{self.cafe.id}/').status_code, 403)
        self.cafe.refresh_from_db()
        self.assertEqual(self.cafe.precio, Decimal('6.50'))

    def test_cada_cliente_solo_ve_sus_pedidos_y_el_admin_todos(self):
        self.assertEqual([p['id'] for p in self.como(self.ana).get('/api/pedidos/').json()], [self.p_ana.id])
        self.assertEqual(len(self.como(self.admin).get('/api/pedidos/').json()), 2)

    def test_pedido_ajeno_responde_404_no_los_datos(self):
        api = self.como(self.ana)
        self.assertEqual(api.get(f'/api/pedidos/{self.p_luis.id}/').status_code, 404)
        self.assertEqual(api.post(f'/api/pedidos/{self.p_luis.id}/pagar/').status_code, 404)
        self.p_luis.refresh_from_db()
        self.assertEqual(self.p_luis.estado, 'PENDIENTE')

    # --- Ejercicio 6: validación en el servidor ---
    def pedir(self, usuario, items, **extra):
        return self.como(usuario).post('/api/crear-pedido/', {'items': items, **extra}, format='json')

    def test_cantidad_fuera_de_rango_es_400(self):
        for cantidad in (0, 21):
            r = self.pedir(self.ana, [{'producto_id': self.cafe.id, 'cantidad': cantidad}])
            self.assertEqual(r.status_code, 400, cantidad)

    def test_producto_inexistente_inactivo_o_agotado_es_400(self):
        for producto_id in (99999, self.inactivo.id, self.agotado.id):
            r = self.pedir(self.ana, [{'producto_id': producto_id, 'cantidad': 1}])
            self.assertEqual(r.status_code, 400, producto_id)

    def test_total_y_cliente_alterados_se_ignoran(self):
        r = self.pedir(self.ana, [{'producto_id': self.cafe.id, 'cantidad': 2, 'precio': '0.01'}],
                       total='0.01', cliente_id=self.c_luis.id)
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()['total'], '13.00')
        self.assertEqual(r.json()['cliente'], 'Ana')  # el dueño es quien inició sesión, no el que dice el JSON
        self.assertEqual(Pedido.objects.get(pk=r.json()['id']).cliente, self.c_ana)

    def test_crear_pedido_sin_sesion_es_401(self):
        r = self.client.post('/api/crear-pedido/', {'items': [{'producto_id': self.cafe.id, 'cantidad': 1}]}, format='json')
        self.assertEqual(r.status_code, 401)

    def test_usuario_sin_cliente_no_crea_pedidos(self):
        self.assertEqual(self.pedir(self.admin, [{'producto_id': self.cafe.id, 'cantidad': 1}]).status_code, 403)

    def test_las_respuestas_no_exponen_contrasenas(self):
        cuerpo = self.como(self.admin).get('/api/pedidos/').content.decode().lower()
        self.assertNotIn('password', cuerpo)

    def test_no_se_borra_un_usuario_con_cliente(self):
        with self.assertRaises(ProtectedError):
            self.ana.delete()
