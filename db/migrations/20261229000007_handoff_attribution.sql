-- migrate:up
SET lock_timeout = '3s';

-- Boleto pendiente de traspaso servidor-a-servidor (WhatsApp QR -> widget web).
-- Crear un handoff NO crea atribución ni lead; solo prepara un pase opaco de un solo uso.
CREATE TABLE handoff (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    company_id uuid NOT NULL REFERENCES company(id),
    product_id uuid NOT NULL,
    event_id text NOT NULL CHECK (length(trim(event_id)) BETWEEN 1 AND 200),
    token_hash text NOT NULL UNIQUE CHECK (length(token_hash) = 64),
    client_code text NOT NULL CHECK (length(trim(client_code)) BETWEEN 1 AND 120),
    phone_hash text NOT NULL CHECK (length(phone_hash) = 64),
    phone_e164 text NOT NULL CHECK (phone_e164 ~ '^\+[1-9][0-9]{6,14}$'),
    phone_last4 text NOT NULL CHECK (phone_last4 ~ '^[0-9]{4}$'),
    display_name_raw text CHECK (display_name_raw IS NULL OR length(display_name_raw) <= 120),
    display_name_usable boolean NOT NULL DEFAULT false,
    source text NOT NULL DEFAULT 'whatsapp_qr' CHECK (length(trim(source)) BETWEEN 1 AND 64),
    campaign text CHECK (campaign IS NULL OR length(campaign) <= 120),
    expires_at timestamptz NOT NULL,
    consumed_at timestamptz,
    contact_id uuid,
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    UNIQUE (company_id, product_id, event_id),
    UNIQUE (company_id, product_id, id),
    FOREIGN KEY (company_id, product_id) REFERENCES product_instance(company_id, id),
    FOREIGN KEY (company_id, contact_id) REFERENCES contact(company_id, id)
);

ALTER TABLE handoff ENABLE ROW LEVEL SECURITY;
ALTER TABLE handoff FORCE ROW LEVEL SECURITY;
CREATE POLICY local_scope ON handoff USING (
    company_id = nullif(current_setting('app.company_id', true), '')::uuid
    AND product_id = nullif(current_setting('app.product_id', true), '')::uuid
);
REVOKE DELETE ON handoff FROM all_app;

CREATE INDEX handoff_lookup_active_idx
    ON handoff (company_id, product_id, expires_at)
    WHERE consumed_at IS NULL;

-- Atribución comercial/lead: SOLO se inserta cuando la persona canjea el botón (/h/{token}).
CREATE TABLE attribution (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    company_id uuid NOT NULL REFERENCES company(id),
    product_id uuid NOT NULL,
    handoff_id uuid NOT NULL UNIQUE,
    contact_id uuid NOT NULL,
    client_code text NOT NULL CHECK (length(trim(client_code)) BETWEEN 1 AND 120),
    source text NOT NULL DEFAULT 'whatsapp_qr' CHECK (length(trim(source)) BETWEEN 1 AND 64),
    campaign text CHECK (campaign IS NULL OR length(campaign) <= 120),
    display_name_tentative text CHECK (display_name_tentative IS NULL OR length(display_name_tentative) <= 120),
    attributed_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    FOREIGN KEY (company_id, product_id) REFERENCES product_instance(company_id, id),
    FOREIGN KEY (company_id, product_id, handoff_id) REFERENCES handoff(company_id, product_id, id),
    FOREIGN KEY (company_id, contact_id) REFERENCES contact(company_id, id)
);

ALTER TABLE attribution ENABLE ROW LEVEL SECURITY;
ALTER TABLE attribution FORCE ROW LEVEL SECURITY;
CREATE POLICY local_scope ON attribution USING (
    company_id = nullif(current_setting('app.company_id', true), '')::uuid
    AND product_id = nullif(current_setting('app.product_id', true), '')::uuid
);
REVOKE UPDATE, DELETE ON attribution FROM all_app;

CREATE INDEX attribution_partner_idx
    ON attribution (company_id, product_id, client_code, attributed_at DESC);
CREATE INDEX attribution_contact_idx
    ON attribution (company_id, product_id, contact_id, attributed_at DESC);

-- migrate:down
DROP TABLE IF EXISTS attribution;
DROP TABLE IF EXISTS handoff;
