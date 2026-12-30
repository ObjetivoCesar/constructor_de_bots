-- migrate:up
SET lock_timeout = '3s';
CREATE TABLE checkout_version (
    id uuid PRIMARY KEY,
    company_id uuid NOT NULL, product_id uuid NOT NULL, conversation_id uuid NOT NULL,
    version integer NOT NULL CHECK (version>0),
    profile jsonb NOT NULL, source_fields jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    confirmed_at timestamptz, provider text CHECK(provider IN ('transfer','payphone','paypal')),
    amount_cents integer CHECK(amount_cents>0),
    started_at timestamptz, verified_at timestamptz, delivered_at timestamptz,
    email_sent boolean,
    UNIQUE(conversation_id,version),
    FOREIGN KEY(company_id,product_id,conversation_id) REFERENCES conversation(company_id,product_id,id),
    CHECK ((provider IS NULL)=(amount_cents IS NULL)),
    CHECK (provider IS NULL OR confirmed_at IS NOT NULL),
    CHECK (started_at IS NULL OR provider IS NOT NULL),
    CHECK (verified_at IS NULL OR started_at IS NOT NULL),
    CHECK (delivered_at IS NULL OR verified_at IS NOT NULL)
);
ALTER TABLE checkout_version ENABLE ROW LEVEL SECURITY;
ALTER TABLE checkout_version FORCE ROW LEVEL SECURITY;
CREATE POLICY checkout_scope ON checkout_version USING (
    company_id = nullif(current_setting('app.company_id',true),'')::uuid AND
    product_id = nullif(current_setting('app.product_id',true),'')::uuid
);
REVOKE ALL ON checkout_version FROM all_app;
GRANT SELECT, INSERT ON checkout_version TO all_app;
GRANT UPDATE(confirmed_at,provider,amount_cents,started_at,verified_at,delivered_at,email_sent)
    ON checkout_version TO all_app;
GRANT SELECT ON checkout_version TO all_readonly;
-- migrate:down
DROP TABLE checkout_version;
