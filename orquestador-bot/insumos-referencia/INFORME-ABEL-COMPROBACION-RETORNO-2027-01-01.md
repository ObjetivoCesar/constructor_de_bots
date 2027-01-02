# Para Abel · Comprobación de pago y regreso al chat de ActivaQR

Abel, revisamos el flujo de ALL en la versión 8ad8ad9. Te compartimos la secuencia vigente y la propuesta para añadir «Volver al chat» después de pagar o subir un comprobante.

## 1. Qué envía «Ya pagué, comprobar»

El navegador hace una petición del mismo origen, con la sesión del chat, sin cuerpo y sin parámetros de consulta.

```http
POST /api/chat/{conversation_id}/pay/status
```

ALL valida la sesión y obtiene el pedido y el proveedor activo de chat_payment. Si ya tiene la entrega guardada, devuelve esos enlaces sin volver a emitir. Si falta la entrega, el backend usa el adaptador de ActivaQR. Para el caso investigado la llamada se construye así, según el contrato y el estado guardado.

```http
GET https://activaqr.com/api/payments/status?order_id=ALL-1BE939F4&provider=transfer
Accept: application/json
User-Agent: ALL-ActivaQR-Adapter/1.0
x-admin-key: <credencial solo del servidor>
```

El proveedor puede ser transfer, paypal o payphone. No se envía el archivo, la URL del comprobante, el texto del cliente, el enlace del chat ni una declaración de pago. No se ejecuta captura de PayPal desde este botón. Los logs de ALL registran la entrada del navegador. El ejemplo anterior se reconstruyó desde el código, no es una captura de red.

Para dar el pago por verificado, ALL exige success=true, order_id coincidente, verified=true y un arreglo payments con exactamente una entrada verified para el proveedor activo. Deben coincidir importe en centavos y moneda USD. verified_at debe ser una fecha ISO válida. Si la entrada incluye order_id debe coincidir. PayPal y PayPhone requieren además provider_transaction_id no vacío. Hoy ALL espera 4025 centavos para transferencia y PayPal y 4250 para PayPhone.

Si el pago sigue pendiente, ALL conserva el pedido. Si se verifica, valida correo y contacto, sincroniza la ficha y solicita la emisión. Ejemplo con valores ilustrativos para el contacto.

```http
POST https://activaqr.com/api/orders/bot-create
Content-Type: application/json
x-admin-key: <credencial solo del servidor>
```

```json
{
  "order_id": "ALL-1BE939F4",
  "contact_id": "<id del contacto en ActivaQR>",
  "plan": "digital",
  "confirmado": true,
  "payment_verified": true,
  "payment_method": "transfer",
  "expected_amount_cents": 4025,
  "send_email": true
}
```

Según la ficha se añaden foto_url, bio, productos_servicios, etiquetas, google_business, instagram, facebook, linkedin, tiktok, youtube, x y menu_digital. La emisión debe conservar la idempotencia por pedido. ALL valida y guarda card_url, vcf_url y qr_url en chat_payment.delivery. El indicador verified que ve el widget depende de que exista la entrega completa. Un fallo al emitir después de verificar requiere revisar la entrega, nunca repetir el pago.

## 2. Dónde se guarda la conversación

La URL pública documentada del widget es https://activaqr-chat.178.238.238.158.sslip.io/chat/ . Conviene configurar el origen por entorno y confirmar que coincida con el que abrió el cliente. El chat no genera una URL pública permanente distinta por conversación.

| Ubicación | Función |
|---|---|
| ALL · conversation.id | UUID del hilo. conversation_turn y conversation_message contienen los turnos y mensajes. |
| ALL · chat_payment | Relaciona order_id con conversation_id, provider, amount_cents, remote_contact y delivery. payment_url abre la pasarela, no el chat. |
| ALL · whatsapp_continuity | Relaciona empresa, producto y contacto con el hilo que debe retomarse. La relación existe en el caso revisado. |
| ActivaQR · Bibliotecario | ALL envía external_conversation_id a bibliotecario/v1/conversations con el prefijo configurado, por defecto ALL-, y el UUID completo. El identificador remoto de la conversación es independiente. La continuidad se consulta en bibliotecario/v1/whatsapp-continuity. |
| ALL · handoff | Guarda el hash del boleto de entrada. La URL /h/{token} se genera al emitirlo y es de un solo uso. No sirve como enlace de regreso. |

