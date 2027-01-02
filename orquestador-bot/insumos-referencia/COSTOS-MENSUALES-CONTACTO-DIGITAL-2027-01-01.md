# ActivaQR · Contacto Digital — presupuesto mensual de atención

**1 de enero de 2027 · USD · Escenario de planificación para César**

Con 1.000 interesados y un cierre del 7 %, se venden 70 Contactos Digitales. A USD 35 antes de IVA son **USD 2.450 de ingresos base**. Con una respuesta de servicio de WhatsApp que lleva al chat web por persona, el presupuesto central de IA y Meta es **USD 81,59 al mes**. Si las 15 respuestas por persona se entregaran por WhatsApp, ascendería a **USD 239,79**.

## Comparación por canal

Asumimos un número comercial, destinatarios de Ecuador (+593), el cupo mensual íntegro disponible, conversaciones iniciadas por el cliente y respuestas de servicio dentro de la ventana de 24 horas. No aplicamos descuentos especiales por anuncios. Mantenemos la misma conversión y 15 turnos de IA por persona en cada fila para aislar el efecto del canal.

| Recorrido por persona | Salientes de servicio por WhatsApp al mes | Meta | IA de texto | Total | Costo por venta | Ingresos menos IA y Meta |
|---|---:|---:|---:|---:|---:|---:|
| Todo en el widget web | 0 | 0,00 | 81,59 | 81,59 | 1,17 | 2.368,41 |
| Un enlace de servicio y el resto en el widget | 1.000 | 0,00 | 81,59 | 81,59 | 1,17 | 2.368,41 |
| Dos mensajes de servicio y el resto en el widget | 2.000 | 11,30 | 81,59 | 92,89 | 1,33 | 2.357,11 |
| 15 respuestas de servicio por WhatsApp | 15.000 | 158,20 | 81,59 | 239,79 | 3,43 | 2.210,21 |

El saldo es parcial. Faltan publicidad, servidor, comisiones de cobro, tarifas de intermediarios de WhatsApp, soporte, costos internos de ActivaQR como OCR, impuestos y otros gastos. No se contabiliza el IVA ni el recargo de PayPhone como ingreso propio. Las llamadas a la API de ActivaQR no tienen una tarifa por operación documentada en esta estimación.

### Cómo contar los mensajes de Meta

