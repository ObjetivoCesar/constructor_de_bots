# Auditoría de insumos RAG y Expediente de ActivaQR — Contacto Digital

**Microobjetivo:** 1.5 — Auditoría de insumos RAG/preguntas de ActivaQR  
**Fecha:** 2026-12-26  
**Estado:** Verificado técnicamente en archivos (pendiente validación de César para cerrar Hito 1 e iniciar Síntesis ALL).

---

## 1. Fuentes encontradas y revisadas

| Fuente | Ubicación | Estado y recomendación |
|---|---|---|
| **`ActivaQR_Expediente_y_FAQ_2026-12-26.md`** (65 KB, 789 líneas) | Raíz de `Constructor de bots/` | **Nueva fuente principal recomendada** para *Contacto Digital*. Separa historia interna (Parte I), operación (Parte II), **110 FAQ listas para WhatsApp** (Parte III) y validaciones/videos (Parte IV). |
| `230 preguntas` (95 KB) | `orquestador-bot/insumos-referencia/230 preguntas` (copia de `activaqr-harness`) | **Antecedente histórico.** Mezcla productos (`Business`, `Catálogo`, auditoría) y contiene afirmaciones superadas. No cargar en bloque. |
| `rag_inputs` (26 KB) / `activaqr_rag_inputs.md` (27 KB) | `CRM-GrupoEmpresarialReyes\activaqr-harness\` y `CRM V2\lib\donna\prompts\` | **Antecedente histórico.** Mezcla 3 productos (\$35 / \$100 / \$200). No usar en bloque. |
| `data/rag/*.txt` (7 archivos) | `CRM-GrupoEmpresarialReyes\activaqr-harness\data\rag\` | Encontrado: `35_contacto_digital.txt` (19 KB), `100_business.txt`, `130_estados_whatsapp.txt`, `200_catalogo_digital.txt`, `300_blindaje_lopdp.txt`, `1000_tienda_web.txt`, `2400_auditoria_lifetime.txt`. Solo se verificó existencia/tamaño; no se leyeron internamente porque César ya consolidó el expediente nuevo. |

### Búsqueda específica de inventario de videos (solicitada por César)
- En `230 preguntas`, `rag_inputs` y `activaqr_rag_inputs.md` **no existe** un inventario estructurado de videos (solo menciones sueltas en texto).
- En **`ActivaQR_Expediente_y_FAQ_2026-12-26.md` (Sección 12)** sí quedó consolidado:
  - **3 videos existentes en Bunny.net** (URLs de reproductor confirmadas, pero devolvieron `403`, contenido/audio **no** verificado): `cambio.mp4`, `comparacion.mp4`, `escalabilidad.mp4`. No deben enviarse automáticamente hasta revisar su contenido.
  - **8 videos nuevos propuestos** (`CD-V01` a `CD-V08`, 30–60 s vertical) ya mapeados a las 110 preguntas.

---

## 2. Qué aporta el nuevo Expediente (`2026-12-26`) al diseño de ALL

1. **Separación estricta de capas (encaja con nuestra arquitectura ALL):**
   - **Parte I (Interna):** nunca se inyecta al bot público.
   - **Parte II (Operación):** reglas y condiciones para el bibliotecario comercial y el orquestador.
   - **Parte III (110 FAQ):** únicamente *Contacto Digital* (\$35 + IVA), separadas por categoría (`A`–`I`), sin números ni notas internas para el cliente.
   - **Parte IV (Validaciones y videos):** marcas explícitas **`[VALIDAR]`** y **`[PILOTO]`** para que el LLM **no invente** políticas no aprobadas.
2. **Verdades comerciales aclaradas por César (25–26 dic):**
   - Precio base: **USD 35/año + IVA** (el total exacto viene del sistema de cobro, no hardcodeado en texto).
   - **Sin pausa automática de 1 hora** tras escaneo de QR: si el usuario sigue escribiendo, se atiende de inmediato sin duplicar el saludo/vCard inicial.
   - **Cashback de clientes:** 5 % sobre compra directa atribuida y cobrada (USD 1,75 si base = USD 35), 50 % reservado para renovación y 50 % disponible.
   - **Vendedores:** escala mensual 15 % / 30 % / 40 % / 50 % (pendiente aclarar límites exactos de 30 y 100).
   - **Compra anticipada (equipos/distribuidores):** desde 5 contactos; no caducan antes de activarse; la anualidad corre desde la activación.
3. **Relación con `ADR-013` y `EVO-013` / `EVO-015`:**
   - Una pregunta de precio **no** inicia una venta.
   - Si el usuario ya dio un dato, no volver a pedirlo; si omite uno y pregunta otro (`"omitir, ¿luego puedo editar?"`), aceptar la omisión, responder y avanzar al único campo faltante.
   - Los videos solo se envían si están validados y aportan claridad (nunca por rutina en una simple pregunta de precio).

---

## 3. Puntos que siguen pendientes (`[VALIDAR]` / `[PILOTO]`) antes de uso comercial

Estos puntos **NO** están aprobados para que el bot los prometa automáticamente:
- **Personalización/edición:** si el titular puede editar saludo/video y si las ediciones ordinarias son ilimitadas sin cargo (`030`, `042`, `045`).
- **Acceso, soporte e informes:** recuperación de cuenta y disponibilidad real del informe mensual/widget de cashback (`044`, `046`, `047`, `077`, `078`).
- **Contratación:** flujo de compra por chat aún marcado **`[PILOTO]`**, métodos de pago, factura, tiempo habitual de entrega y formato entregable del QR (`051`, `053`, `054`, `057`, `058`).
- **Garantía y vigencia:** garantía de 7 días, permanencia, qué ocurre al no renovar y reasignación de empleado (`059`–`061`, `069`).
- **Cashback:** fecha de inicio del año, retiro mínimo/forma/plazo, uso en otros productos y saldo al no renovar (`081`–`083`, `085`).
- **Vendedores y distribuidores:** solapamiento exacto en **30 y 100** ventas (¿1–29 / 30–99 / 100–199 / 200+?), si es retroactivo o por tramos, ventas propias vs equipo, requisitos de alta y tabla definitiva de descuentos de reventa (`089`, `092`, `093`, `097`–`099`, `101`, `103`–`110`).
- **Videos:** verificar audio/contenido de `cambio.mp4`, `comparacion.mp4` y `escalabilidad.mp4` (hoy bloqueados con `403`).
- **Foco en etapa local:** recordar que en esta fase **no** conectamos WhatsApp real ni cobros; el conocimiento de la Parte III se probará en el widget local cuando lleguemos al Hito 5.

---

## 4. Qué NO se comprobó en este microobjetivo
- No se leyeron internamente los 7 archivos de `activaqr-harness/data/rag/*.txt`.
- No se verificaron las URLs de Bunny.net ni la landing `activaqr.com` desde red.
- No se verificaron los endpoints `/api/orders/prepare` ni `/api/orders/bot-create` (se toman como **reportados** en el documento).
