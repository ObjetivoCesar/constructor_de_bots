# Visión fundacional del proyecto

**Naturaleza del documento:** síntesis ordenada de las ideas, ejemplos y objetivos expresados por César en sus audios, instrucciones iniciales y aclaraciones. No es una especificación técnica cerrada. Cuando una interpretación no esté expresamente decidida, se marca como intención o propuesta.

## 1. Qué se quiere construir

Construir una fábrica de sistemas inteligentes empresariales bajo la marca **ALL** (aclaración de César del 2026-12-25). No se trata de producir un chatbot aislado, sino sistemas capaces de comunicarse, comprender necesidades, consultar conocimiento, registrar información y apoyar procesos empresariales como CRM y, cuando corresponda, ERP.

La fábrica **no se limita a una sola empresa**: deberá soportar productos de distintas empresas de César (por ejemplo, ActivaQR, barberías, gimnasios, etc.), con nomenclatura técnica independiente de cada empresa y una estructura ordenada de carpetas.

La fábrica debe permitir que, desde un frontend, se incorpore un nuevo producto y se recorra un proceso ordenado para construirlo. El botón «+ Nuevo producto» representa el resultado deseado: iniciar un expediente limpio, con su propia información, fuentes, reglas, comportamiento y pruebas.

## 2. Construir producto por producto

ActivaQR tiene cuatro líneas mencionadas por César:

- Contacto Digital.
- Business.
- Catálogo.
- E-commerce.

La primera construcción será exclusivamente **Contacto Digital**. No se debe mezclar el conocimiento ni los flujos de los cuatro productos en una única bolsa. Cuando Contacto Digital esté suficientemente construido y su proceso documentado, se podrá iniciar otro producto de manera independiente.

Los componentes genéricos de la fábrica podrán reutilizarse; las configuraciones, datos, fuentes y reglas específicas deberán mantenerse separados.

## 3. Aprender mientras se construye

La fábrica todavía no se conoce por completo. Se descubrirá construyendo el primer producto y haciendo ingeniería inversa del proceso.

Se debe registrar:
- Qué idea se planteó inicialmente y por qué.
- Qué preguntas hicieron falta para entenderla.
- Qué requerimientos se extrajeron.
- Qué se implementó y en qué versión.
- Qué salió mal y qué evidencia lo demuestra.
- Qué causa se confirmó y qué quedó como hipótesis.
- Qué parte de la idea original se rescató.
- Qué se descartó y por qué.
- Qué nueva versión se decidió probar.
- Qué aprendizaje podría servir para la fábrica o solo para ese producto.

El error no se borra ni se disimula. Es parte de la historia del diseño y una fuente de aprendizaje.

## 4. Razonar, no reconocer palabras

La persona puede expresarse con palabras distintas, combinar varias intenciones, preguntar mientras entrega datos, corregir lo que dijo u omitir un campo mientras plantea otra duda.

El sistema debe comprender el mensaje mediante el LLM y mantener una conversación natural. No debe tratar la comprensión como una lista rígida de palabras clave ni convertir la atención en un formulario disfrazado.

Los pasos deterministas sí tienen lugar para ordenar procesos y proteger operaciones: permisos, validación de datos, verificación de precios autorizados, transacciones, pagos, duplicados y acciones con efectos externos. No deben sustituir la comprensión del lenguaje.

## 5. Conocimiento preparado para ser utilizado

La fuente de conocimiento debe estar organizada y permitir recuperar información precisa. No basta con almacenar documentos indiscriminadamente.

Para un elemento de conocimiento se podrán relacionar, según corresponda:
- Tema y propósito.
- Pregunta principal y variantes posibles.
- Respuesta o fragmento de información.
- Fuente, vigencia y responsable.
- Video o documento asociado.
- Descripción/transcripción del video.
- Cuándo usarlo y cuándo no.
- Si el bot puede responder autónomamente o debe consultar a César/responsable humano.

Los videos son recursos importantes. Cada uno debe tener un objetivo y contextos de uso para evitar entregarlos indiscriminadamente. Por ejemplo, un video puede explicar por qué un QR que guarda un contacto es distinto de un QR que solo abre WhatsApp.

## 6. Razonamiento e interpretación comercial

Un usuario puede describir una necesidad con términos imprecisos o interpretar un producto de manera equivocada. El razonador debe inferir lo que probablemente busca, expresar su comprensión para confirmar cuando sea necesario, orientar la conversación y reconocer cuándo una oportunidad supera el alcance del producto.

