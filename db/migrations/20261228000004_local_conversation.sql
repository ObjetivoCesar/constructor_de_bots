-- migrate:up
SET lock_timeout = '3s';

CREATE TABLE contact (
    company_id uuid NOT NULL REFERENCES company(id),
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    id uuid PRIMARY KEY, UNIQUE(company_id,id)
);
ALTER TABLE contact ENABLE ROW LEVEL SECURITY;
ALTER TABLE contact FORCE ROW LEVEL SECURITY;
CREATE POLICY local_scope ON contact USING (
    company_id = nullif(current_setting('app.company_id',true),'')::uuid
);
REVOKE UPDATE, DELETE ON contact FROM all_app;

CREATE TABLE contact_identity (
    company_id uuid NOT NULL REFERENCES company(id),
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    token_hash text PRIMARY KEY, contact_id uuid NOT NULL, FOREIGN KEY(company_id,contact_id) REFERENCES contact(company_id,id)
);
ALTER TABLE contact_identity ENABLE ROW LEVEL SECURITY;
ALTER TABLE contact_identity FORCE ROW LEVEL SECURITY;
CREATE POLICY local_scope ON contact_identity USING (
    company_id = nullif(current_setting('app.company_id',true),'')::uuid
);
REVOKE UPDATE, DELETE ON contact_identity FROM all_app;

CREATE TABLE conversation (
    company_id uuid NOT NULL REFERENCES company(id),
    product_id uuid NOT NULL, FOREIGN KEY(company_id,product_id) REFERENCES product_instance(company_id,id),
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    id uuid PRIMARY KEY, contact_id uuid NOT NULL, UNIQUE(company_id,product_id,id),
    FOREIGN KEY(company_id,contact_id) REFERENCES contact(company_id,id)
);
ALTER TABLE conversation ENABLE ROW LEVEL SECURITY;
ALTER TABLE conversation FORCE ROW LEVEL SECURITY;
CREATE POLICY local_scope ON conversation USING (
    company_id = nullif(current_setting('app.company_id',true),'')::uuid
    AND product_id = nullif(current_setting('app.product_id',true),'')::uuid
);
REVOKE UPDATE, DELETE ON conversation FROM all_app;

CREATE TABLE conversation_turn (
    company_id uuid NOT NULL REFERENCES company(id),
    product_id uuid NOT NULL, FOREIGN KEY(company_id,product_id) REFERENCES product_instance(company_id,id),
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    id uuid PRIMARY KEY, conversation_id uuid NOT NULL, request_id uuid NOT NULL, trace_id uuid UNIQUE NOT NULL,
    input_event_id uuid REFERENCES input_event(id) NOT NULL, ordinal int NOT NULL, previous_id uuid,
    state text NOT NULL CHECK(state IN ('processing','generated','shown','saved','closed')),
    UNIQUE(company_id,product_id,id), UNIQUE(company_id,product_id,conversation_id,id),
    UNIQUE(conversation_id,ordinal), UNIQUE(conversation_id,request_id),
    FOREIGN KEY(company_id,product_id,conversation_id) REFERENCES conversation(company_id,product_id,id),
    FOREIGN KEY(company_id,product_id,conversation_id,previous_id) REFERENCES conversation_turn(company_id,product_id,conversation_id,id)
);
ALTER TABLE conversation_turn ENABLE ROW LEVEL SECURITY;
ALTER TABLE conversation_turn FORCE ROW LEVEL SECURITY;
CREATE POLICY local_scope ON conversation_turn USING (
    company_id = nullif(current_setting('app.company_id',true),'')::uuid
    AND product_id = nullif(current_setting('app.product_id',true),'')::uuid
);
REVOKE UPDATE, DELETE ON conversation_turn FROM all_app;

