# Conocimiento por empresa y producto

Implementación local de la sesión 61. [Migración 12](../../db/migrations/20270101000012_knowledge_graph.sql) y [operaciones del Bibliotecario](../../apps/api/app/knowledge_graph.py). Ensayo en PostgreSQL 18 desechable. Pendiente de validación personal y activación. El [mapa técnico](GRAPHIFY.md) solo conoce la estructura de código y tablas.

## Al crear una empresa

1. La fila de empresa es la raíz. Al crear el producto, la vista `knowledge_root` proyecta el vínculo empresa → producto automáticamente, también para filas preexistentes. Los cambios de nombre se reflejan al leer. Sin producto activo se deniega la consulta. Nunca se clonan datos de otra empresa.
2. El servidor resuelve empresa, producto y conexión con `scoped_transaction`. Comprueba con `graph(db, scope)` los identificadores y nombres. Un alta limpia tiene una raíz y cero hechos. Un ámbito ausente, incompatible o inactivo es un error. Verifica que otra cuenta o producto no pueda recuperar sus hechos.
3. Identifica fuentes autorizadas de la empresa y del producto. Para cada dato registra sujeto, propiedad estable, valor, referencia a su fuente y motivo. Por ejemplo, empresa → horario → lunes. Incluso un dato de empresa queda restringido al producto autorizado. Ningún producto hereda datos de otro.

## Aprendizaje controlado

Un responsable revisa la fuente y autoriza el dato. El servicio editorial debe autenticar al responsable y comprobar que puede operar en ese ámbito antes de llamar a `publish(db, scope, editor, Publication(...))`. La identidad del editor viene del servidor. El contrato exige petición UUID, sujeto `company` o `product`, propiedad `predicate`, valor `value`, fuente `source_ref`, motivo `reason` y versión previa `expected_revision` (0 para alta). Una propiedad tiene un valor vigente por sujeto y ámbito. Para corregir o retirar, usa otro UUID y la versión vigente. Una retirada usa valor nulo y deja el historial. La versión anterior sigue auditándose en `knowledge_revision`.

El bot solo consulta. Para el ensayo se crea un rol editorial independiente sin privilegios de administrador ni bypass de RLS, con lectura de las tablas de ámbito y vistas del grafo, lectura e inserción de revisiones. No conceder inserción al bot. Las credenciales editoriales, interfaz de revisión y verificación del origen quedan fuera del canal público. No enviar conversaciones, fichas, secretos o datos privados al mapa de código.

## Revisión adversarial

- Una afirmación falsa en el chat podría contaminar respuestas futuras. El chat no tiene permisos de publicación. La referencia de fuente por sí sola tampoco acredita veracidad. Falta integrar la revisión autenticada antes de habilitar edición real.
- Dos productos podrían tener propiedades idénticas. El filtro de ámbito se aplica en PostgreSQL antes de seleccionar la última versión. Un buscador futuro debe aplicar el mismo límite antes de recuperar candidatos, incluso en cachés.
- Un reintento podría duplicar datos o una corrección simultánea pisar otra. Se verifica la huella de la petición, se serializan escrituras por producto y se exige la versión esperada.
- El rol privilegiado de base de datos y una conexión de servidor mal asignada comprometerían la separación. La prueba cubre roles ordinarios con configuración confiable. No acredita autenticación del frontend, resistencia a un servidor comprometido ni validez comercial.

## Comprobación local

Desde la raíz, ejecuta `tmp/graphify/venv/Scripts/python.exe scripts/prueba-grafo-local.py`. Requiere las imágenes locales postgres:18-alpine y constructordebots-api:latest. La [prueba](../../scripts/prueba-grafo-local.py) usa una base nueva sin puertos publicados y datos sintéticos. Busca `GRAPH_ISOLATION_OK` y `GRAPH_DOWN_OK`. No aplica cambios al entorno habitual ni habilita respuestas automáticas.