Si el usuario realmente busca otro servicio, el sistema puede recopilar contexto suficiente y derivar el caso a César o al responsable autorizado. No debe inventar que un producto resuelve algo que no ofrece.

## 7. Comunicación contextual

La respuesta debe adaptarse al negocio, público y contexto local. Un negocio en Loja puede comunicarse de manera diferente a uno en Guayaquil. Deben contemplarse formalidad, vocabulario, expresiones, diminutivos y tono.

La interpretación de lo que la persona quiere y la forma de expresarlo son responsabilidades relacionadas pero distinguibles.

## 8. Componentes conceptuales mencionados

Las responsabilidades identificadas hasta ahora incluyen:

- Orquestación general.
- Bibliotecario y administración del conocimiento/base de datos.
- Razonamiento e interpretación de intenciones.
- Extracción y actualización de datos/fichas.
- Redacción y adaptación del lenguaje.
- Constructor de código.
- Evaluador independiente del código.
- Conectores de canales.
- Backend/cerebro operativo.
- Historiador de conversaciones.
- CRM y administración de clientes.
- Seguimiento, compromisos y agenda.
- Widget/visualizador de trazabilidad.

Esta lista define responsabilidades conceptuales, no obliga a que cada una sea un microservicio, una llamada LLM o un agente autónomo. La arquitectura física se decidirá después de inspeccionar el proyecto y sus necesidades.

## 9. Control visible del desarrollo

César quiere poder escribir mensajes de prueba en un widget y observar cómo los procesa el sistema. El mapa dinámico debe ser un instrumento central de supervisión: mostrar qué componentes intervinieron, qué información entró y salió, qué fuente se consultó, qué se guardó, dónde se produjo un fallo y cuánto tardó.

El mapa debe representar ejecución real y permitir investigar cada paso. No debe inventar etapas ni simular actividad.

## 10. Entorno inicial

La primera etapa se trabaja en local, con Docker y una base de datos nueva, aislada de producción. El primer input será un widget de pruebas. El backend llamará a un proveedor LLM mediante API, con credenciales configuradas localmente en `.env`.

No se conectará producción ni canales comerciales en esta etapa. Las decisiones concretas de framework, ORM, modelo y proveedor se tomarán tras inspeccionar el repositorio y comparar opciones.

## 11. Resultado final buscado

Una fábrica con frontend de incorporación de productos que guíe el levantamiento de información, organice el conocimiento, transforme requisitos en componentes funcionales, supervise la construcción, evalúe el código, pruebe el resultado y conserve la experiencia.

Cada producto se construye por separado. Cada construcción perfecciona la fábrica. La meta es que añadir un producto sea un flujo limpio de principio a fin, no copiar una solución anterior y esperar que encaje.

## 12. Límites de interpretación

Esta visión no aprueba todavía un framework, ORM, proveedor LLM, esquema de tablas, número de agentes, tecnología RAG, canal comercial ni diseño final del frontend. Esos puntos necesitan análisis y decisiones registradas. La visión sirve para detectar desviaciones, no para reemplazar el diseño técnico.

## 13. La intención debe poder comprobarse · César, sesión 58

> Entonces muchas de las cosas que hacen ustedes yo no las puedo ver, no las puedo visualizar. Recibo información que ustedes me dan por correcta, pero en la práctica puede que se hayan obviado muchas cosas en estos dos chats que acabas de tener, dos últimas respuestas.

Para que César pueda corregir una interpretación sin leer código, conservar su petición original, mostrar qué entendió el sistema, qué casos incluye y excluye, qué evidencia obtuvo de cada fuente y qué quedó sin resolver. Una respuesta puede ejecutar perfectamente una interpretación equivocada. Las correcciones deben quedar como ejemplos comprobables para la siguiente versión.

La estrategia comercial busca que una persona pueda elegir servicios de varias empresas. Contacto Digital es la puerta de entrada por sencillez y precio. La familiaridad a través de estados de WhatsApp y la contratación posterior por confianza son una hipótesis comercial de César. Solicitar una vCard no acredita haber agregado un contacto, visto un estado ni comprado. Cada empresa conserva sus propios expedientes. Cualquier comparación interna requiere autorización independiente.

[Palabras originales para Astra Comercial](../historial-sesiones/SESION-2026-12-31-58.md) · [Aplicación al caso de Dona y al encargo de Abel](../insumos-referencia/ABEL-ACTIVAQR-BIBLIOTECARIO-58.md). Visión, sin ampliar los permisos del bot público.
