# A01-ADN · ActivaQR · ADN comercial único

**27 de diciembre de 2026 · Documento único de trabajo propuesto por Astra para revisión de César.**

Reemplaza como referencia comercial a las cuatro versiones del ADN que circulan entre proyectos y a las copias manuales de precios en prompts. No autoriza a publicar precios, cambiar el catálogo ni tocar producción. **Contacto-QR gobierna precios oficiales, impuestos de la oferta, pedidos definitivos, QR y cobros** (decisión de César, bitácora del 24/12/2026). Este documento ordena el relato y las reglas; si choca con Contacto-QR, manda Contacto-QR y se corrige aquí.

Fuentes principales: [A01 · ActivaQR](A01-activaqr.md) · [A01-D · Distribución](A01-distribucion.md) · [Ficha técnica para Abel](A01-contacto-qr-handoff-abel.md) · [A03 · Modelo de comercios](../03-estrategia/06-activaqr.md) · [Base y estados](../03-estrategia/08-estados-activaqr.md) · [Estrategia comercial vigente](../03-estrategia/24-cashback-objetivo.md) · [Playbook territorial](../03-estrategia/25-playbook-territorial.md) · [Alejandra](../03-estrategia/22-alejandra-venta.md) · [Posicionamiento 2027](../Activaqr/Plan-estrategico-2027/01-Estrategia.md). Investigación de solo lectura sobre CRM V2, Contacto-QR, Bot-ActivaQR y ActivaQR2 revisada y contrastada el 27/12/2026.

Etiquetas: **Confirmado** = dicho por César o verificado en catálogo/código; **Por conciliar** = existe una cifra o condición declarada pero hay versiones en conflicto; **En revisión** = no usar en copy, bot ni promesas hasta validación legal o contractual; **Propuesta** = iniciativa no activa.

---

## ADN en 12 frases

1. ActivaQR hace que tus clientes **te encuentren cuando vuelvan a necesitarte**.
2. La entrada es Contacto Digital A03: **USD 35 + IVA al año** (total USD 40,25).
3. El comercio asociado muestra su QR; el cliente guarda el contacto y, si quiere el suyo, compra en ese mismo chat. El comercio gana **15 % (USD 5,25)** por venta cobrada y atribuida.
4. No vendemos una "tarjeta digital barata": vendemos **identidad en la agenda, vitrina, catálogo, sitio propio, control y trazabilidad**.
5. La escalera pública es **Digital → Business → Catálogo (+ PayPhone) → Sitio Web Completo**.
6. El comprador no es uno solo: profesional que pierde la segunda venta, comercio que responde pedidos todo el día y organización con varias personas o puntos.
7. La prueba es en **su teléfono**: escanear, guardar, buscar en contactos y mostrar cómo pedir el propio.
8. El precio se compara con la **venta que se perdió**, no con una cena ni con un regalo.
9. No usamos miedo legal, cifras inventadas ni promesas "de por vida".
10. Si un precio, IVA o promesa no está conciliado, el bot **cotiza o deriva**; no inventa.
11. Auditoría Operativa (ActivaQR 2), Blindaje y Estados son los motores de recurrencia; se venden solo con alcance verificado.
12. Este documento es la **única fuente comercial**; el ADN de código y los prompts se generan o se alinean desde aquí.

---

## 1. Qué existe hoy y qué lugar ocupa cada versión

