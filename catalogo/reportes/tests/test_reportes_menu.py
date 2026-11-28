"""Ingeniería de menú: GET /api/catalogo/reportes/menu/ (popularidad × margen, método de Kasavana y Smith)."""
from datetime import date
from decimal import Decimal

from catalogo.models import Categoria, Producto, RecetaDetalle
from catalogo.tests.test_catalogo import token_como_spring
from .test_reportes_base import BaseReportesTest, a_las, pedido_servido

URL = '/api/catalogo/reportes/menu/'


class IngenieriaMenuTest(BaseReportesTest):
    DIA = date(2026, 10, 10)

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        fondos = Categoria.objects.get(restaurante=cls.central, nombre='Fondos')

        def platillo(nombre, precio, kilos_de_tomate):
            p = Producto.objects.create(categoria=fondos, nombre=nombre, precio=Decimal(precio))
            # Tomate a S/ 10.00 el kg: el costo es kilos × 10
            RecetaDetalle.objects.create(producto=p, ingrediente=cls.tomate, cantidad_requerida=Decimal(kilos_de_tomate))
            return p

        # Margen por porción: lomo 32 − 5 = 27, pollo 20 − 15 = 5, ceviche 40 − 4 = 36, sopa 12 − 9 = 3
        RecetaDetalle.objects.create(producto=cls.lomo, ingrediente=cls.tomate, cantidad_requerida=Decimal('0.500'))
        cls.pollo = platillo('Pollo', '20.00', '1.500')
        cls.ceviche = platillo('Ceviche', '40.00', '0.400')
        cls.sopa = platillo('Sopa', '12.00', '0.900')
        bebidas = Categoria.objects.create(restaurante=cls.central, nombre='Bebidas')
        cls.agua = Producto.objects.create(categoria=bebidas, nombre='Agua', precio=Decimal('4.00'), requiere_receta=False)

    def setUp(self):
        super().setUp()
        self.con_token(token_como_spring(self.admin_central))

    def menu(self):
        respuesta = self.client.get(URL, {'desde': '2026-10-01', 'hasta': '2026-10-31'})
        self.assertEqual(respuesta.status_code, 200, respuesta.content)
        return respuesta.json()

    def test_clasifica_en_los_cuatro_cuadrantes(self):
        # 100 porciones entre 4 platillos: umbral de popularidad 100 ÷ 4 × 0,7 = 17,5
        for producto, cantidad in ((self.lomo, 40), (self.pollo, 45), (self.ceviche, 10), (self.sopa, 5)):
            pedido_servido(self.mesa_central, self.admin_central, producto, cantidad, a_las(self.DIA))
        datos = self.menu()
        clases = {p['nombre']: p['clase'] for p in datos['platillos']}
        # Margen promedio ponderado: (27×40 + 5×45 + 36×10 + 3×5) ÷ 100 = 16,80
        self.assertEqual(datos['umbral_margen'], '16.80')
        self.assertEqual(datos['umbral_popularidad'], '17.5')
        self.assertEqual(clases, {'Lomo saltado': 'ESTRELLA', 'Pollo': 'CABALLO', 'Ceviche': 'ROMPECABEZAS', 'Sopa': 'PERRO'})

    def test_los_platillos_sin_receta_van_aparte(self):
        datos = self.menu()
        self.assertEqual([p['nombre'] for p in datos['sin_costo']], ['Agua'])
        self.assertNotIn('Agua', [p['nombre'] for p in datos['platillos']])

    def test_sin_ventas_nadie_es_popular(self):
        datos = self.menu()
        self.assertEqual(datos['total_vendidos'], 0)
        self.assertTrue(all(p['clase'] in ('ROMPECABEZAS', 'PERRO') for p in datos['platillos']))

    def test_solo_el_administrador(self):
        self.con_token(token_como_spring(self.almacenero_central))
        self.assertEqual(self.client.get(URL).status_code, 403)
