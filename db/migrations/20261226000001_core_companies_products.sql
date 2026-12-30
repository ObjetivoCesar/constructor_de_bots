-- migrate:up
-- Microobjetivo 2.2: tablas base agnósticas (ADR-015, ADR-016)
-- Alcance global: company
-- Alcance por empresa: product_instance (con RLS listo para aislar por app.company_id)

SET lock_timeout = '3s';

CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE company (
    id          uuid        PRIMARY KEY DEFAULT gen_random_uuid(),
    code        text        NOT NULL UNIQUE CHECK (code ~ '^[a-z0-9][a-z0-9-]*$'),
    name        text        NOT NULL CHECK (length(trim(name)) > 0),
    status      text        NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'inactive')),
    created_at  timestamptz NOT NULL DEFAULT now(),
    updated_at  timestamptz NOT NULL DEFAULT now(),
    deleted_at  timestamptz
);

CREATE TABLE product_instance (
    id          uuid        PRIMARY KEY DEFAULT gen_random_uuid(),
    company_id  uuid        NOT NULL REFERENCES company (id),
    code        text        NOT NULL CHECK (code ~ '^[a-z0-9][a-z0-9-]*$'),
    name        text        NOT NULL CHECK (length(trim(name)) > 0),
    status      text        NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'inactive')),
    created_at  timestamptz NOT NULL DEFAULT now(),
    updated_at  timestamptz NOT NULL DEFAULT now(),
    deleted_at  timestamptz,
    CONSTRAINT uq_product_instance_company_code UNIQUE (company_id, code),
    -- Clave compuesta base para futuras FKs compuestas (ADR-015 barrera 3)
    CONSTRAINT uq_product_instance_company_id UNIQUE (company_id, id)
);

-- Barrera 3 (ADR-015): Row Level Security en product_instance
-- Si la app no fija app.company_id en la sesión, devuelve 0 filas y bloquea escritura.
ALTER TABLE product_instance ENABLE ROW LEVEL SECURITY;
ALTER TABLE product_instance FORCE ROW LEVEL SECURITY;

CREATE POLICY product_instance_company_isolation ON product_instance
    USING (company_id::text = current_setting('app.company_id', true))
    WITH CHECK (company_id::text = current_setting('app.company_id', true));

-- migrate:down
DROP POLICY IF EXISTS product_instance_company_isolation ON product_instance;
DROP TABLE IF EXISTS product_instance;
DROP TABLE IF EXISTS company;