| Pieza revisada | Qué es | Qué conserva | Qué no debe usarse tal cual |
|---|---|---|---|
| `CRM V2/public/Nuevo_Adn_ActivaQR.txt` (también en Contacto-QR y Bot-ActivaQR con mojibake) | Fuente cruda de conceptos, 9/05/2026 | Psicología comercial, metáforas, escalera, bloque operativo | No menciona IVA; matriz de dolor concatenada en una línea; cita "DeepSeek R4"; incluye artículos, multa FEF y garantías sin validar; precios de Auditoría en tres versiones |
| `CRM V2/lib/marketing/activaqr-adn.ts` | ADN en TypeScript para 2 endpoints de marketing | Estructura `ProductDNA`: keywords, pains, triggers, ángulo, upsell | Precios escritos a mano; `tienda_linea` con nombre "Sitio Web Completo"; Auditoría "$2,400 lifetime"; `ADDITIONAL_SERVICES` sin consumidor; sin IVA |
| `CRM V2/lib/donna/prompts/activaqr_informador_adn.md` (copia idéntica en Bot-ActivaQR) | Prompt-biblia del Informador | Keywords, dolor, simulación, preguntas, aperturas y matriz clínica | Cabecera de Auditoría "$2400 Lifetime" contra su propia matriz "$200/mes"; "DeepSeek R4"; artículos y multa; "en 15 días"; nombres de Web/Tienda mezclados |
| `ActivaQR2/adn/adn_activaqr2` | ADN evolucionado de Auditoría, 30/04/2026 | Mejor narrativa y estructura de precios por puntos | "MVP funcionando y validado" es relato interno; Lifetime "desde $2,400" sin contrato; no es ADN de toda la empresa |
| `CRM V2/lib/activaqr/brain.ts` (`PLANES`) | Tabla dura que usa el bot | Nombres y enlaces de registro | Auditoría a **$100/año**, incompatible con todo lo anterior |
| `crm-objetivo/lineas.ts` (piloto local CRM-02) | Fichas y precios del piloto de Alejandra | Digital 35, Business 100, Catálogo 200, Web como cotización | No lee el ADN; aplica IVA 15 % solo a Digital y IVA 0 % a Business/Catálogo (la bitácora del 24/12 ya pide conciliar) |
| `Contacto-QR/constants/planes.tsx`, `RegisterWizard.tsx`, `api/crm/transactions`, panel | Operación y cobro real | Nombres públicos y catálogo | Precios heredados distintos (20/60/120; 35/50/75/120; 29,99); Web único vs anual; Catálogo 20 vs 30 productos; CTA de Business y Catálogo cruzados |

**Regla de una sola fuente.** Este archivo es la referencia comercial. Para código, el esquema mínimo por producto es: `id`, `nombre_publico`, `alias`, `estado_precio`, `precio_base`, `iva`, `precio_total`, `periodicidad`, `incluye[]`, `no_prometer[]`, `keywords[]`, `sintomas[]`, `dolor`, `puente`, `prueba`, `upsell[]`, `url`, `vigencia_desde`. Cada pedido debe guardar la fotografía del precio y condiciones que compró; un cambio de tarifa no recalcula ventas ni comisiones antiguas.

---

## 2. Identidad y promesa central

**Posicionamiento (hipótesis validada en el corte del 21/12 y ratificada por la estrategia del 23/12).** Para negocios y profesionales que reciben pedidos o clientes por teléfono y WhatsApp, ActivaQR hace que el cliente guarde el contacto del negocio con una referencia reconocible y **vuelva a encontrarlo cuando lo necesita**.

- **Enemigo:** la invisibilidad en la agenda y la dependencia de redes, papel o memoria del cliente. No es "otra tarjeta", no es "otro QR".
- **Frase guía:** "Que tus clientes te encuentren cuando vuelvan a necesitarte."
- **Prueba de la idea:** una persona sale de una copiadora, cierra el navegador y más tarde necesita enviar otro archivo. ¿Encuentra a la copiadora correcta en sus contactos y le escribe? Después, ¿la dueña puede enseñar ese mismo proceso sin ayuda y atribuirse una venta si el cliente pide su propio contacto?
- **Voz de marca:** simple, concreta, sin tecnicismos de entrada; habla de escenas y resultados, no de "vCard 3.0", "API" ni "LOPDP" en la primera frase. Firme, sin miedo ni exageraciones.

**Lo que ActivaQR no es:** una tarjeta impresa, un simple enlace en bio, una agencia de publicidad, una promesa de "aparecer primero en Google" ni un seguro legal.

---

## 3. Compradores y momentos

