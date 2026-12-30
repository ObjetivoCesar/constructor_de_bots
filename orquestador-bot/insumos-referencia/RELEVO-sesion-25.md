# Relevo para Astra · 29 de diciembre de 2026

César quiere continuar con modificaciones desde un chat nuevo en Constructor de bots. Ejecutar el protocolo del Orquestador y activar Bibliotecario de Datos. Tras el relevo breve, atender el cambio que indique César. Si no señala otro caso, priorizar 461. No reiniciar la planificación ni repetir conversaciones en su nombre.

## Punto de partida

ALL construye una fábrica de sistemas empresariales independientes. Solo ActivaQR — Contacto Digital. [Plan](../references/plan-maestro-hitos.md) 5.6.1, P01 cerrado, H01 incluido en la entrega integrada. Hitos 5 y 6 abiertos. Sesión 24 aprobó construir una unidad integrada. Ninguna aprobación automática de ADR ni de hitos. Leer [sesión 24](../historial-sesiones/SESION-2026-12-28-24.md), [sesión 25](../historial-sesiones/SESION-2026-12-29-25.md), EVO-013 y EVO-040 a 058. La próxima sesión corresponde a la 26 si sigue libre.

César escribe en el [chat de Alejandra](http://127.0.0.1:8000/widget/memoria.html) y comprueba personalmente. Prefiere esa vista a los ejemplos estáticos. Conservar Original, V1 base y V2 consultiva de salud. V1 fue su preferida inicial, pendiente negociación en ambas. V1 y V2 separan fichas por conversación. Original comparte ficha del contacto. En el mismo navegador y origen, el selector permite retomar conversaciones. No limpiar cookies. Elegir biblioteca autoriza esa ficha cuando César escribe. No mandar ensayos automáticos a proveedores. Solo comprobaciones técnicas puntuales con datos ficticios. Nunca incluir resultados esperados en los modelos.

## Incidencias al cierre · verificar nuevamente antes de intervenir

| Chat / turno | Evento | Situación |
|---|---|---|
| V2 ecc0b3b9 T1 | 461 | Nuevo y sin corregir. Traza 61861b14-223b-4633-8316-8ef25582e6b2. La clave «señales» ya se acepta. Los valores «preparación» y «decisión» con tilde fallan en SalesSignal.tipo. Proponer alias acotados a esos dos valores, conservar texto y citas, seguir rechazando tipos desconocidos. Probar revalidación local sin proveedor ni escritura permanente. |
| V2 043d1368 T1 | 442 | Razonador, alias de la clave corregido en sesión 25. Sigue processing en la base, revalidación técnica con reversión superada. |
| V2 784ab12e T2 | 434 | Historiador, etiqueta de otro turno. Corregido el control y comprobado con reversión. Sigue shown. |
| Original 4e1cda77 T4 | 152 | Historiador pendiente. Revisar además T2, que tomó «consultorio médico» por profesión. No corregir la ficha sin testigo. |
| V2 b20e69c5 T1 y T2 | 489 y 517 | Relectura completada en ambos. No equivale a aceptación comercial. |

Usar conversation_turn, turn_evidence y execution_trace en all_local en solo lectura. Comparar mensaje original, contexto, solicitud efectiva, salida bruta y validación. Conservar evento fallido y versión. «Retomar» revalida salidas de Razonador e Historiador si las entradas coinciden. Si no pasan, puede hacer otra inferencia. Dejar el botón a César. Tras corregir, comprobar técnicamente y devolver el caso.

## Dónde modificar

- [API](../../apps/api/app/integrated.py), [contratos](../../apps/api/app/memory_contracts.py), [Bibliotecario](../../apps/api/app/memory.py), [widget](../../apps/widget/memoria.js). La API corre en all_local_api y el código Python se copia a la imagen. Verificar qué versión está activa antes de dar por desplegado un cambio. Widget, prompts y biblioteca están montados. [Operación](../../docs/operacion/ENTORNO-LOCAL.md). Nunca leer ni exponer .env reales. Solo entorno local de ALL, sin producción, canales externos, pagos ni bases anteriores.
- [Prompts](../../products/activaqr/contacto-digital/evaluation/) y [conocimiento](../../products/activaqr/contacto-digital/knowledge/). FAQ v4, 111 entradas, 80 disponibles y 31 restringidas. Recorrido vigente: registro → memoria PostgreSQL → Jev → razonador → Comercial si corresponde → fuentes → biblioteca elegida para el Redactor → respuesta → confirmación visual → Historiador → escritura y relectura. No se ha implementado la [propuesta de tres llamadas](5.6.1-biblioteca-flujo.mmd).
- Reglas de César: intenciones separadas, continuidad sin saludos repetidos, burbujas breves, 1–2 emojis, escritura en vivo, CTA oportuno. Las cuatro señales miden cobertura del mensaje, no probabilidad de venta. La elección del perfil inicia la preparación, pedir faltantes en viñetas, resumen y pago al final. [Diseño de pedido](5.6.1-pedido-en-chat.md). Falta el pedido versionado y el audio integrado. No enviar a ActivaQR sin pago verificado ni conectar producción en esta etapa. La guía de Abel es interna.
- Registrar automáticamente los avances y límites en la memoria oficial. No confundir cierre del chat de trabajo con cierre funcional.
