"""Lab 14, Ejercicio 2: catálogo de la cafetería. Cada clase es una tabla y cada atributo, una columna."""
from django.db import models


class Categoria(models.Model):
    # VARCHAR(80) NOT NULL UNIQUE
    nombre = models.CharField(max_length=80, unique=True)

    class Meta:
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


class Producto(models.Model):
    # VARCHAR(120) NOT NULL
    nombre = models.CharField(max_length=120)
    # DECIMAL(8, 2): el dinero nunca va en FLOAT (0.1 + 0.2 no da 0.3 exacto)
    precio = models.DecimalField(max_digits=8, decimal_places=2)
    # INTEGER con CHECK (stock >= 0)
    stock = models.PositiveIntegerField(default=0)
    # BOOL NOT NULL DEFAULT TRUE: un producto se desactiva, no se borra (queda en los pedidos antiguos)
    activo = models.BooleanField(default=True)
    # categoria_id BIGINT REFERENCES catalogo_categoria(id): PROTECT impide borrar una categoría con productos
    categoria = models.ForeignKey(Categoria, on_delete=models.PROTECT, related_name='productos')

    class Meta:
        ordering = ['nombre']

    def __str__(self):
        return f'{self.nombre} (S/ {self.precio})'