| Comprador | Señal de que le duele | Primera oferta | Qué sigue | Evidencia |
|---|---|---|---|---|
| **Profesional o comercio que vive de la recomendación y del cliente que vuelve** (copiadoras, gabinetes, barberías, talleres, oficios) | "Me recomiendan, pero no me escriben"; guardan su contacto como "doctor", "plomero" o apodo; pierde la segunda venta | Contacto Digital A03 | Business, Catálogo, Estados | Relatos de campo en [A01](A01-activaqr.md) §3 y [A03](../03-estrategia/06-activaqr.md) |
| **Comercio que ya recibe pedidos por WhatsApp** (restaurantes, pastelerías, tiendas, distribuidores) | Responde precios y fotos todo el día; se le escapan pedidos; depende de delivery con comisión | Contacto Business o Business + Catálogo | Catálogo, PayPhone, Blindaje/Estados | ADN crudo y [ficha técnica](A01-contacto-qr-handoff-abel.md) |
| **Negocio que quiere un activo propio en internet** | "Solo tengo Instagram"; quiere SEO, dominio y página que no dependa del algoritmo | Sitio Web Completo (cotización) | Auditoría, mantenimiento | ADN crudo; precio y alcance por conciliar |
| **Organización con varias personas o puntos** (empresas con rotación, flotas, cooperativas, franquicias, colegios) | Cambia un empleado y se pierde el contacto impreso; no sabe qué pasa cuando no está; reclamos que llegan por Google | Equipos (por empaquetar) o Auditoría Operativa (ActivaQR 2) | Piloto pagado por puntos; revisar usos | [A01](A01-activaqr.md) activos dormidos; [ADN 2](../../ActivaQR2/adn/adn_activaqr2) |
| **Asociado local / exhibidor** (no es cliente final) | Ya tiene clientes en su local; quisiera un ingreso extra por recomendar | Mostrar su propio QR y explicar el beneficio | Comisión 15 % por venta cobrada | Decisión de César, [A03](../03-estrategia/06-activaqr.md) y [estrategia del 23/12](../03-estrategia/24-cashback-objetivo.md) |

**Cuidado con el avatar único.** En campo hay mujeres de 30–60 con barrera tecnológica en gabinetes, jóvenes que creen poder hacerlo todo, comerciantes tradicionales sensibles a la suma y la resta, y empresas donde una empleada de marketing filtra la decisión. El mensaje y el canal cambian por segmento. Taxis: sin ventas declaradas todavía; solo prueba acotada.

---

## 4. Catálogo único y precios de referencia

| Producto (nombre público) | Qué es y qué incluye | Precio de referencia | Estado | No prometer / pendiente |
|---|---|---|---|---|
| **Contacto Digital** | Contacto personal o de negocio con QR: foto o logo, WhatsApp, actividad/profesión y enlaces. El QR conserva una **URL fija**: al escanear o descargar de nuevo se obtiene la versión vigente. Editable: cambias el dato sin reimprimir el QR; **la copia ya guardada en el teléfono del cliente no se actualiza sola**, tras cambiar datos esenciales conviene volver a compartir el contacto. Entrega por correo/WhatsApp. | **USD 35 + IVA/año**. Con IVA 15 %: **USD 40,25** total. Base comisionable: USD 35. | **Confirmado** por César; conciliar catálogo, recibo y horas de soporte. | "Instalado para siempre", "se actualiza solo en el teléfono del cliente", "funciona en cualquier teléfono sin ayuda", "de por vida", "vCard 3.0". |
| **Contacto Business** | Vitrina digital editable desde el celular: presentación, promoción y portada móvil; puede agregarse como acceso en la pantalla de inicio cuando el navegador y el teléfono lo permiten. | **USD 100/año** | **Por conciliar** IVA, vigencia y si incluye dominio o subdominio. | App nativa; dominio propio si no está confirmado; "100 % de visibilidad"; "3 % de alcance" como dato. |
| **Business + Catálogo** | Hasta **20 productos** (ADN y piloto; la página de Contacto-QR habla de 30: conciliar), carrito, pedido estructurado por WhatsApp (producto, cantidad, subtotal y total) y stock/precios editables. | **USD 200/año**; módulo PayPhone **USD 150** setup único. | **Por conciliar** IVA, 20 vs 30 productos y si PayPhone es opcional. | Cobro automático sin PayPhone; "sin comisiones" sin aclarar la tarifa de la pasarela; "100 % del margen" como absoluto. Aclarar: sin comisión de ActivaQR sobre la venta; el medio de pago cobra su tarifa. |
| **Sitio Web Completo** (alias: Tienda en Línea / E-commerce, por cotización) | Servicio White Glove: sitio propio, hasta 100 productos, SEO. El ADN dice que incluye pasarela PayPhone y Blindaje Legal; **verificar alcance y contrato**. | **USD 1.000** — conciliar si es **pago único o anual**; IVA. No cobrar automático: cotización. | **Por conciliar**. | "Soporte VIP de por vida", "en 15 días", "incluye blindaje premium" sin contrato. No confundir con las páginas A02 (referencia de inventario: USD 200 inicial y USD 100 renovación, con excepciones). |
| **Auditoría Operativa (ActivaQR 2)** | Reportes por punto con evidencia (foto, audio, video, geolocalización), ticket numerado y seguimiento, alertas críticas por WhatsApp, informe narrativo los lunes 7:00. No es vigilancia ni encuesta: es reporte del usuario frente a un tercero imparcial. | **Starter:** USD 13/punto/mes + USD 100 setup (hasta 10 puntos). **Business:** USD 200/mes hasta 20 puntos o USD 400/mes hasta 50 puntos + USD 300 setup. **Enterprise:** cotización. **Lifetime:** "desde USD 2.400" (ventana de lanzamiento). | **Por conciliar.** La única estructura válida es la de ActivaQR 2; retirar "$100/año", "$100 + $13/punto" y "$200/mes" sueltos. | "Gratis de por vida desde el mes 25"; "DeepSeek R4"; "MVP validado" como hecho comercial; "auditor incógnito 24/7". Validar cliente, uso e ingresos del piloto. |
| **Blindaje LOPDP** (nombre de trabajo: consentimiento y trazabilidad) | Landing con consentimiento, registro de evidencia (IP, fecha, hora, versión de política) y flujo separado de la entrega del servicio; configuración de Evolution API desde el número del cliente y registro en Google Contacts, según el ADN. | **USD 300 setup + USD 15/mes** | **En revisión legal y comercial.** El flujo está documentado; falta prueba integral y dictamen jurídico. | Artículos, cifras de multas (FEF USD 194.000), "blindaje legal" como garantía, "consentimiento blindado ante un juez", "cumplimiento total". No infundir miedo. |
| **Ventas por Estados de WhatsApp** | Guardado mutuo, registro en Google Contacts y entrega de la vCard/contacto; reporte mensual de nuevos registros. Depende del flujo de consentimiento y de Evolution API. | **USD 15/mes o USD 130/año** (según ADN del bot). Setup de USD 300 compartido con Blindaje: definir si se cobra una vez. | **Por conciliar** IVA, setup compartido y operación real del flujo. | "Todos tus clientes verán tus estados"; "de por vida"; operar sin consentimiento. Solo llega a quien te guarda y te ve. |
| **Servicios adicionales** | **Pasarela PayPhone** USD 150 setup; **WiFi Estratégico** USD 45; **Formularios de pedido** USD 60/año. | Según ADN. | **Por conciliar / sin verificación funcional.** | No ofrecerlos como activos hasta probar cada uno. |

