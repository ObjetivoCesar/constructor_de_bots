-- migrate:up
SET lock_timeout = '3s';
-- La recomendación se conserva en attribution e input_event. El hilo pertenece al contacto.
CREATE TABLE whatsapp_continuity (
    company_id uuid NOT NULL,
    product_id uuid NOT NULL,
    contact_id uuid NOT NULL,
    conversation_id uuid NOT NULL,
    PRIMARY KEY (company_id, product_id, contact_id),
    UNIQUE (company_id, product_id, conversation_id),
    FOREIGN KEY (company_id, contact_id) REFERENCES contact(company_id, id),
    FOREIGN KEY (company_id, product_id, conversation_id)
        REFERENCES conversation(company_id, product_id, id)
);
ALTER TABLE whatsapp_continuity ENABLE ROW LEVEL SECURITY;
ALTER TABLE whatsapp_continuity FORCE ROW LEVEL SECURITY;
CREATE POLICY whatsapp_continuity_scope ON whatsapp_continuity USING (
    company_id = nullif(current_setting('app.company_id',true),'')::uuid AND
    product_id = nullif(current_setting('app.product_id',true),'')::uuid
);
REVOKE ALL ON whatsapp_continuity FROM PUBLIC, all_app, all_readonly;
GRANT SELECT, INSERT, UPDATE ON whatsapp_continuity TO all_app;

-- migrate:down
DROP TABLE whatsapp_continuity;
