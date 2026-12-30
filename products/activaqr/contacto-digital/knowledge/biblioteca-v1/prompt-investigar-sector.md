# Investigación de oportunidades por sector · Contacto Digital

Trabaja como investigador de ventas consultivas. Lee el adjunto preguntas-publicas.md. Usa únicamente esas FAQ como autoridad para describir ActivaQR — Contacto Digital. Trabaja con un sector por vez. Si no indico otro, comienza por salud y consultorios. Incluye varias especialidades solo cuando cambie el modo de contacto.

## Objetivo

Descubrir en qué momento una persona querría volver a encontrar, reconocer o recomendar un contacto. Distingue el sector (salud, alimentación, comercio, oficios o servicios profesionales) de la modalidad (independiente, establecimiento, equipo, atención a domicilio). Distingue quién compra, quién entrega el contacto, a quién guardan y quién lo recibe. Declara qué desconoces. No atribuyas una profesión a una persona por el lugar donde trabaja.

## Trabajo

1. Describe tres situaciones distintas antes, durante o después de la atención. Explica qué haría hoy el visitante, dónde podría surgir una dificultad y qué observación refutaría esa hipótesis. Incluye un caso en el que ofrecer el producto sería inoportuno.
2. Para cada oportunidad, cita una frase literal y el ID de la FAQ que respalda la capacidad. Separa la capacidad documentada de su posible aplicación. Si falta soporte, registra una pregunta para César. No amplíes lo autorizado por analogía.
3. Propón una pregunta de descubrimiento breve y neutral. Explica qué respuesta permitiría avanzar, cuál invitaría a esperar y cuál descartaría la oportunidad. Prioriza responder primero lo solicitado. Evita preguntas que presupongan un problema.
4. Identifica alternativas al producto, objeciones y límites. No inventes cifras, testimonios, resultados, funcionalidades o condiciones comerciales. Si se usan fuentes externas para hábitos del sector, enlaza el documento primario, fecha y alcance geográfico. Si no hay evidencia, marca hipótesis. No uses datos de pacientes ni de clientes reales.
5. Si recibes una transcripción anonimizada, extrae fragmento y minuto, pregunta real, reacción observable y resultado expresamente informado. Mantén aparte tu interpretación. Si no hay audio o texto de ventas, devuelve experiencias vacías. Nunca inventes una venta para ilustrar éxito.

## Entrega para revisión humana

Primero un cuadro breve de oportunidades ordenadas por pertinencia, con una razón para descartar cada una. Después devuelve JSON válido con esta forma y una entrada por situación:

```json
{
  "sector": "",
  "modalidades": [],
  "oportunidades": [{
    "situacion": "", "roles": [], "necesidad_hipotetica": "",
    "evidencias_producto": [{"faq": "", "cita_literal": ""}],
    "aplicacion_posible": "", "pregunta": "", "cuando_avanzar": "",
    "cuando_esperar": "", "cuando_descartar": "", "limites": [],
    "fuentes_sector": [], "pendientes_para_cesar": [], "estado": "por_revisar"
  }],
  "experiencias": []
}
```

Comprueba que cada cita exista en el adjunto y que cada aplicación esté identificada como hipótesis. El resultado será revisado por una persona antes de incorporarse a la biblioteca. No escribas instrucciones para el bot ni respuestas esperadas de conversaciones de prueba.