**Productos en evaluación, no empaquetados:** Equipos (varias credenciales para una empresa con cambio de empleado sin reimprimir), páginas A02 (referencia de inventario, no de este catálogo), Feria de Loja y agenda médica multiinquilino (idea, USD 30/mes sin verificar). No sumarlos a la oferta ni a la escalera sin decisión de César.

**Regla de uso del precio.** Todo lo marcado **Por conciliar** se comunica como referencia interna o "cotización personalizada"; no se publica ni se cobra automáticamente. Digital es el único precio confirmado con IVA y comisión base. Hasta que César y Abel cierren el catálogo, Alejandra no cotiza Business/Catálogo/Web/Auditoría/Blindaje/Estados como importe final: ofrece el beneficio, dice "te paso la cotización exacta" y deriva.

---

## 5. Matriz de diagnóstico: síntoma → dolor → puente → producto → prueba

| Lo que dice o hace el comprador | Dolor de fondo | Escena y puente | Producto | Cómo se prueba |
|---|---|---|---|---|
| "Ya tengo QR" | Confunde el envase con el resultado; su QR no guarda su contacto ni lo hace recuperable | "Ese QR te lleva a tu Instagram; este otro hace que te guarden y te encuentren por tu nombre o tu oficio. Probemos: escanéalo y búscame en contactos." | Contacto Digital | Demo de escanear, guardar y buscar en el teléfono del comprador |
| "Me recomiendan, pero no me escriben / no me vuelven a llamar" | Invisibilidad pasiva: guardado genérico, sin foto ni marca | "No es que tu trabajo sea malo; es que eres difícil de encontrar en el celular." | Contacto Digital | Pedirle que busque un proveedor por oficio en su agenda |
| "Me tienen como 'el mecánico' y hay tres" | La búsqueda por categoría diluye; la foto y el nombre propio compiten | "Si te guardan por lo que haces, compites contra todos. Si te guardan con tu nombre y tu foto, te encuentran a ti." | Contacto Digital | Verificar en cada dispositivo cómo aparece y qué término usa para buscar |
| "Ya tengo redes / mi hijo las maneja" | No es falta de canal: es miedo a cambiar su rutina | "No reemplaza tus redes; es el canal para el cliente que ya te conoce y quiere volver a pedirte." | Contacto Digital, Business, Estados | Mostrar cómo convive con su rutina de WhatsApp; no atacar redes |
| "Cambio precios o promociones y pierdo horas avisando"; "el cliente llegó por una promo vieja" | Fricción de actualización y desconfianza | "Actualizas desde el celular y quien escanea ve la versión vigente." | Business | Editar una promo en el momento frente a él |
| "No doy abasto con pedidos por WhatsApp"; "respondo precios todo el día" | Asfixia operativa y "catálogo humano" | "El cliente arma su pedido y a ti te llega ordenado para despachar." | Catálogo (+ PayPhone) | Armar un pedido de ejemplo y mostrar el mensaje estructurado |
| "Me entero de los problemas por Google"; "no sé qué pasa cuando no estoy" | Ceguera operativa y conflicto de interés del personal | "Un tercero imparcial recibe la queja con evidencia antes de que llegue a Google." | Auditoría Operativa | Mostrar un reporte de ejemplo y el informe del lunes |
| "Quiero vender en línea sin pagar comisiones de delivery" | Margen y autonomía | "Catálogo o sitio propio; sin comisión de ActivaQR sobre la venta. La pasarela cobra su tarifa, que te explico antes." | Catálogo / PayPhone / Web | Comparar contra su costo actual de delivery con sus propias cifras |
| "Publico en estados y solo me ven pocos" | Falta guardado mutuo y consentimiento | "Automatizamos el guardado mutuo y el registro para que quien ya te conoce vea tus estados." | Estados WhatsApp + Blindaje (en revisión) | Explicar que solo ve quien te guarda; no prometer alcance total |
| "Tengo mucho personal / varias sucursales" | No puede supervisar cada punto y teme perder control de marca | "Puedes estandarizar con credenciales por puesto (Equipos) o auditar por punto (ActivaQR 2)." | Equipos / Auditoría Operativa | Definir un piloto acotado por unidad o por puesto |

