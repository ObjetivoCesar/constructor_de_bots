# Registro de productos

La unidad de construcción y aislamiento es el producto, no la empresa completa ni la conversación.

La plataforma/fábrica opera bajo la marca **ALL** y deberá soportar productos de **distintas empresas** de César (por ejemplo: ActivaQR, barberías, gimnasios, etc.), manteniendo cada empresa y producto aislados en datos, configuración, conocimiento y assets.

## Catálogo conocido de ActivaQR

| ID provisional | Empresa | Producto | Estado en la fábrica |
|---|---|---|---|
| `activaqr-contacto-digital` | ActivaQR | Contacto Digital | Único producto activo inicial |
| `activaqr-business` | ActivaQR | Business | No iniciado |
| `activaqr-catalogo` | ActivaQR | Catálogo | No iniciado |
| `activaqr-ecommerce` | ActivaQR | E-commerce | No iniciado |

Los identificadores son provisionales hasta confirmarlos en el diseño de datos. No crear tablas, datos, bots ni configuraciones de los productos no iniciados.

## Expediente por producto

Cada producto debe tener:
- Identidad y propósito.
- Dueño/responsable.
- Alcance y límites.
- Conocimiento y fuentes propias.
- Videos/documentos y sus contextos de uso.
- Razonamiento y reglas de negocio.
- Redacción y lenguaje.
- Datos y esquema/namespace aislado.
- CRM, historial y seguimiento aplicables.
- Canales autorizados.
- Versiones, pruebas y evidencias.
- Aprendizajes propios y aprendizajes reutilizables.

## Regla de alta

La futura fábrica ofrecerá una acción explícita «+ Nuevo producto». Esta acción iniciará un expediente nuevo y limpio, solicitará/recopilará la información necesaria y aplicará una plantilla de construcción. Reutilizará componentes genéricos, no copiará información privada o reglas comerciales de otro producto.

La interfaz multi-producto completa pertenece al hito de ingeniería inversa/fábrica. En la primera fase solo se construye Contacto Digital.