La [documentación técnica de Meta](https://developers.facebook.com/documentation/business-messaging/whatsapp/pricing/#free-tier-of-monthly-service-messages) indica 1.000 mensajes de servicio entregados gratis al mes por número. El cupo se comparte con cualquier otra atención en ese número. Solo cuentan los salientes entregados por WhatsApp. Una respuesta dividida en varias burbujas enviadas por separado puede consumir varias unidades. Los mensajes entrantes y las burbujas del widget web no consumen este cupo.

Para Ecuador se usa la región Resto de Latinoamérica y la [tabla en USD de enero de 2027](https://meteor.com.co/en/recursos/costo-api-whatsapp). Servicio y utilidad cuestan USD 0,0113 por mensaje facturable y marketing USD 0,0740. La [actualización de precios de octubre de 2026](https://support.twilio.com/hc/en-us/articles/53100480177819-Notice-Changes-to-WhatsApp-s-Pricing-October-2026) distingue las plantillas de utilidad de las respuestas libres de servicio.

- Servicio mensual en un número = máximo entre 0 y (salientes entregados − cupo disponible) × 0,0113. Con 15.000 salientes, 14.000 × 0,0113 = USD 158,20.
- Si los 15 mensajes incluyen ambos lados y se reparten a medias, serían en promedio 7.500 respuestas, 6.500 facturables y USD 73,45 de Meta. Con 7.500 turnos de IA al costo medio de la muestra serían USD 40,79 de IA y USD 114,24 en total. Si se usa el widget tras un solo enlace de servicio, serían USD 40,79 en total.
- Si el enlace se envía como plantilla de utilidad, 1.000 entregas cuestan USD 11,30. Si es marketing, USD 74. La categoría depende de la finalidad y de las reglas de Meta. Si el número ya consumió el cupo, 1.000 enlaces de servicio adicionales cuestan USD 11,30.
- Si además de 15 respuestas por WhatsApp se envía un enlace de servicio adicional por persona, el total de Meta sube a USD 169,50. Entregar el QR y la vCard en el chat web no añade mensajes de Meta.

## API de inteligencia artificial

El motor integrado usa Jev para clasificar, DeepSeek Flash para razonar, seleccionar información comercial cuando corresponde, redactar e historizar, y Groq para audios. El resultado de una conversación no equivale a una llamada por turno.

La muestra agregada del último hilo de prueba tiene 14 turnos, 60 ejecuciones registradas de DeepSeek con respuesta y 14 de Jev. Incluye seis fallos de validación de DeepSeek que generaron texto. El cálculo incluye ese trabajo. No se guardaron textos personales en este informe.

| Función | Ejecuciones | Caracteres de entrada | Caracteres de salida |
|---|---:|---:|---:|
| Razonador | 15 | 229.457 | 10.656 |
| Comercial | 12 | 179.482 | 587 |
| Redactor | 14 | 307.743 | 5.241 |
| Historiador | 19 | 230.723 | 30.886 |
| Total DeepSeek | 60 | 947.405 | 47.370 |
| Jev | 14 | 363.876 | Sin cargo de salida |

La evidencia de ALL guarda instrucciones, datos y resultado, pero no desglosa los tokens facturados y los aciertos de caché en estos turnos. Se aproxima cada token a tres caracteres y se escala cada columna por 15.000 / 14. Es una proyección de un caso con reintentos. El historial crece con los turnos y los clientes que abandonan temprano pueden consumir menos.

| API | Consumo mensual estimado | Tarifa y supuesto | USD |
|---|---:|---|---:|
| [DeepSeek Flash](https://api-docs.deepseek.com/quick_start/pricing/) | 338,36 M de entrada y 16,92 M de salida | Por millón sin caché, 0,15 entrada y 0,60 salida fuera de pico, 0,30 y 1,20 en pico. Hipótesis de 25 % en pico | 76,13 |
| [Jev](https://typesafe.ai/pricing) | 129,96 M de entrada | 0,042 por millón de entrada, salida gratuita | 5,46 |
| [Groq Whisper Large v3 Turbo](https://console.groq.com/docs/model/whisper-large-v3-turbo) | Caso base sin notas de voz | 0,04 por hora facturable. Un audio de 30 segundos por cliente añadiría unos 0,33 al mes | 0,00 |
| **Total estimado** | **15.000 turnos** | **USD 0,0816 por interesado** | **81,59** |

M significa millones. El horario pico publicado de DeepSeek corresponde en Ecuador continental a 20:00–23:00 del día anterior y 01:00–05:00 del día correspondiente a los días laborables UTC definidos por el proveedor. Con el mismo volumen sin caché, toda la actividad fuera de pico daría USD 66,36 de IA y toda en pico USD 127,27. Son escenarios horarios, no límites garantizados. La caché puede reducirlos. Con 25 % en pico y entre 2,5 y 3,5 caracteres por token, la estimación varía de USD 69,93 a USD 97,91.

## Recomendación y comprobación

Mantener la entrevista, el QR y el archivo de contacto en el chat web. Si el cliente entra desde WhatsApp, concentrar la bienvenida y el enlace en una sola respuesta de servicio cuando corresponda. A igualdad de conversión se ahorrarían USD 158,20 mensuales frente a 15 respuestas por WhatsApp. Ese ahorro equivale a unas 4,52 ventas base. Si pasar al widget costara cinco ventas al mes, los USD 175 de ingresos perdidos superarían el ahorro en Meta, antes de otros costos.

Para validar el presupuesto, medir interesados únicos, visitas efectivas al widget, ventas por canal y mensajes salientes entregados por categoría. Conciliar con las facturas de DeepSeek, Jev, Groq y WhatsApp. Reemplazar la aproximación por caracteres cuando estén disponibles los tokens reales de entrada con y sin caché, salida, horario y segundos de audio facturables.