---

## 6. Objeciones reales y respuestas que funcionan

| Objeción | Qué aprendimos en campo | Respuesta y acción | Qué no hacer |
|---|---|---|---|
| "Ya tengo QR" | Unas veces lleva a Instagram, WhatsApp, TikTok o al cobro bancario; el comprador confunde el envase con el resultado | Aceptar y mostrar qué ocurre después del escaneo: guardar y recuperar | Explicar más tecnología ni menospreciar su QR |
| "Ya tengo redes / mi hijo las maneja" | Atacar redes no funciona | Presentarlo como canal adicional para quien ya paga un local físico | Decir que sus redes no sirven |
| "Nadie va a escanear / no hay internet" | En un restaurante, clientes que ya habían comprado rechazaron el QR porque su rutina era enviar la foto del plato y esperar reserva por WhatsApp; César reconoce que confrontó en lugar de aceptar el proceso | Aceptar primero su proceso; mostrar que no le cambiamos la rutina, solo el guardado | Confrontar ni decir que está equivocado |
| "Es mucha plata / está caro" | En un caso USD 135–185 no les pareció caro; se cerraron por miedo al cambio y por no entender qué compraban | Descomponer contra una venta perdida; demostrar con su propio trabajo; preguntar qué duda concreta tiene | Descontar sin diagnóstico, presionar o comparar con una cena |
| "¿Y si no se guarda? / en mi teléfono falló" | La instalación de la vCard puede fallar según el modelo de teléfono | Probar en su dispositivo, entregar por WhatsApp y acompañar con instrucciones según teléfono | Prometer "instalado para siempre" o culpar al cliente |
| "Solo quiero saber el precio" | El comprador tiene derecho a conocer un precio público sin dar datos | Dar el precio confirmado y el beneficio en una frase breve; si es un producto por conciliar, decir "cotización personalizada" y derivar | Exigir nombre o llamada para informar un precio público |
| "¿Esto es legal? / me preocupa la LOPDP" | Hay un marco legal real, pero las citas y multas del ADN no están validadas | Explicar que hay un flujo de consentimiento en revisión con especialista; no asegurar cumplimiento | Citar artículos, multas o decir "blindado ante un juez" |

---

## 7. Psicología y palancas de venta (con uso honesto)

Se conservan las palancas que funcionan en la calle y se retiran las que dependen del miedo falso o de cifras no verificadas.

