"""
Lab 15 (Semana 15): pruebas de seguridad del panel, una por fila de la tabla del README.

Perfiles: sin sesión, perfil limitado (COCINERO) y administrador. La verificación real la hace el servidor:
React puede ocultar un botón, pero solo estas reglas impiden la operación.
"""
from decimal import Decimal

from catalogo.models import Categoria, Ingrediente, Producto

from .test_catalogo import BaseCatalogoTest, token_como_spring

URL = '/api/catalogo/productos/'


class SeguridadPanelTest(BaseCatalogoTest):

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.fondos = Categoria.objects.create(restaurante=cls.central, nombre='Fondos')
        cls.fondos_norte = Categoria.objects.create(restaurante=cls.norte, nombre='Fondos')
        cls.lomo = Producto.objects.create(categoria=cls.fondos, nombre='Lomo saltado', precio=Decimal('28.00'))
        cls.ceviche_norte = Producto.objects.create(categoria=cls.fondos_norte, nombre='Ceviche',
                                                    precio=Decimal('30.00'))

    def nuevo(self, **extra):
        return {'nombre': 'Aji de gallina', 'precio': '24.00', 'categoria': self.fondos.id, **extra}

    # --- Permisos por perfil y acción (Ejercicio 11) ---
    def test_sin_sesion_toda_accion_es_401(self):
        self.assertEqual(self.client.get(URL).status_code, 401)
        self.assertEqual(self.client.post(URL, self.nuevo(), format='json').status_code, 401)
        self.assertEqual(self.client.patch(f'{URL}{self.lomo.id}/', {'precio': '1.00'}, format='json').status_code, 401)
        self.assertEqual(self.client.delete(f'{URL}{self.lomo.id}/').status_code, 401)

    def test_perfil_limitado_lee_pero_no_escribe(self):
        self.con_token(token_como_spring(self.cocinero_central))
        self.assertEqual(self.client.get(URL).status_code, 200)
        self.assertEqual(self.client.post(URL, self.nuevo(), format='json').status_code, 403)
        self.assertEqual(self.client.patch(f'{URL}{self.lomo.id}/', {'precio': '1.00'}, format='json').status_code, 403)
        self.assertEqual(self.client.delete(f'{URL}{self.lomo.id}/').status_code, 403)  # el permiso se revisa antes que el método
        self.lomo.refresh_from_db()
        self.assertEqual(self.lomo.precio, Decimal('28.00'))

    def test_administrador_lee_crea_y_edita_pero_no_borra(self):
        self.con_token(token_como_spring(self.admin_central))
        self.assertEqual(self.client.get(URL).status_code, 200)
        self.assertEqual(self.client.post(URL, self.nuevo(), format='json').status_code, 201)
        self.assertEqual(self.client.patch(f'{URL}{self.lomo.id}/', {'precio': '30.00'}, format='json').status_code, 200)
        # un platillo se desactiva, nunca se borra (CA-07): DELETE no existe
        self.assertEqual(self.client.delete(f'{URL}{self.lomo.id}/').status_code, 405)

    # --- Datos propios (Ejercicio 11, IDOR) ---
    def test_dato_de_otro_restaurante_responde_404_no_403(self):
        self.con_token(token_como_spring(self.admin_central))
        self.assertEqual(self.client.get(f'{URL}{self.ceviche_norte.id}/').status_code, 404)
        r = self.client.patch(f'{URL}{self.ceviche_norte.id}/', {'precio': '1.00'}, format='json')
        self.assertEqual(r.status_code, 404)
        self.ceviche_norte.refresh_from_db()
        self.assertEqual(self.ceviche_norte.precio, Decimal('30.00'))

    def test_lista_solo_trae_los_platillos_del_propio_restaurante(self):
        self.con_token(token_como_spring(self.admin_central))
        nombres = [p['nombre'] for p in self.client.get(URL).json()]
        self.assertIn('Lomo saltado', nombres)
        self.assertNotIn('Ceviche', nombres)

    # --- Validación en el servidor (Ejercicio 12) ---
    def test_precio_cero_o_negativo_es_400(self):
        self.con_token(token_como_spring(self.admin_central))
        for precio in ('0', '-5.00'):
            r = self.client.post(URL, self.nuevo(precio=precio), format='json')
            self.assertEqual(r.status_code, 400, precio)

    def test_nombre_de_platillo_repetido_es_400(self):
        self.con_token(token_como_spring(self.admin_central))
        r = self.client.post(URL, self.nuevo(nombre='lomo SALTADO'), format='json')
        self.assertEqual(r.status_code, 400)
        self.assertIn('nombre', r.json()['campos'])

    def test_categoria_de_otro_restaurante_es_400(self):
        self.con_token(token_como_spring(self.admin_central))
        r = self.client.post(URL, self.nuevo(categoria=self.fondos_norte.id), format='json')
        self.assertEqual(r.status_code, 400)

    def test_campos_alterados_se_ignoran_estado_y_costo_los_pone_el_servidor(self):
        self.con_token(token_como_spring(self.admin_central))
        r = self.client.post(URL, self.nuevo(estado='INACTIVO', costo='0.01', margen='999', id=99999), format='json')
        self.assertEqual(r.status_code, 201)
        creado = Producto.objects.get(nombre='Aji de gallina')
        self.assertEqual(creado.estado, 'ACTIVO')  # estado es de solo lectura
        self.assertNotEqual(creado.id, 99999)

    # --- Datos protegidos y XSS (Ejercicios 12 y 14) ---
    def test_ninguna_respuesta_expone_contrasenas(self):
        self.con_token(token_como_spring(self.admin_central))
        for ruta in (URL, '/api/catalogo/insumos/', '/api/catalogo/proveedores/', '/api/catalogo/categorias/'):
            cuerpo = self.client.get(ruta).content.decode().lower()
            self.assertNotIn('password', cuerpo, ruta)
            self.assertNotIn('hash', cuerpo, ruta)

    def test_texto_con_script_se_guarda_literal_y_se_devuelve_como_dato(self):
        self.con_token(token_como_spring(self.admin_central))
        xss = '<script>alert(1)</script>'
        r = self.client.post(URL, self.nuevo(nombre=xss), format='json')
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()['nombre'], xss)  # JSON, no HTML: el navegador no lo ejecuta
        self.assertTrue(r['Content-Type'].startswith('application/json'))


