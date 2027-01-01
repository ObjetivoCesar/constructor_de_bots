# Tarea para ActivaQR · Crear la tabla `whatsapp_continuity`

**Repositorio:** ActivaQR (`Contacto-QR-main`)  
**Base de datos:** MySQL `activaqr_prod` de ActivaQR  
**Fecha:** 2027-01-01  
**Estado:** pendiente de implementación y verificación en ActivaQR. No autoriza aplicar la migración en producción ni desplegar; eso lo autoriza César.

## Tarea principal

Crear en la base de datos MySQL de ActivaQR (`activaqr_prod`) la tabla nueva llamada exactamente **`whatsapp_continuity`**, mediante una migración nueva del sistema de migraciones de ActivaQR (con su reversa).

La tabla guarda qué conversación de ActivaQR corresponde a un contacto verificado por WhatsApp para un producto. Sirve para que, si la persona vuelve por otro QR o enlace del mismo producto, ActivaQR reutilice su conversación existente y no cree otra.

## Definición de la tabla

Antes de escribir la migración, revisar en `information_schema` los tipos exactos de las tablas existentes y usar los mismos.

Columnas:

- `company_id`: mismo tipo que `registraya_cd_conversations.company_id`.
- `product_id`: mismo tipo que `registraya_cd_conversations.product_id`.
- `contact_id`: mismo tipo que `registraya_cd_contacts.id`.
- `conversation_id`: mismo tipo que `registraya_cd_conversations.id`.
- `created_at`: `DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6)`.
- `updated_at`: `DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6)`.

Restricciones:

- Clave única por `(company_id, product_id, contact_id)`: un contacto verificado y un producto tienen una sola conversación.
- Clave única por `(company_id, product_id, conversation_id)`: una conversación no se asigna a más de un contacto y producto.
- Claves foráneas a `registraya_cd_contacts` y `registraya_cd_conversations` si los tipos y el esquema lo permiten; si no, dejar índices equivalentes.
- Motor InnoDB y mismo charset/collation que `registraya_cd_contacts`.

Es una tabla nueva: no modificar columnas existentes de `registraya_cd_contacts` ni guardar esta relación en `metadata`. La tabla solo guarda la correspondencia; no guarda mensajes, ficha, atribución, pagos ni otros datos personales.

## Por qué tabla nueva y no una columna en `registraya_cd_contacts`

La continuidad no es un dato del cliente: es una relación entre contacto, producto y conversación. Un cliente puede tener varias conversaciones del mismo producto (por distintos QR, enlaces u orígenes) y puede interactuar en más de un producto. Una sola columna en `registraya_cd_contacts` solo podría guardar un `conversation_id`: al volver por otro enlace habría que sobrescribirlo o duplicar el cliente, perdiendo conversaciones o la atribución de cada entrada.

La tabla separada permite dos reglas que una columna no puede garantizar: una sola conversación por `(company_id, product_id, contact_id)` y una conversación asignada a un solo contacto/producto. Además no toca los datos ni las columnas actuales del cliente y puede revertirse sin afectar `registraya_cd_contacts` ni `registraya_cd_conversations`. Solo si el sistema garantizara que cada contacto tiene una única conversación en toda la empresa se podría prescindir de esta tabla y consultar directamente las conversaciones.

## Uso esperado en ActivaQR

- Resolver la conversación existente de un contacto verificado dentro del mismo `(company_id, product_id)`.
- Registrar la correspondencia de forma idempotente al crear la conversación.
- Nunca mezclar contactos distintos ni conversaciones de otro producto.

## Entrega y verificación

- Migración SQL y su reversa en el repositorio de ActivaQR.
- Evidencia de `information_schema` de `activaqr_prod` mostrando la tabla `whatsapp_continuity` con sus columnas, tipos, claves únicas e índices.
- Indicar si la migración se probó en local o en entorno de pruebas. No aplicarla en producción ni desplegar sin autorización de César.
