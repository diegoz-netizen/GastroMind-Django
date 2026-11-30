# Cafetería: práctica del Lab 14 (Parte 1)

Tienda simple para practicar cada componente de una aplicación de comercio electrónico. Es otro proyecto Django, separado de GastroMind y con su propia base SQLite, para no mezclar tablas con el integrador.

```
React (ProductosPage.jsx) → Axios → /api/productos/ → router → ProductoViewSet → ProductoSerializer → Producto → SQLite
```

| Componente | Dónde |
|---|---|
| Base de datos (modelos) | `catalogo/models.py` (Categoria, Producto) · `pedidos/models.py` (Cliente, Pedido, DetallePedido, Pago) |
| Serializers | `catalogo/serializers.py` (`validate_precio`) · `pedidos/serializers.py` |
| Controladores | `catalogo/api_views.py` (`ProductoViewSet` con `SearchFilter`) · `pedidos/api_views.py` (`crear_pedido`, `pagar_pedido`) |
| Rutas | `config/urls.py` (`DefaultRouter` bajo `/api/`) |
| Vista | `frontend/src/pages/ProductosPage.jsx` (se abre aparte en `http://localhost:5174/#/cafeteria`, fuera del panel de GastroMind) |
| Pago | Simulado en `pagar_pedido`. El diseño real está en `docs/PAGOS.md` |

## Cómo se ejecuta

Desde esta carpeta, con el `venv` del repo:

```powershell
..\..\venv\Scripts\python manage.py migrate
..\..\venv\Scripts\python manage.py shell -c "exec(open('datos_demo.py', encoding='utf-8').read())"
..\..\venv\Scripts\python manage.py runserver 8001
..\..\venv\Scripts\python manage.py test pedidos
```

## Rutas

| Método | Ruta | Qué hace |
|---|---|---|
| GET / POST | `/api/productos/` (`?search=`) | Lista o crea productos |
| GET / PUT / PATCH / DELETE | `/api/productos/<id>/` | Ve, edita o borra un producto |
| GET | `/api/categorias/`, `/api/pedidos/` | Categorías, y pedidos con su detalle y sus pagos |
| POST | `/api/crear-pedido/` | Pedido con `transaction.atomic`, stock con `F()` y total en el servidor → 201, o 400 si falta stock |
| POST | `/api/pedidos/<id>/pagar/` | Pago simulado: `Pago` APROBADO y pedido PAGADO (409 si no está PENDIENTE) |