CREATE TABLE conversation_message (
    company_id uuid NOT NULL REFERENCES company(id),
    product_id uuid NOT NULL, FOREIGN KEY(company_id,product_id) REFERENCES product_instance(company_id,id),
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    turn_id uuid NOT NULL,
    FOREIGN KEY(company_id,product_id,turn_id) REFERENCES conversation_turn(company_id,product_id,id),
    id uuid PRIMARY KEY, role text NOT NULL CHECK(role IN ('user','assistant')), raw_text text NOT NULL CHECK(length(raw_text) BETWEEN 1 AND 20000),
    UNIQUE(turn_id,role), UNIQUE(company_id,product_id,turn_id,id)
);
ALTER TABLE conversation_message ENABLE ROW LEVEL SECURITY;
ALTER TABLE conversation_message FORCE ROW LEVEL SECURITY;
CREATE POLICY local_scope ON conversation_message USING (
    company_id = nullif(current_setting('app.company_id',true),'')::uuid
    AND product_id = nullif(current_setting('app.product_id',true),'')::uuid
);
REVOKE UPDATE, DELETE ON conversation_message FROM all_app;

CREATE TABLE message_display (
    company_id uuid NOT NULL REFERENCES company(id),
    product_id uuid NOT NULL, FOREIGN KEY(company_id,product_id) REFERENCES product_instance(company_id,id),
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    turn_id uuid NOT NULL,
    FOREIGN KEY(company_id,product_id,turn_id) REFERENCES conversation_turn(company_id,product_id,id),
    FOREIGN KEY(company_id,product_id,turn_id,message_id) REFERENCES conversation_message(company_id,product_id,turn_id,id),
    message_id uuid PRIMARY KEY
);
ALTER TABLE message_display ENABLE ROW LEVEL SECURITY;
ALTER TABLE message_display FORCE ROW LEVEL SECURITY;
CREATE POLICY local_scope ON message_display USING (
    company_id = nullif(current_setting('app.company_id',true),'')::uuid
    AND product_id = nullif(current_setting('app.product_id',true),'')::uuid
);
REVOKE UPDATE, DELETE ON message_display FROM all_app;

CREATE TABLE conversation_context (
    company_id uuid NOT NULL REFERENCES company(id),
    product_id uuid NOT NULL, FOREIGN KEY(company_id,product_id) REFERENCES product_instance(company_id,id),
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    
    FOREIGN KEY(company_id,product_id,turn_id) REFERENCES conversation_turn(company_id,product_id,id),
    turn_id uuid PRIMARY KEY, report jsonb NOT NULL, version int NOT NULL
);
ALTER TABLE conversation_context ENABLE ROW LEVEL SECURITY;
ALTER TABLE conversation_context FORCE ROW LEVEL SECURITY;
CREATE POLICY local_scope ON conversation_context USING (
    company_id = nullif(current_setting('app.company_id',true),'')::uuid
    AND product_id = nullif(current_setting('app.product_id',true),'')::uuid
);
REVOKE UPDATE, DELETE ON conversation_context FROM all_app;

CREATE TABLE extracted_fact (
    company_id uuid NOT NULL REFERENCES company(id),
    product_id uuid NOT NULL, FOREIGN KEY(company_id,product_id) REFERENCES product_instance(company_id,id),
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    turn_id uuid NOT NULL,
    FOREIGN KEY(company_id,product_id,turn_id) REFERENCES conversation_turn(company_id,product_id,id),
    FOREIGN KEY(company_id,product_id,turn_id,message_id) REFERENCES conversation_message(company_id,product_id,turn_id,id),
    id uuid PRIMARY KEY, message_id uuid NOT NULL, label text NOT NULL, quote text NOT NULL, UNIQUE(message_id,label,quote)
);
ALTER TABLE extracted_fact ENABLE ROW LEVEL SECURITY;
ALTER TABLE extracted_fact FORCE ROW LEVEL SECURITY;
CREATE POLICY local_scope ON extracted_fact USING (
    company_id = nullif(current_setting('app.company_id',true),'')::uuid
    AND product_id = nullif(current_setting('app.product_id',true),'')::uuid
);
REVOKE UPDATE, DELETE ON extracted_fact FROM all_app;

