-- migrate:up
SET lock_timeout = '3s';

-- Extiende product_dossier (append-only, retrocompatible) para que el CRM
-- nunca confunda una selección por posición («el segundo») con una cita literal
-- ni pierda la cadena completa de evidencia de 3 mensajes.
ALTER TABLE product_dossier
    ADD COLUMN finalidad text NOT NULL DEFAULT 'tarjeta'
        CHECK (finalidad IN ('tarjeta')),
    ADD COLUMN titular text NOT NULL DEFAULT 'titular'
        CHECK (titular IN ('titular', 'tercero', 'por_aclarar')),
    ADD COLUMN origen_resolucion text NOT NULL DEFAULT 'literal'
        CHECK (origen_resolucion IN ('literal', 'posicion', 'texto_explicito', 'rectificacion')),
    ADD COLUMN doubt_id text,
    ADD COLUMN evidence_chain jsonb;

ALTER TABLE product_dossier
    ADD CONSTRAINT product_dossier_positional_requires_chain
        CHECK (
            origen_resolucion <> 'posicion'
            OR (doubt_id IS NOT NULL AND evidence_chain IS NOT NULL)
        );

CREATE INDEX dossier_crm_latest
    ON product_dossier(company_id, product_id, contact_id, field_key, finalidad, created_at DESC, id DESC);

-- Vista oficial de lectura para el CRM. security_invoker = true garantiza que
-- PostgreSQL 18 aplique SIEMPRE las políticas RLS de company_id y product_id
-- del rol que consulta (all_app o all_readonly).
CREATE VIEW v_crm_product_dossier
WITH (security_invoker = true) AS
SELECT DISTINCT ON (p.company_id, p.product_id, p.contact_id, p.field_key, p.finalidad)
    p.company_id,
    p.product_id,
    p.contact_id,
    p.id AS dossier_row_id,
    t.conversation_id,
    p.turn_id,
    t.ordinal AS turn_ordinal,
    p.message_id,
    p.field_key,
    p.field_value,
    p.quote,
    p.finalidad,
    p.titular,
    p.origen_resolucion,
    (p.origen_resolucion = 'posicion') AS is_positional_selection,
    p.doubt_id,
    p.evidence_chain,
    CASE
        WHEN p.origen_resolucion = 'posicion'
            THEN 'quote contiene la selección literal (ej. el segundo); leer evidence_chain para el vínculo de 3 mensajes'
        ELSE NULL
    END AS quote_warning,
    p.created_at
FROM product_dossier p
JOIN conversation_turn t
    ON t.company_id = p.company_id
   AND t.product_id = p.product_id
   AND t.id = p.turn_id
ORDER BY
    p.company_id,
    p.product_id,
    p.contact_id,
    p.field_key,
    p.finalidad,
    p.created_at DESC,
    t.ordinal DESC,
    p.id DESC;

GRANT SELECT ON v_crm_product_dossier TO all_app, all_readonly;

-- migrate:down
DROP VIEW IF EXISTS v_crm_product_dossier;
DROP INDEX IF EXISTS dossier_crm_latest;
ALTER TABLE product_dossier
    DROP CONSTRAINT IF EXISTS product_dossier_positional_requires_chain,
    DROP COLUMN IF EXISTS evidence_chain,
    DROP COLUMN IF EXISTS doubt_id,
    DROP COLUMN IF EXISTS origen_resolucion,
    DROP COLUMN IF EXISTS titular,
    DROP COLUMN IF EXISTS finalidad;
