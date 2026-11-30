# Módulo de pago de GastroMind (Lab 14, Ejercicio 13)

> Diseño del módulo de pago electrónico. **La implementación real va en la Semana 16**; hoy el pago está simulado en la práctica de la cafetería (`practica/cafeteria`, `POST /api/pedidos/<id>/pagar/`).

## ¿Dónde se cobra en GastroMind?

GastroMind es una herramienta **B2B** para restaurantes, así que hay dos cobros posibles.

1. **La cuenta de la mesa (operación diaria).** Cuando el mozo cierra la mesa (HU-12, `POST /api/pedidos/{id}/cerrar` en Spring), el cliente paga con tarjeta, Yape o Plin, o en efectivo. Es el cobro que se diseña aquí.
2. **La suscripción del restaurante (el negocio de GastroMind).** Cada restaurante pagaría una cuota mensual por usar el sistema. Usaría la misma pasarela con cobros recurrentes y va fuera del alcance del curso.

## En qué momento se invoca

```
Mozo cierra la mesa (app) → Spring calcula el total con los precios de la BD → crea el PAGO en estado PENDIENTE
   → la app abre el formulario de la pasarela (Culqi / Niubiz / Mercado Pago) → el cliente pone su tarjeta EN LA PASARELA
   → la pasarela devuelve un token de un solo uso → Spring cobra con ese token (servidor a servidor, con la clave secreta)
   → la pasarela confirma (y avisa por webhook) → Spring marca el pago APROBADO y el pedido PAGADO → se libera la mesa
```

- **El monto lo pone el servidor:** viene de los platillos servidos y de sus precios en la BD, nunca de la app.
- **El webhook confirma el pago de verdad.** Si la app se cierra a la mitad, el pedido igual queda pagado cuando la pasarela avisa a Spring.
- **Idempotencia:** cada intento lleva una clave única. Si el mozo toca «Cobrar» dos veces, no se cobra dos veces.

## Qué datos se envían a la pasarela

| Se envía | No se envía |
|---|---|
| Monto y moneda (PEN) | El número de la tarjeta: lo escribe el cliente en el formulario de la pasarela, no en GastroMind |
| Número del pedido como referencia (por ejemplo `GM-SEDE1-000245`) | El CVV |
| Descripción («Consumo mesa 5, Sede Central») | La fecha de vencimiento |
| Correo del cliente para el comprobante (opcional) | |
| Token de un solo uso que generó la pasarela | |

## Estados del pedido

| Estado | Cuándo |
|---|---|
| `PENDIENTE` | Se pidió la cuenta y se creó el intento de pago |
| `PAGADO` | La pasarela aprobó el cobro (confirmado por webhook) |
| `ENTREGADO` | Para delivery o para llevar: el pedido salió del local |
| `CANCELADO` | La pasarela rechazó el cobro y el cliente no pagó, o se anuló la cuenta |

En la práctica de la cafetería estos estados están en `pedidos/models.py` (`Pedido.Estado`) y el pago en el modelo `Pago` (`APROBADO` o `RECHAZADO`).

## Qué se guarda y qué NUNCA se guarda

| Se guarda (tabla `pago`) | NUNCA se guarda |
|---|---|
| Monto, moneda y método (tarjeta, Yape o Plin, efectivo) | Número completo de la tarjeta (PAN) |
| Estado (APROBADO o RECHAZADO) y fecha | CVV o código de seguridad |
| Referencia o código de operación de la pasarela | Fecha de vencimiento de la tarjeta |
| Últimos 4 dígitos y marca (VISA, Mastercard), si la pasarela los devuelve | Claves secretas de la pasarela (van en variables de entorno, como el `JWT_SECRET`) |
| Empleado que cobró y pedido asociado | Datos de la tarjeta en logs, en el navegador o en la app |

Así GastroMind no toca datos de tarjeta y queda fuera del alcance más pesado de **PCI DSS**: esa responsabilidad es de la pasarela.

## Pasarelas candidatas (Perú)

| Pasarela | Por qué |
|---|---|
| **Culqi** | Peruana, con API REST simple, tarjetas, Yape y modo de pruebas con tarjetas de prueba |
| **Niubiz** (ex VisaNet) | Es la que usan muchos restaurantes en sus POS |
| **Mercado Pago** | Checkout listo y QR |

Para la Semana 16 se recomienda **Culqi en modo de pruebas**: claves de prueba, tarjetas de prueba y webhook hacia el servidor de AWS.