INSUMOS = '/api/catalogo/insumos/'


class SeguridadInsumosTest(BaseCatalogoTest):
    """Entidad principal del Lab 15: el insumo (HU-05). Reglas de validación y datos que calcula el servidor."""

    def nuevo(self, **extra):
        return {'nombre': 'Culantro', 'unidad_medida': 'kg', 'costo_unitario': '4.50', 'stock_minimo': '1', **extra}

    def setUp(self):
        super().setUp()
        self.con_token(token_como_spring(self.admin_central))

    def test_nombre_repetido_sin_importar_mayusculas_es_400(self):
        r = self.client.post(INSUMOS, self.nuevo(nombre='tomate'), format='json')
        self.assertEqual(r.status_code, 400)
        self.assertIn('nombre', r.json()['campos'])

    def test_costo_cero_y_stock_minimo_cero_son_400(self):
        r = self.client.post(INSUMOS, self.nuevo(costo_unitario='0', stock_minimo='0'), format='json')
        self.assertEqual(r.status_code, 400)
        self.assertEqual(set(r.json()['campos']), {'costo_unitario', 'stock_minimo'})

    def test_unidad_fuera_de_la_lista_es_400(self):
        r = self.client.post(INSUMOS, self.nuevo(unidad_medida='barriles'), format='json')
        self.assertEqual(r.status_code, 400)

    def test_stock_y_restaurante_alterados_los_pone_el_servidor(self):
        r = self.client.post(INSUMOS, self.nuevo(stock_actual='9999', restaurante=self.norte.id), format='json')
        self.assertEqual(r.status_code, 201)
        creado = Ingrediente.objects.get(nombre='Culantro')
        self.assertEqual(creado.stock_actual, 0)  # el stock solo cambia por el InventarioService de Spring
        self.assertEqual(creado.restaurante_id, self.central.id)  # sale del token, no del body

    def test_perfil_limitado_no_crea_ni_ve_el_costo(self):
        self.con_token(token_como_spring(self.cocinero_central))
        self.assertEqual(self.client.post(INSUMOS, self.nuevo(), format='json').status_code, 403)
        primero = self.client.get(INSUMOS).json()[0]
        self.assertNotIn('costo_unitario', primero)

    def test_insumo_de_otro_restaurante_responde_404(self):
        self.assertEqual(self.client.get(f'{INSUMOS}{self.pollo_norte.id}/').status_code, 404)