Para localizar el caso, el pedido es ALL-1BE939F4 y el UUID del hilo en ALL es 1be939f4-98de-4fe6-98f3-c6857cae2b90. El código corto del pedido no permite reconstruir el UUID completo ni autenticar al cliente.

## 3. Botón de regreso propuesto

Para clientes que iniciaron el pago desde ALL, muestra «Volver al chat» al finalizar el pago o al recibir un comprobante. En una transferencia pendiente usa «Comprobante recibido, pendiente de revisión». El botón debe navegar a la página del widget en el navegador original. Si la página está dentro de un iframe, evita cargar todo el chat dentro de la pasarela. Usa navegación superior por clic cuando esté permitida.

```html
<a href="https://activaqr-chat.178.238.238.158.sslip.io/chat/"
   target="_top" referrerpolicy="no-referrer">Volver al chat</a>
```

En el mismo navegador y con sesión vigente, el widget llama a POST /api/chat/open y ALL recupera el hilo y el pedido. La sesión firmada de entrada se llama all_handoff_session. En visitas web directas se usa all_chat_session. Ambas cookies duran hasta 24 horas. ActivaQR no necesita leerlas ni copiarlas. No llames desde la pasarela a /api/chat/{id}/pay/status, ya que ALL exige mismo origen. Volver al chat no verifica automáticamente el pago. Hoy el usuario debe pulsar «Ya pagué, comprobar».

Si se abre otro navegador, cambia el dominio o caduca la sesión, el enlace fijo no garantiza recuperar el mismo hilo. En ese caso debe recuperarse la identidad desde el canal original. Para garantizar un regreso entre navegadores proponemos acordar un boleto nuevo de corta duración y un solo uso, emitido por ALL tras validar la identidad y la relación con el pedido. Esa extensión aún no existe. No usar un UUID, teléfono u order_id como autorización de acceso ni pasar credenciales en la URL.

Actualmente payments/chat/create envía order_id, method, name, email y whatsapp. payments/chat/change-method envía order_id, current_method, new_method e idempotency_key. Ninguno envía una return_url. Para la primera versión basta configurar el destino fijo de ALL en las páginas de ActivaQR. Si se necesita diferenciar orígenes, acordemos un identificador de canal validado en backend que se conserve al cambiar de método.

## 4. Revisión solicitada del pedido ALL-1BE939F4

El 1 de enero de 2027, hora de Bogotá, ALL recibió cinco cambios a las 18:49:47, 18:52:37, 18:55:33, 18:57:56 y 18:59:35. Las consultas de estado llegaron a las 18:51:56 y 18:58:11. El cliente informó que subió una imagen por error. El pedido quedó en transferencia, USD 40.25, sin entrega en ALL. Los HTTP 200 de ALL incluyen rechazos controlados y no identifican por sí solos el resultado remoto.

Abel, por favor revisa en ActivaQR los eventos del pedido en registraya_payment_orders y registraya_payment_method_changes y los logs de payments/chat/change-method. ¿Qué código devolvió cada intento? ¿Había comprobante en revisión antes del primer intento y existió algún pago verificado? Basta confirmar estados, métodos y horas, sin adjuntar imágenes, enlaces privados ni credenciales.

Si se confirma receipt_under_review, proponemos mantener el bloqueo y habilitar revisión por personal autorizado para marcar un archivo equivocado como rechazado, conservar su historial y permitir el cambio solo si no existe pago en curso ni verificado. Por favor confirma si ya existe esa operación. Esta solicitud es de diagnóstico, sin modificar el pedido.
