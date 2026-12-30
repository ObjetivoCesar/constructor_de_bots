-- migrate:up
-- Evidencia experimental local. Separada del transcript y de las acciones del bot.
SET lock_timeout = '3s';
CREATE TABLE evaluation_event (
    seq bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    company_id uuid NOT NULL,
    product_id uuid NOT NULL,
    event_id uuid NOT NULL,
    session_id uuid,
    kind text NOT NULL CHECK (kind IN ('turn','review','outcome','toggle','failure')),
    payload jsonb NOT NULL CHECK(jsonb_typeof(payload)='object'),
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    UNIQUE(company_id,product_id,event_id),
    FOREIGN KEY(company_id,product_id) REFERENCES product_instance(company_id,id)
);
CREATE INDEX evaluation_history ON evaluation_event(company_id,product_id,session_id,seq);
ALTER TABLE evaluation_event ENABLE ROW LEVEL SECURITY;
ALTER TABLE evaluation_event FORCE ROW LEVEL SECURITY;
CREATE POLICY local_evaluation_scope ON evaluation_event USING (
    company_id = nullif(current_setting('app.company_id',true),'')::uuid
    AND product_id = nullif(current_setting('app.product_id',true),'')::uuid
);
REVOKE UPDATE, DELETE ON evaluation_event FROM all_app;
-- migrate:down
DROP TABLE evaluation_event;
