# Relevo · Hito 5 · 5.6.1-H01 · Paso 1 de 6

César aprobó el [orden de trabajo](../references/plan-maestro-hitos.md) en la [sesión 22](../historial-sesiones/SESION-2026-12-28-22.md). Solo ActivaQR — Contacto Digital. P01 cerrado. H01 abierto. Tras el protocolo del Orquestador, presentar directamente el primer ejemplo y revisar la propuesta con César.

## Idea y revisión visual

    Cierre anterior · respuesta mostrada → intercambio íntegro → Historiador
                                                                   ↓
    Inicio del turno · antecedente disponible ←─────────────────────┘
                       + mensaje nuevo intacto
                       + ficha pertinente si existe
                       + fecha y hora anterior y actual
                                      ↓
                       Vista de entrada del laboratorio (propuesta)

Revisar qué debe estar disponible y qué conviene mostrar. Distinguir datos de conversación, ficha y referencias técnicas que controla el sistema. Preservar palabras originales para parafrasear (EVO-013). Un informe adicional nunca reemplaza el original. Ver [antecedentes](RELEVO-5.6.1-H01-historiador.md) y [ejercicio editable](5.6.1-H01-primer-contraste.md). El esquema general ya fue aceptado.

## Código y prueba después de revisar el dibujo con César

En /widget/jev.html, apps/widget/jev.html agrupa ficha, etiquetas e informe en un campo opcional. Hay hora anterior y mensaje de prueba. La interfaz advierte que el historial no se envía automáticamente. Inspeccionar apps/widget/jev.js y la entrada del backend antes de proponer cambios. Distinguir qué se muestra, qué se envía y qué se simula. Explicar archivos y prueba personal. Limitar el código al paso 1 validado. Sin tocar el widget principal, clasificación, preguntas de Jev, Comercial ni persistencia.

Caso ficticio del 28/12/2026, Bogotá, sin ficha. 10:00 cliente «Me interesa el Contacto Digital». 10:01 Alejandra «¿Quieres conocer el precio o los requisitos?». 10:02 cliente «Lo segundo». Invertir precio y requisitos en la pregunta anterior. Comprobar que cambia el antecedente, se conserva el orden literal y el mensaje nuevo permanece idéntico. César puede deducir requisitos y luego precio. Evaluar si el modelo lo interpreta corresponde al paso 2. Detenerse para validación personal.

No se aprobó el método de resumen ni la salida conjunta para ficha. El Historiador completo se diseña en el paso 5. Persistencia mediante Bibliotecario en Hito 6. Sin datos reales ni conexiones productivas.
