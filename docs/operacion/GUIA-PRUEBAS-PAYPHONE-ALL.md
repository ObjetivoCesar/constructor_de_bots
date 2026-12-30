# Guía local · PayPhone en modo prueba para ALL

**Fecha:** 29 de diciembre de 2026  
**Producto:** ActivaQR — Contacto Digital  
**Estado:** integración local implementada; conexión externa y validación funcional pendientes.  
**Fuente:** reporte de Abel del 29 de diciembre. Sus afirmaciones sobre el despliegue se distinguen de lo comprobado por ALL.

> Esta guía conserva en el workspace lo necesario para continuar. Abel menciona `docs/ALL-GUIA-INTEGRACION-CONTACTO-DIGITAL.md`, pero esa ruta **no existe en este repositorio**. No se da por recibido ni por revisado ese archivo.
>
> **Seguridad:** en la conversación se pegaron dos claves administrativas en texto claro. No se copiaron al repositorio ni se usaron. Deben considerarse expuestas y **rotarse antes de cualquier prueba**.

## 1. Qué reporta Abel sobre ActivaQR

- El panel de PayPhone está en **Prueba**. No hay un subdominio de staging: la base sigue siendo `https://activaqr.com`.
- El **Dominio web** configurado es `https://activaqr.com/`, sin `www`. En el despliegue debe existir `NEXT_PUBLIC_SITE_URL=https://activaqr.com` para que los enlaces no salgan con `www`.
- La **URL de respuesta** del panel, `https://activaqr.com/registro`, no interfiere con el flujo nuevo. La página `/pagar/payphone/<token>` entrega su propio `responseUrl` al widget, como ya hacía `/registro`.
- Para que ActivaQR use credenciales de prueba, el despliegue debe tomar de la pestaña **Prueba** estas variables: `PAYPHONE_TOKEN`, `PAYPHONE_STORE_ID`, `NEXT_PUBLIC_PAYPHONE_TOKEN` y `NEXT_PUBLIC_PAYPHONE_STORE_ID`. Los valores no se copian a esta documentación.
- Las credenciales de prueba de PayPhone quedan del lado de ActivaQR. ALL solo necesita la credencial administrativa de pruebas (`x-admin-key`) para solicitar la intención y consultar su estado.
- **PayPal no está confirmado en sandbox.** Mientras no se confirme, debe tratarse como producción y no probarse.

## 2. Contrato que consume ALL

### Crear la intención

```http
POST https://activaqr.com/api/payments/payphone/create
x-admin-key: <credencial privada de pruebas>
Content-Type: application/json

{
  "order_id": "<uuid-de-la-venta>",
  "email": "<correo-confirmado>",
  "whatsapp": "<whatsapp-confirmado>",
  "name": "<nombre-o-negocio-confirmado>"
}
```

Respuesta esperada:

```json
{
  "payment_url": "https://activaqr.com/pagar/payphone/<token>"
}
```

El token lo genera ActivaQR para cada intención. `payment_url` no es una URL fija.

### Consultar el estado

```http
GET https://activaqr.com/api/payments/status?order_id=<uuid>
x-admin-key: <credencial privada de pruebas>
```

ALL valida proveedor, orden, importe esperado y una única acreditación con transacción; si ActivaQR informa moneda, exige USD. En el adaptador de prueba solo están permitidas estas dos operaciones. **No se llama a `bot-create` ni se emiten contactos durante la prueba.**

## 3. Presentación en el widget

- César solicita abrir el formulario en el propio panel. Con PayPhone de prueba habilitado, una pulsación en el método o en «Abrir formulario de prueba» solicita el enlace de la versión confirmada. La página alojada en ActivaQR se incrusta en el diálogo y ofrece abrirla en otra pestaña si el proveedor o el navegador impiden mostrarla. No se recogen datos de tarjeta en ALL.
- ActivaQR reporta que no envía `X-Frame-Options` ni CSP, pero el iframe no está probado ni es necesario para esta integración.
- Si ALL renderizara su propio formulario de PayPhone en `http://127.0.0.1:8000`, habría que añadir ese origen al **Dominio web** del panel. El flujo actual no renderiza un formulario propio.
- Un evento del iframe, el retorno del navegador o la selección del método **no acreditan pago**. Solo cuenta la verificación independiente del servidor.

## 4. Compuerta local de ALL

`apps/api/app/checkout.py` mantiene `GATEWAY = None` para producción y solo habilita un adaptador limitado de pruebas. Configuración prevista en el servidor, nunca en el navegador:

```dotenv
ACTIVAQR_BASE_URL=https://activaqr.com
ACTIVAQR_ADMIN_KEY=
ACTIVAQR_EXTERNAL_KEY=
ALL_PAYPHONE_SHARED_TEST_CONFIRMED=0
```