| Palanca | Por qué funciona | Uso correcto | Límite que no se cruza |
|---|---|---|---|
| **La batalla por la memoria** | El cliente no es fiel a un nombre, sino a una solución que encuentra en su agenda | "¿Cómo te guardan tus clientes? ¿Te encuentran cuando te vuelven a necesitar?" | No garantizar que será "el primero" ni "eterno" |
| **La economía del arrepentimiento** | Compara el precio con el costo de una venta perdida, no con un gasto menor | "Esa venta que se llevó otro porque no te encontró, ¿vale más que USD 35 al año?" | No presentarlo como estadística ni como cálculo probado |
| **De inquilino a propietario** | Agenda, vitrina, sitio y base propia frente al terreno prestado de redes | "En Instagram eres inquilino del algoritmo; en tu vitrina o tu sitio, eres dueño." | No decir que las redes "no sirven" ni prometer control total |
| **La fricción mata la venta** | Si es difícil guardar o pedir, el cliente no lo hace | "Un escaneo, guardar, y cuando te necesiten, apareces. Si ya vendes por WhatsApp, el cliente solo arma el pedido." | No prometer 20 segundos ni "un clic" si el dispositivo requiere pasos |
| **Prueba en el teléfono del comprador** | Ver y tocar convence más que la explicación tecnológica | Escanear, guardar, buscar y enseñar el propio QR en el mismo momento | No fabricar capturas ni testimonios |
| **Interés propio del comprador** | César lo enfatiza: empezar por lo que el comprador ya quiere conseguir | Preguntar qué hace y qué le gustaría que cambiara; adaptar la escena a su oficio | No vender lo que no necesita porque está en el catálogo |
| **El tercero imparcial** (organizaciones) | El personal tiene incentivos para ocultar fallas; el cliente no se queja en recepción | "No puedes ser juez y parte. Nosotros recibimos la verdad con evidencia." | No convertirlo en vigilancia ni en amenaza al dueño |
| **Ganar por recomendar** (asociados) | El local ya tiene clientes; el riesgo es bajo si cobra por venta cobrada | "Muestras tu QR; si el cliente compra su propio contacto en ese chat, ganas USD 5,25 por venta confirmada." | No pagar por reclutar ni prometer ingresos fijos |

**Cierres que funcionan:** "¿Quieres verlo en tu teléfono?" · "¿Lo hacemos a tu nombre o al de tu negocio?" · "¿En qué momento de mañana le mostrarías esto a tu primer cliente?" · "Tus clientes ya te escriben; lo que falta es que te encuentren cuando vuelvan."

**Lo que no se dice:** "100 % de visibilidad", "el 3 % de alcance", "el 90 % de los contactos se pierden", "instalado para siempre", "se actualiza solo en el teléfono del cliente", "gratis de por vida", "te multan con USD 194.000", "en 15 días", "más de 1.000 profesionales" (sin conciliar), "DeepSeek R4", "cero comisiones" sin aclarar pasarela.

---

## 8. Aperturas por tono (sin etiquetar personalidad)

No fijar un temperamento ni deducirlo de una palabra. Adaptar solo el tono del turno y confirmar con preguntas.

| Cómo llega el turno | Adaptación | Apertura modelo |
|---|---|---|
| **Directo u ocupado** | Ir al punto, una pregunta útil | "Para ir al punto: ¿cómo pasan hoy tu contacto tus clientes?" |
| **Escéptico o analítico** | Proponer una prueba concreta antes de argumentar | "Antes de proponerte nada, hagamos una prueba con tu teléfono: busca un proveedor en tu agenda y mira qué pasa." |
| **Entusiasta** | Mostrar rápido y dejar que él decida el siguiente paso | "Puedo mostrarte cómo se ve tu contacto en el teléfono de un cliente. ¿Lo probamos?" |
| **Abrumado o con poca confianza digital** | Quitar peso, acompañar, un paso a la vez | "No necesitas saber de tecnología. Si sabes escanear un QR, ya está. ¿Te muestro?" |

Preferir "usted" o "tú" según cómo escriba el comprador; no imponer confianza ni usar jerga.

---

## 9. Recorrido comercial, demostración y cierre

### A03 · el comercio como punto de entrada

1. Ubicar al dueño o encargado; conectar con el problema ("¿cómo te vuelven a pedir otro archivo / otra cita / otro pedido?").
2. Demostrar en su teléfono: escanear el QR del local, guardar el contacto, buscarlo en la agenda y mostrar cómo se pide el propio.
3. Pedir que él lo explique a un cliente; medir si puede hacerlo solo.
4. Dejar su QR de compra asociado al punto; el cliente pide su Contacto Digital en ese mismo chat.
5. Cobrar, confirmar pago y entregar; verificar con el comprador que quedó guardado; volver al día 7.

