-- migrate:up
-- La fila de empresa es el nodo raíz. Solo se proyecta en un ámbito activo.
CREATE VIEW knowledge_root WITH (security_invoker = true, security_barrier = true) AS
SELECT c.id AS company_id, c.name AS company_name, p.id AS product_id, p.name AS product_name
FROM company c JOIN product_instance p ON p.company_id = c.id
WHERE c.id = nullif(current_setting('app.company_id',true),'')::uuid
  AND p.id = nullif(current_setting('app.product_id',true),'')::uuid
  AND c.status = 'active' AND c.deleted_at IS NULL
  AND p.status = 'active' AND p.deleted_at IS NULL;

CREATE TABLE knowledge_revision (
    company_id uuid NOT NULL,
    product_id uuid NOT NULL,
    subject text NOT NULL CHECK (subject IN ('company','product')),
    predicate text NOT NULL CHECK (predicate ~ '^[a-z][a-z0-9_]{0,63}$'),
    revision integer NOT NULL CHECK (revision > 0),
    value text CHECK (length(trim(value)) BETWEEN 1 AND 1000),
    source_ref text NOT NULL CHECK (length(trim(source_ref)) BETWEEN 1 AND 200),
    approved_by uuid NOT NULL,
    reason text NOT NULL CHECK (length(trim(reason)) BETWEEN 1 AND 300),
    request_id uuid NOT NULL,
    request_hash text NOT NULL CHECK (request_hash ~ '^[0-9a-f]{64}$'),
    recorded_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (company_id, product_id, subject, predicate, revision),
    UNIQUE (company_id, product_id, request_id),
    FOREIGN KEY (company_id, product_id) REFERENCES product_instance(company_id, id)
);
ALTER TABLE knowledge_revision ENABLE ROW LEVEL SECURITY;
ALTER TABLE knowledge_revision FORCE ROW LEVEL SECURITY;
CREATE POLICY knowledge_scope ON knowledge_revision USING (
    EXISTS (SELECT 1 FROM knowledge_root r
            WHERE r.company_id = knowledge_revision.company_id
              AND r.product_id = knowledge_revision.product_id)
);

-- Una retirada (value NULL) debe ocultar también la versión previa.
CREATE VIEW knowledge_edge WITH (security_invoker = true, security_barrier = true) AS
SELECT * FROM (
    SELECT DISTINCT ON (company_id, product_id, subject, predicate)
           company_id, product_id, subject, predicate, revision, value, source_ref, recorded_at
    FROM knowledge_revision
    ORDER BY company_id, product_id, subject, predicate, revision DESC
) latest WHERE value IS NOT NULL;

REVOKE ALL ON knowledge_root, knowledge_revision, knowledge_edge FROM PUBLIC, all_app, all_readonly;
GRANT SELECT ON knowledge_root, knowledge_revision, knowledge_edge TO all_app, all_readonly;
-- Solo un rol editorial independiente puede recibir INSERT explícito.

-- migrate:down
DROP VIEW knowledge_edge;
DROP TABLE knowledge_revision;
DROP VIEW knowledge_root;