- `ACTIVAQR_ADMIN_KEY` se envía como `x-admin-key`; `ACTIVAQR_EXTERNAL_KEY` es solo lectura para futuros `external/*` y no la usa el adaptador de pago. Ninguna se expone al navegador.
- Los nombres anteriores `ALL_PAYPHONE_TEST_ORIGIN` y `ALL_PAYPHONE_TEST_KEY` quedan **obsoletos**. El código conserva compatibilidad temporal, pero la configuración nueva usa los nombres de Abel.
- La clave administrativa puede tener permisos amplios en el backend desplegado, aunque el adaptador local solo invoque dos rutas. Antes de usarla hay que rotar las claves expuestas y confirmar alcance/rotación con Abel y César.
- `ALL_PAYPHONE_SHARED_TEST_CONFIRMED=1` es una autorización adicional necesaria porque el dominio de prueba coincide con el dominio público. Sin ese valor, la compuerta permanece cerrada aunque exista la clave.
- También se admite un origen aislado `sandbox`, `test`, `staging` o `pruebas` de `activaqr.com`, si Abel lo habilita en el futuro.
- El adaptador exige HTTPS, host exacto, ruta `/pagar/payphone/<token>` sin query ni fragmento, sin redirecciones y sin usar variables proxy del entorno.
- El estado de prueba no autoriza emisión: `start` y `check` están permitidos; `deliver` queda bloqueado.

## 5. Comprobación técnica local ya realizada

El 29 de diciembre se ejecutaron, sin red ni servicios externos:

- compilación de `apps/api/app/checkout.py`;
- revisión de sintaxis de `apps/widget/pagos.js`;
- pruebas con HTTP simulado: bloqueo sin confirmación del dominio compartido, aceptación explícita de `https://activaqr.com`, rechazo de `www`, rutas adicionales, otro dominio, HTTP y query, validación del cuerpo con `order_id`, correo, WhatsApp y nombre, cabecera administrativa, consulta de estado solo con `order_id`, validación de proveedor/importe/transacción, ausencia de redirecciones/proxy y bloqueo de emisión.
- Resultado: `PAYPHONE_SHARED_TEST_CHECKS_OK`.

No se comprobó: credenciales reales, despliegue de ActivaQR, `NEXT_PUBLIC_SITE_URL`, creación de una intención real, respuesta del widget de PayPhone, iframe, retorno, consulta de estado real, separación de datos, PayPal ni emisión.

## 6. Pendientes antes de una prueba real

1. César y Abel confirman que el despliegue usa token/store de **Prueba**, `NEXT_PUBLIC_SITE_URL=https://activaqr.com` y que las órdenes de prueba no contaminan operación real. PayPal sandbox se confirma por separado.
2. Abel rota las claves expuestas y entrega las nuevas por canal seguro, confirmando alcance/rotación. También comparte los tres documentos citados o su contenido, porque no están en este workspace.
3. César confirmó la rotación y autorizó exclusivamente la prueba de PayPhone al pulsar él el botón. Configurar `ACTIVAQR_ADMIN_KEY` en el servidor, habilitar `ALL_PAYPHONE_SHARED_TEST_CONFIRMED=1` solo para la prueba autorizada y recrear el servicio api. Reiniciar un contenedor existente no incorpora las variables actualizadas. Docker Compose espera asignaciones NOMBRE=valor. No incluir flechas, nombres de cabeceras ni explicaciones en la asignación. Nunca compartir el diagnóstico completo si muestra contenido privado.
4. Con datos ficticios, se crea una sola intención, se usa una tarjeta de prueba de PayPhone, se comprueba el retorno y se consulta el estado. No se repite el pago ni se ejecuta emisión.
5. César valida personalmente el resultado. Mientras tanto, esta integración sigue **implementada y verificada técnicamente de forma parcial, no validada funcionalmente**.

### Estado posterior · EVO-072
César confirmó la sustitución y revocación de credenciales y autorizó PayPhone de prueba por clic personal. Compose recreó solo api con el indicador de confirmación temporal en el entorno del proceso. Un reinicio del contenedor conserva su configuración, una recreación posterior puede desactivar el indicador si no se proporciona. No se cambió el valor predeterminado de seguridad. La disponibilidad local quedó verificada. La respuesta real, el iframe y la acreditación siguen sin validación externa. Recargar el widget antes de probar para obtener pagos.js v5.

- EVO-073 · Actualización posterior a EVO-072. Recargar memoria.html (pagos.js y pagos.css v7) y abrir Pedido y pago en la misma conversación. El servidor recupera la intención ya creada mediante status. La base configurada sigue siendo https://activaqr.com. Solo el enlace devuelto de PayPhone admite el alias www exacto, que se normaliza al dominio raíz. Se comprobó HEAD 200 sobre el enlace recuperado. Falta validar la Cajita y su retorno. Si el marco falla, usar Abrir en otra pestaña y regresar a ALL. Ya pagué solo consulta el estado. No usar tarjetas reales ni repetir un pago pendiente.
