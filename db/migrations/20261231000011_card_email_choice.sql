-- migrate:up
SET lock_timeout = '3s';
CREATE TABLE card_email_choice (
    company_id uuid NOT NULL,
    product_id uuid NOT NULL,
    conversation_id uuid NOT NULL,
    dossier_id uuid NOT NULL,
    publish boolean NOT NULL,
    chosen_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (company_id, product_id, conversation_id, dossier_id),
    FOREIGN KEY(company_id, product_id, conversation_id) REFERENCES conversation(company_id, product_id, id),
    FOREIGN KEY(company_id, product_id, dossier_id) REFERENCES product_dossier(company_id, product_id, id)
);
ALTER TABLE card_email_choice ENABLE ROW LEVEL SECURITY;
ALTER TABLE card_email_choice FORCE ROW LEVEL SECURITY;
CREATE POLICY card_email_scope ON card_email_choice USING (
    company_id = nullif(current_setting('app.company_id',true),'')::uuid AND
    product_id = nullif(current_setting('app.product_id',true),'')::uuid
);
REVOKE ALL ON card_email_choice FROM all_app;
GRANT SELECT, INSERT, UPDATE(publish,chosen_at) ON card_email_choice TO all_app;
GRANT SELECT ON card_email_choice TO all_readonly;

-- migrate:down
DROP TABLE card_email_choice;
