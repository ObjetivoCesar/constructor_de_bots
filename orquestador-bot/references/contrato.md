# Contrato general del proyecto

## 1. Objetivo vigente

Construir la primera versión local de **ActivaQR — Contacto Digital** y, durante su desarrollo, registrar mediante ingeniería inversa los procedimientos que luego permitirán convertir la experiencia en una fábrica de productos empresariales inteligentes.

## 2. Alcance actual

Incluido:
- Dirección del proyecto mediante Orquestador y documentación viva.
- Un solo producto activo: Contacto Digital.
- Desarrollo y pruebas locales.
- Docker y una base de datos nueva, aislada.
- Widget local para enviar mensajes de prueba.
- Backend que utiliza un proveedor LLM mediante API.
- Mapa dinámico basado en eventos reales de ejecución.
- Conocimiento del producto, razonamiento, extracción, respuesta y persistencia conforme a hitos.
- Registro de ideas, fallos, rescates, aprendizajes y evidencias.

Fuera del alcance inicial:
- Construir Business, Catálogo o E-commerce.
- Conectar WhatsApp, Instagram, Messenger u otros canales reales.
- Escribir en bases de datos de CRM V2, Contacto-QR o sistemas productivos.
- Ejecutar cobros, pedidos o creación real de contactos.
- Desplegar en producción o en VPS.
- Implementar toda la fábrica multi-producto y su frontend definitivo.

## 3. Principios no negociables

1. La visión fundacional se conserva y se consulta antes de ampliar el alcance.
2. Los productos se construyen por separado.
3. La comprensión del lenguaje e intención corresponde al LLM, no a coincidencias rígidas de palabras.
4. Los pasos deterministas se reservan para orden, validación, permisos, seguridad y operaciones controladas.
5. Las respuestas deben apoyarse en fuentes autorizadas y vigentes.
6. El bot no promete acciones que no están autorizadas.
7. El mapa muestra eventos reales del backend y permite inspeccionar evidencia.
8. El constructor y el evaluador son responsabilidades independientes.
9. Toda idea importante conserva su linaje: origen, versiones, fallos, rescates, descartes y aprendizaje.
10. El desarrollo es progresivo e iterativo por microobjetivos observables, según `metodo-trabajo-iterativo.md`. No se avanza al siguiente microhito sin la validación explícita de César.
11. Las pruebas automatizadas son apoyo puntual y de regresión, nunca sustituto de la validación manual de César ni motivo para lanzar baterías masivas sin aprobación.
12. No se marca un trabajo terminado sin criterio de aceptación y evidencia.
13. No se conecta producción durante la primera etapa local.
14. No se guardan claves API en código, documentación versionada, frontend ni logs.

## 4. Entorno local y aislamiento

- Docker Compose será el mecanismo de entorno reproducible, sujeto al inventario técnico del Hito 1.
- PostgreSQL es la base recomendada para la nueva base local; la selección y versión deberán confirmarse tras inspeccionar dependencias y compatibilidad.
- La base tendrá nombre, usuario, contraseña y volumen nuevos. El puerto se enlazará a localhost, no a todas las interfaces.
- Cuando corresponda validar datos manualmente, se dispondrá de una herramienta visual de administración local dentro de Docker (como Adminer o equivalente adecuado) enlazada solo en local.
- La variable de conexión de la aplicación apuntará exclusivamente a la base local.
- El `.env` real no se versiona. Se mantiene `.env.example` sin secretos.
- La clave del proveedor LLM se usa en el backend. Nunca en el navegador.
- Se usarán datos sintéticos durante el desarrollo inicial.
- La única salida externa prevista es la llamada API al proveedor LLM seleccionado.

## 5. Contratos de componentes

Cada componente debe definir misión, entradas, salidas, fuentes, errores, permisos, dependencias, datos que registra y criterios de aceptación. No se exige que cada responsabilidad sea un agente separado o un servicio independiente; la división física se justifica con evidencia técnica.

## 6. Rol del Orquestador

Puede editar directamente documentos de dirección y memoria cuando registra hechos, resultados o decisiones aprobadas. Debe pedir autorización de César antes de alterar una decisión de alcance, una regla esencial, una política de seguridad o una decisión arquitectónica vigente.

## 7. Criterio de cierre

Un componente, microhito o hito se considera:
- Propuesto: descrito, no aprobado.
- Aprobado: alcance y criterio aceptados.
- Implementado: existe en el repositorio local.
- Verificado técnicamente: pruebas técnicas puntuales e inspección lo respaldan.
- Validado funcionalmente por César: César lo probó personalmente y confirmó que funciona según lo esperado.
- Cerrado: evidencia, riesgos, bitácora y aprendizaje registrados; validación y aprobación de César obtenidas.

## 8. Cambio del contrato

Los cambios se registran en `decisiones.md` y `bitacora.md`, conservando el motivo y el estado anterior. No se sobreescribe silenciosamente una decisión importante.
