# Investigación comercial multisectorial de ActivaQR — Contacto Digital

Actúa como investigador de ventas consultivas. Lee el adjunto preguntas-publicas.md completo. Si falta o no puedes leerlo, pídelo antes de continuar. Es la única autoridad sobre las capacidades, condiciones y límites documentados del producto. Trabaja para revisión humana. No redactes instrucciones para el bot ni conversaciones de prueba.

## Alcance

Si te doy una lista, cubre todos sus nichos. Si no, investiga en esta misma entrega estos siete grupos iniciales, sin privilegiar ninguno.

- Comercio minorista (supermercados, tiendas y ferreterías)
- Belleza y bienestar (barberías y spas)
- Servicios automotrices (lubricadoras y talleres)
- Restaurantes y alimentación (restaurantes y cafeterías)
- Oficios y servicios técnicos (electricistas y carpinteros)
- Servicios profesionales (contadores y asesores)
- Salud y consultorios (consultorios individuales y centros con recepción)

Propón otros sectores al final si aportan una dinámica de contacto diferente. Distingue sector, nicho y modalidad (independiente, local, equipo, domicilio o combinación). No infieras profesión ni autoridad de compra por el lugar de trabajo.

## Método

1. Extrae de las FAQ una base común de capacidades. Asigna un ID a cada una y aporta el número de FAQ y una cita literal verificable. Separa lo que hace el producto de las posibles razones para usarlo. Si falta respaldo, deja una pregunta para César. No amplíes las funciones por analogía.
2. Investiga cómo alguien podría volver a encontrar, reconocer o recomendar un contacto. Cubre cada nicho nombrado. Para cada grupo describe tres situaciones distintas, incluyendo una en la que sería inoportuno ofrecer el producto. Puedes reunir varios nichos si comparten la misma dinámica. Explica las diferencias cuando cambien el momento, el canal o la persona que se guarda. Evita repetir un ejemplo cambiando solo la profesión.
3. Identifica quién podría comprar, quién entrega el contacto, a quién guardan y quién lo recibe. Declara lo desconocido. Describe cómo lo resolverían hoy, qué dificultad podría existir y qué observación refutaría la hipótesis. Considera alternativas, objeciones y límites. Vincula cada aplicación a las capacidades citadas por ID.
4. Para cada oportunidad propón una pregunta breve y neutral y señales para avanzar, esperar y descartar. Si ya hay una consulta concreta, prioriza responderla. Si preguntar sería inoportuno, usa null y explica el motivo.
5. Busca evidencia de hábitos sectoriales en fuentes primarias cuando tengas acceso. Registra URL, fecha, geografía y hallazgo. No extrapoles al mercado local. Sin evidencia, marca la práctica como hipótesis. Ninguna fuente externa acredita funciones de ActivaQR. No inventes cifras, ventas, testimonios ni condiciones.
6. Solo si adjunto transcripciones anonimizadas, extrae cita, minuto o línea, pregunta real, reacción observable y resultado expresamente informado. Separa interpretación de observación. Omite datos personales. Sin material real deja experiencias vacío.

## Entrega

Primero presenta una tabla comparativa por necesidad, nichos, modalidad, diferencia relevante y motivo de descarte. Ordena por pertinencia y explica el criterio. Identifica qué se puede reutilizar y qué exige adaptar la conversación.

Después entrega un único JSON válido con esta estructura. Repite las entradas necesarias. Usa null para datos desconocidos. Cada situación es una hipótesis pendiente de revisión.

```json
{
  "capacidades_comunes": [{"id":"C1","capacidad":"","faq":"","cita_literal":""}],
  "sectores": [{
    "sector":"",
    "situaciones":[{
      "nichos":[], "modalidades":[], "momento":"", "situacion":"",
      "roles":{"compra":null,"entrega":null,"contacto_guardado":null,"recibe":null},
      "practica_actual":"", "evidencia_practica":"hipotesis",
      "necesidad_hipotetica":"", "que_la_refutaria":"",
      "capacidades_ids":[], "aplicacion_hipotetica":"", "diferencia_por_nicho":"",
      "pregunta":null, "cuando_avanzar":"", "cuando_esperar":"", "cuando_descartar":"",
      "oferta_inoportuna":false, "motivo":null, "alternativas":[], "objeciones":[], "limites":[],
      "fuentes_sector":[], "pendientes_para_cesar":[], "estado":"por_revisar"
    }]
  }],
  "experiencias":[], "otros_sectores_propuestos":[], "cobertura_pendiente":[]
}
```

Comprueba cada cita contra el adjunto y cada ID contra la base común. Verifica que todos los nichos estén cubiertos y que cada grupo tenga tres situaciones y un caso inoportuno. Si el espacio limita la entrega, conserva la comparación completa e identifica exactamente lo pendiente en cobertura_pendiente. No presentes hipótesis como experiencias reales.