**Atribución.** Un código por punto; precedencia escrita entre QR, visita previa y venta directa; una venta se atribuye una sola vez. No contar como venta un escaneo, una descarga, un mensaje ni una captura de pantalla: **venta = pago confirmado asociado a un pedido**.

**Comisiones y beneficios (lo que puede decirse hoy).**
- **Comercio asociado A03: 15 % sobre el precio base de USD 35 = USD 5,25 por venta cobrada y atribuida** (Confirmado). Sin inventario previo obligatorio.
- **Red de vendedores por niveles:** 30 % desde el inicio, 40 % desde 100 ventas pagadas/entregadas, 50 % desde 200; para líderes, 30 ventas personales pagadas habilitan contar el equipo; el diferencial es su porcentaje menos 30 %. Reglas de autocompras y si el asesor escala siguen pendientes de decisión de César.
- **Cashback al comprador final: 5 % (USD 1,75) por referido cobrado** — Propuesta de la estrategia vigente; no ofrecerlo como promesa pública hasta que César cierre tasa, inicio, impuestos, retiro y devoluciones.
- **Un solo beneficio por venta.** Una reventa prepagada no devenga además 15 % ni cashback. No pagar por reclutar personas. Descuentos por lote (p. ej. 50 % contra prepago) son escenarios de prueba de César, no oferta publicada.
- **Impuestos:** no presentar precio × porcentaje como neto. La liquidación de comisiones necesita matriz del contador; hasta entonces se prepara manual y se concilia.

**Cierre en caliente.** El bot o el vendedor repiten los datos esenciales antes de crear el contrato ("bote de pelotita": ante duda, preguntar). El contrato en PDF y la generación de documentos existen en Contacto-QR; no prometer cobro automático ni firma si el flujo no está probado de punta a punta.

**Renovación.** Regla confirmada por César (18/12): 50 % de descuento en la renovación anual por recomendación en video o reseña verificable. Antes de aplicarla en febrero de 2027, verificar beneficiarios, período e importe individual; no asumir que todos los clientes antiguos la tienen. Las garantías de 7 días (contacto digital) y 30 días (Auditoría) del ADN viejo están **por confirmar** en términos publicados; no prometerlas todavía.

---

## 10. Uso por consumidor

| Consumidor | Qué toma de este ADN | Regla operativa |
|---|---|---|
| **Alejandra · bot CRM V2** (Informador/closer) | Identidad, compradores, matriz de diagnóstico, objeciones, tono, aperturas y tabla de precios | Precio solo si está **Confirmado**; si está **Por conciliar**, ofrece beneficio y deriva a cotización; nunca cita artículos ni multas; un solo avance razonable por turno; si es cliente existente, pasar a soporte; confirmar antes de crear |
| **Cotizador y FB Ads Research** (`activaqr-adn.ts`) | `keywords`, `pains`, `angle`, `upsell` por producto | Regenerar el archivo desde esta tabla; retirar `$2,400 lifetime` como único precio de Auditoría; no usar `ADDITIONAL_SERVICES` como si estuvieran integrados |
| **Piloto local CRM-02** (`crm-objetivo/lineas.ts`, `razonador.ts`) | Nombres, oferta y campos por producto | Alinear Digital $35 (+ IVA 15 %), Business $100, Catálogo $200 y Web/E-commerce como cotización. El IVA 0 % local de Business/Catálogo no es tarifa oficial: conciliar con Contacto-QR. No crear pedidos reales |
| **Contacto-QR · web y panel** | Nombres públicos y narrativa de oferta | Contacto-QR es la autoridad del catálogo; corregir ahí los precios heredados, CTA cruzados y 20 vs 30 productos antes de publicar cambios |
| **Ventas de campo y asociados** | Secciones 5 a 9 y [playbook territorial](../03-estrategia/25-playbook-territorial.md) | Vender primero Contacto Digital A03; medir activación a 7 días y cobros atribuidos; no prometer comisiones distintas de las confirmadas |
| **Legal y Abel** | Hechos pendientes de validación | Bloquear copy legal, "Lifetime", garantías y promesas de "de por vida" hasta dictamen y contrato |

---

## 11. Decisiones pendientes de César

