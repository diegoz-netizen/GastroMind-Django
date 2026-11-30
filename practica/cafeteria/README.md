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
| GET / POST | `/api/productos/` (`?search=`) | Lista (pública) o crea (solo administrador) |
| GET / PUT / PATCH / DELETE | `/api/productos/<id>/` | Ve, edita o borra un producto |
| POST | `/api/login/` | Lab 15: usuario y contraseña → `{"token": ...}` (400 si son incorrectos) |
| GET | `/api/categorias/`, `/api/pedidos/` | Categorías (públicas), y pedidos con su detalle y sus pagos (solo los propios; el administrador ve todos) |
| POST | `/api/crear-pedido/` | Pedido con `transaction.atomic`, stock con `F()` y total en el servidor → 201, o 400 si falta stock |
| POST | `/api/pedidos/<id>/pagar/` | Pago simulado: `Pago` APROBADO y pedido PAGADO (409 si no está PENDIENTE) |

## Lab 15: seguridad

```
React (Login.jsx) → POST /api/login/ → obtain_auth_token (verifica el hash) → token → Authorization: Token ...
→ TokenAuthentication → permisos → queryset filtrado por usuario → serializer (valida) → Response
```

| Medida | Dónde |
|---|---|
| Contraseñas con hash (`create_user`, PBKDF2) y `Cliente.usuario` (OneToOne a `User`) | `pedidos/models.py`, `datos_seguridad.py` |
| Login con token | `config/urls.py` (`obtain_auth_token`), `config/settings.py` (`TokenAuthentication`, `IsAuthenticated` por defecto) |
| Permisos por acción: ver productos es público, escribir solo `is_staff` | `catalogo/api_views.py` (`get_permissions`) |
| Cada cliente solo ve y paga sus pedidos (el ajeno da 404) | `pedidos/api_views.py` (`pedidos_visibles`) |
| Validación en el servidor: cantidad 1 a 20, producto activo y con stock, total y dueño del pedido los pone Django | `pedidos/serializers.py`, `pedidos/api_views.py` |
| Configuración segura con variables de entorno | `config/settings.py` (`DJANGO_DEBUG`, `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`) |
| React: login, token en cada solicitud, 401 vuelve al login, Mis pedidos, Cerrar sesión | `frontend/src/pages/` (`cafeteriaApi.js`, `Login.jsx`, `MisPedidos.jsx`, `CafeteriaApp.jsx`) |

Usuarios de práctica (la clave sale de una variable, no está en el repositorio):

```powershell
$env:CAFETERIA_CLAVE_DEMO = "una-clave-de-practica"
..\..\venv\Scripts\python manage.py shell -c "exec(open('datos_seguridad.py', encoding='utf-8').read())"
..\..\venv\Scripts\python manage.py test
```