CREATE TABLE product_dossier (
    company_id uuid NOT NULL REFERENCES company(id),
    product_id uuid NOT NULL, FOREIGN KEY(company_id,product_id) REFERENCES product_instance(company_id,id),
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    turn_id uuid NOT NULL,
    FOREIGN KEY(company_id,product_id,turn_id) REFERENCES conversation_turn(company_id,product_id,id),
    FOREIGN KEY(company_id,product_id,turn_id,message_id) REFERENCES conversation_message(company_id,product_id,turn_id,id),
    id uuid PRIMARY KEY, contact_id uuid NOT NULL, message_id uuid NOT NULL, field_key text NOT NULL, field_value text NOT NULL, quote text NOT NULL,
    FOREIGN KEY(company_id,contact_id) REFERENCES contact(company_id,id), UNIQUE(turn_id,field_key), UNIQUE(company_id,product_id,id)
);
ALTER TABLE product_dossier ENABLE ROW LEVEL SECURITY;
ALTER TABLE product_dossier FORCE ROW LEVEL SECURITY;
CREATE POLICY local_scope ON product_dossier USING (
    company_id = nullif(current_setting('app.company_id',true),'')::uuid
    AND product_id = nullif(current_setting('app.product_id',true),'')::uuid
);
REVOKE UPDATE, DELETE ON product_dossier FROM all_app;

CREATE TABLE correction_witness (
    company_id uuid NOT NULL REFERENCES company(id),
    product_id uuid NOT NULL, FOREIGN KEY(company_id,product_id) REFERENCES product_instance(company_id,id),
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    turn_id uuid NOT NULL,
    FOREIGN KEY(company_id,product_id,turn_id) REFERENCES conversation_turn(company_id,product_id,id),
    id uuid PRIMARY KEY, previous_id uuid NOT NULL, next_id uuid NOT NULL, reason text NOT NULL, witness jsonb NOT NULL,
    FOREIGN KEY(company_id,product_id,previous_id) REFERENCES product_dossier(company_id,product_id,id),
    FOREIGN KEY(company_id,product_id,next_id) REFERENCES product_dossier(company_id,product_id,id)
);
ALTER TABLE correction_witness ENABLE ROW LEVEL SECURITY;
ALTER TABLE correction_witness FORCE ROW LEVEL SECURITY;
CREATE POLICY local_scope ON correction_witness USING (
    company_id = nullif(current_setting('app.company_id',true),'')::uuid
    AND product_id = nullif(current_setting('app.product_id',true),'')::uuid
);
REVOKE UPDATE, DELETE ON correction_witness FROM all_app;

CREATE TABLE turn_evidence (
    company_id uuid NOT NULL REFERENCES company(id),
    product_id uuid NOT NULL, FOREIGN KEY(company_id,product_id) REFERENCES product_instance(company_id,id),
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    turn_id uuid NOT NULL,
    FOREIGN KEY(company_id,product_id,turn_id) REFERENCES conversation_turn(company_id,product_id,id),
    seq bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, event_id uuid UNIQUE NOT NULL, stage text NOT NULL, status text NOT NULL, detail jsonb NOT NULL
);
ALTER TABLE turn_evidence ENABLE ROW LEVEL SECURITY;
ALTER TABLE turn_evidence FORCE ROW LEVEL SECURITY;
CREATE POLICY local_scope ON turn_evidence USING (
    company_id = nullif(current_setting('app.company_id',true),'')::uuid
    AND product_id = nullif(current_setting('app.product_id',true),'')::uuid
);
REVOKE UPDATE, DELETE ON turn_evidence FROM all_app;
GRANT UPDATE(state) ON conversation_turn TO all_app;
CREATE INDEX evidence_order ON turn_evidence(turn_id,seq);
CREATE INDEX dossier_history ON product_dossier(company_id,product_id,contact_id,created_at);
-- migrate:down
DROP TABLE turn_evidence, correction_witness, product_dossier, extracted_fact, conversation_context, message_display, conversation_message, conversation_turn, conversation, contact_identity, contact;