| # | Tema | Choque actual | Recomendación de Astra | Quién decide |
|---:|---|---|---|---|
| 1 | **Catálogo único e IVA** | Digital $35 + IVA; Business/Catálogo con IVA 0 % en el piloto local; Web único vs anual; precios heredados en panel | Publicar en Contacto-QR un catálogo con precio base, IVA, total, periodicidad y vigencia; una sola fuente para web, bot y piloto | César y Abel |
| 2 | **Precio de Auditoría** | $100/año, $100+$13/punto, $200/mes, $2,400 lifetime | Adoptar la estructura de ActivaQR 2 (Starter/Business/Enterprise); retirar las demás cifras de código y prompts | César |
| 3 | **Lifetime y "de por vida"** | Web "soporte VIP de por vida"; Auditoría "Lifetime"; licencia perenne sin condiciones | Retirar de todo copy público hasta definir qué se compra, qué cuesta mantener y qué pasa si no se paga anualidad | César y Abel |
| 4 | **Alcance de Web y Catálogo** | Web 1000 único/anual, con o sin Blindaje/PayPhone; Catálogo 20 vs 30 productos; Business con o sin dominio | Escribir alcance por plan y corregir nombres: `Sitio Web Completo` (cotización), `Business + Catálogo` (20 o 30), separar A02 | César y Abel |
| 5 | **Blindaje LOPDP** | Citas de artículos, multa FEF USD 194.000, "blindado ante un juez" sin dictamen; flujo Evolution/Google Contacts sin prueba integral | Validar con abogado; retirar cifras y artículos del bot y de la web; renombrar como consentimiento y trazabilidad mientras se valida; probar flujo aislado | César y abogado |
| 6 | **Garantías y promoción** | 7/30 días y 50 % de renovación por video/reseña | Confirmar condiciones publicadas antes de prometer; verificar beneficiarios e importes antes de febrero de 2027 | César |
| 7 | **Reglas de distribución** | Comercio afiliado 15 % vs red 30/40/50; asesor que escala; autocompras; impuestos de comisiones | Mantener canales separados; cerrar regla del asesor y autocompras; no automatizar netos sin matriz del contador | César |
| 8 | **Cashback 5 % y lotes prepago** | Propuesta de 5 % al comprador; escenarios de descuento mayorista | No publicar hasta definir tasa, inicio, impuestos y devoluciones; no mezclar con el 50 % de renovación | César |
| 9 | **Una sola fuente y limpieza técnica** | ADN crudo en `public/`; `activaqr-adn.ts` y prompts con copias manuales; piloto sin ADN | Sacar el ADN crudo de `public/`; generar código y prompt desde este documento; asignar responsable en Abel | César y Abel |
| 10 | **Aprobación de este ADN** | Hay cuatro versiones vivas | Adoptar este documento como ADN comercial vigente para el pilotaje de los próximos 90 días; versionar cambios con fecha | César |

---

## 12. Qué se conserva, qué se corrige y qué se retira del ADN anterior

- **Se conserva:** "la vacuna contra el olvido", "de inquilino a dueño", "terminal de pedidos autónoma", "la paradoja del juez y parte", "el limbo de los datos", la escalera Digital → Business → Catálogo → Web, la comisión del 15 % A03, la demo en el teléfono, las objeciones de campo, la confirmación antes de actuar y el tono simple.
- **Se corrige:** el precio de Auditoría (sale de ActivaQR 2); el IVA de todos los planes; la promesa del QR "dinámico" (URL fija que entrega la versión vigente; la vCard guardada no se actualiza sola); comisiones 30/40/50 según código verificado; alcance de Web/Catálogo; precio y condiciones del piloto local; nombres de productos; las aperturas por temperamento pasan a aperturas por tono del turno.
- **Se retira:** "DeepSeek R4", cifras de alcance 3 % y 90 % como datos, "100 % de visibilidad", "instalado para siempre", "se actualiza solo", "gratis de por vida", "soporte VIP de por vida", "en 15 días", "más de 1.000 profesionales" sin conciliar, artículos y multas como amenaza, "cero comisiones" sin aclarar la pasarela y la matriz de dolor en una sola línea.

---

**Cierre.** Este ADN deja una sola historia: **que te encuentren cuando vuelvan a necesitarte**, con una entrada clara (Contacto Digital A03 a USD 35 + IVA y 15 % al comercio asociado) y una escalera que solo se ofrece cuando el alcance y el precio están verificados. Lo que falta no es más copy: es la decisión de César sobre los diez puntos anteriores y la conciliación con Contacto-QR.
