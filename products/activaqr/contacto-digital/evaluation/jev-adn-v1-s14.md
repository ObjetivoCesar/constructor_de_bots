# Jev con ADN comercial · Sesión 14

Comparación exploratoria local de cuatro mensajes manuales con informe vacío. Jev 1.14.0, 26 preguntas 56977be26f21 y lab-1. Cada par usa el mismo texto, primero sin contexto adicional y luego con [ADN y ejemplos](adn-jev-v1.md). [Datos originales](jev-adn-v1-s14.jsonl) · [Mensajes y procedimiento](comparar_adn.py). Ejecutar otra vez genera consumo.

Las cantidades en USD son estimaciones con la [tarifa pública](https://typesafe.ai/pricing) de 0,042 por millón de tokens de entrada. La confianza la declara el modelo. Las diferencias no equivalen a aciertos. El contexto se ajustó con conocimiento de estos casos. Sin calificación ni cambio de KPI.

En los cuatro pares se mantuvo el flujo. TikTok sigue fuera de Directo y su control difiere del Soporte histórico. En restaurante se infiere cobertura sin verificar requisitos adicionales. En médico se corrige la confusión de agenda pero Digital sigue sin confirmarse. En halago mejora la finalidad y lab-1 conserva la tarea genérica.

- ADN False · 16429 tokens · USD 0.000690018 por los cuatro mensajes
- ADN True · 22393 tokens · USD 0.000940506 por los cuatro mensajes

## TikTok

Sin ADN · 4108 tokens · USD 0.000172536 · 346 ms · comercial aclarar

Con ADN · 5599 tokens · USD 0.000235158 · 259 ms · comercial aclarar

| Pregunta | Sin ADN y confianza | Con ADN y confianza | Cambió la opción |
|---|---|---|---|
| flujo | comercial 37 % | comercial 74 % | — |
| producto | indeterminado 96 % | indeterminado 96 % | — |
| problema | no 94 % | no 100 % | — |
| sentido | busca 77 % | busca 60 % | — |
| agenda | ninguna 99 % | ninguna 100 % | — |
| limite | ninguno 100 % | ninguno 100 % | — |
| finalidad | indeterminado 67 % | indeterminado 91 % | — |
| compra | no 100 % | no 100 % | — |
| encaje | indeterminado 97 % | indeterminado 96 % | — |
| molestia | no 100 % | no 100 % | — |
| etapa | explorar 95 % | explorar 62 % | — |
| retomar | no_aplica 82 % | no_aplica 67 % | — |
| rol | indeterminado 40 % | indeterminado 44 % | — |
| incidencia | funcionamiento 100 % | funcionamiento 58 % | — |
| vendedores | indeterminado 29 % | no_aplica 53 % | Sí |
| tramite | no_aplica 55 % | no_aplica 55 % | — |
| directo | no_aplica 40 % | indeterminado 45 % | Sí |
| destino | empresa 87 % | empresa 70 % | — |
| humano | hablar 38 % | ninguna 42 % | Sí |
| relacion | inicia 82 % | inicia 84 % | — |
| segunda | indeterminado 15 % | indeterminado 28 % | — |
| actividad | indeterminado 78 % | indeterminado 71 % | — |
| objetivo | indeterminado 25 % | indeterminado 63 % | — |
| dolor | no_aplica 45 % | indeterminado 66 % | Sí |
| objecion | indeterminado 34 % | indeterminado 64 % | — |
| fidelizacion | primer_uso 83 % | indeterminado 43 % | Sí |

## Restaurante

Sin ADN · 4117 tokens · USD 0.000172914 · 196 ms · comercial catalogo

Con ADN · 5608 tokens · USD 0.000235536 · 174 ms · comercial catalogo

| Pregunta | Sin ADN y confianza | Con ADN y confianza | Cambió la opción |
|---|---|---|---|
| flujo | comercial 84 % | comercial 92 % | — |
| producto | catalogo 96 % | catalogo 89 % | — |
| problema | no 94 % | no 98 % | — |
| sentido | busca 70 % | busca 89 % | — |
| agenda | ninguna 99 % | ninguna 100 % | — |
| limite | ninguno 99 % | ninguno 100 % | — |
| finalidad | indeterminado 63 % | indeterminado 60 % | — |
| compra | no 96 % | no 88 % | — |
| encaje | adicional 48 % | cubierta 19 % | Sí |
| molestia | no 98 % | no 92 % | — |
| etapa | explorar 69 % | explorar 71 % | — |
| retomar | no_aplica 78 % | no_aplica 82 % | — |
| rol | cliente 34 % | no_aplica 89 % | Sí |
| incidencia | funcionamiento 44 % | indeterminado 31 % | Sí |
| vendedores | indeterminado 36 % | no_aplica 68 % | Sí |
| tramite | proveedor 29 % | no_aplica 68 % | Sí |
| directo | no_aplica 35 % | no_aplica 33 % | — |
| destino | empresa 84 % | empresa 73 % | — |
| humano | ninguna 53 % | ninguna 28 % | — |
| relacion | inicia 76 % | inicia 90 % | — |
| segunda | indeterminado 36 % | comercial 22 % | Sí |
| actividad | servicios 83 % | indeterminado 23 % | Sí |
| objetivo | pedir 52 % | pedir 56 % | — |
| dolor | no_aplica 52 % | indeterminado 47 % | Sí |
| objecion | indeterminado 48 % | indeterminado 45 % | — |
| fidelizacion | primer_uso 30 % | no_aplica 57 % | Sí |

## Archivo del médico

Sin ADN · 4108 tokens · USD 0.000172536 · 206 ms · comercial business

Con ADN · 5599 tokens · USD 0.000235158 · 258 ms · comercial digital

| Pregunta | Sin ADN y confianza | Con ADN y confianza | Cambió la opción |
|---|---|---|---|
| flujo | comercial 69 % | comercial 99 % | — |
| producto | business 21 % | digital 86 % | Sí |
| problema | no 60 % | no 100 % | — |
| sentido | busca 80 % | busca 93 % | — |
| agenda | consulta 57 % | ninguna 100 % | Sí |
| limite | ninguno 100 % | ninguno 100 % | — |
| finalidad | propio 89 % | propio 99 % | — |
| compra | no 20 % | si 46 % | Sí |
| encaje | indeterminado 31 % | cubierta 46 % | Sí |
| molestia | no 100 % | no 100 % | — |
| etapa | cotizar 89 % | cotizar 84 % | — |
| retomar | no_aplica 72 % | no_aplica 84 % | — |
| rol | cliente 59 % | no_aplica 87 % | Sí |
| incidencia | pago 39 % | no_aplica 48 % | Sí |
| vendedores | indeterminado 27 % | no_aplica 77 % | Sí |
| tramite | privacidad 28 % | no_aplica 73 % | Sí |
| directo | no_aplica 43 % | no_aplica 45 % | — |
| destino | empresa 78 % | empresa 87 % | — |
| humano | hablar 39 % | ninguna 39 % | Sí |
| relacion | inicia 73 % | inicia 85 % | — |
| segunda | ninguna 34 % | ninguna 39 % | — |
| actividad | indeterminado 46 % | indeterminado 57 % | — |
| objetivo | pedir 85 % | guardar_contacto 47 % | Sí |
| dolor | no_aplica 46 % | no_aplica 44 % | — |
| objecion | precio 84 % | precio 81 % | — |
| fidelizacion | primer_uso 45 % | no_aplica 65 % | Sí |

## Felicitación

Sin ADN · 4096 tokens · USD 0.000172032 · 216 ms · directo revisar solicitud

Con ADN · 5587 tokens · USD 0.000234654 · 253 ms · directo revisar solicitud

| Pregunta | Sin ADN y confianza | Con ADN y confianza | Cambió la opción |
|---|---|---|---|
| flujo | directo 100 % | directo 100 % | — |
| producto | indeterminado 100 % | indeterminado 100 % | — |
| problema | no 100 % | no 100 % | — |
| sentido | ninguna 100 % | ninguna 100 % | — |
| agenda | ninguna 100 % | ninguna 100 % | — |
| limite | ninguno 100 % | ninguno 100 % | — |
| finalidad | indeterminado 43 % | no_aplica 85 % | Sí |
| compra | no 100 % | no 100 % | — |
| encaje | indeterminado 85 % | indeterminado 79 % | — |
| molestia | no 100 % | no 100 % | — |
| etapa | no_aplica 93 % | no_aplica 90 % | — |
| retomar | no_aplica 93 % | no_aplica 92 % | — |
| rol | no_aplica 95 % | no_aplica 99 % | — |
| incidencia | no_aplica 99 % | no_aplica 82 % | — |
| vendedores | indeterminado 45 % | no_aplica 81 % | Sí |
| tramite | no_aplica 79 % | no_aplica 91 % | — |
| directo | halago 73 % | halago 92 % | — |
| destino | empresa 55 % | no_aplica 50 % | Sí |
| humano | ninguna 53 % | ninguna 42 % | — |
| relacion | inicia 70 % | inicia 62 % | — |
| segunda | no_aplica 66 % | ninguna 43 % | Sí |
| actividad | indeterminado 57 % | no_aplica 52 % | Sí |
| objetivo | no_aplica 66 % | no_aplica 71 % | — |
| dolor | no_aplica 86 % | no_aplica 62 % | — |
| objecion | no_aplica 72 % | no_aplica 92 % | — |
| fidelizacion | satisfaccion 79 % | satisfaccion 74 % | — |
