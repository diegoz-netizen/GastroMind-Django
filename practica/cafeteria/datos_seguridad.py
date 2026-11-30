"""Lab 15, Ejercicios 2 y 3: usuarios con hash y un cliente con dos pedidos cada uno (shell de Django).

La clave de los usuarios de práctica sale de la variable de entorno CAFETERIA_CLAVE_DEMO (no se escribe aquí).
Uso: python manage.py shell -c "exec(open('datos_seguridad.py', encoding='utf-8').read())"
"""
import os

from django.contrib.auth import authenticate
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.models import User

from pedidos.models import Cliente, Pedido

clave = os.environ['CAFETERIA_CLAVE_DEMO']

# Ejercicio 2: create_user guarda la contraseña con hash (algoritmo$iteraciones$sal$hash), nunca en texto plano
ana = User.objects.create_user('ana', 'ana.torres@cafeteria.demo', clave)
print('password en la BD:', ana.password[:45] + '…')
hash_ = make_password(clave)
print('check_password con la clave correcta  :', check_password(clave, hash_))
print('check_password con una clave incorrecta:', check_password(clave + 'x', hash_))

# Ejercicio 3: dos usuarios, cada uno con su cliente y dos pedidos
luis = User.objects.create_user('luis', 'luis.rojas@cafeteria.demo', clave)
User.objects.create_superuser('admin', 'admin@cafeteria.demo', clave)  # is_staff: ve y gestiona todo
Cliente.objects.update_or_create(correo='ana.torres@cafeteria.demo', defaults={'nombre': 'Ana Torres', 'usuario': ana})
c_luis = Cliente.objects.create(nombre='Luis Rojas', correo='luis.rojas@cafeteria.demo', usuario=luis)
for cliente in Cliente.objects.exclude(usuario=None):
    for _ in range(2):
        Pedido.objects.create(cliente=cliente)

print('authenticate con la clave correcta  :', authenticate(username='ana', password=clave))
print('authenticate con una clave incorrecta:', authenticate(username='ana', password=clave + 'x'))
