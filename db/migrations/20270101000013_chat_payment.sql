-- migrate:up
SET lock_timeout = '3s';
CREATE TABLE chat_payment (
    company_id uuid NOT NULL,
    product_id uuid NOT NULL,
    conversation_id uuid NOT NULL,
    order_id text UNIQUE NOT NULL,
    provider text NOT NULL CHECK (provider IN ('paypal','transfer','payphone')),
    amount_cents integer NOT NULL CHECK (amount_cents > 0),
    remote_contact text NOT NULL,
    payment_url text NOT NULL,
    delivery jsonb,
    PRIMARY KEY (company_id, product_id, conversation_id),
    FOREIGN KEY (company_id, product_id, conversation_id)
        REFERENCES conversation(company_id, product_id, id)
);
ALTER TABLE chat_payment ENABLE ROW LEVEL SECURITY;
ALTER TABLE chat_payment FORCE ROW LEVEL SECURITY;
CREATE POLICY chat_payment_scope ON chat_payment USING (
    company_id = nullif(current_setting('app.company_id',true),'')::uuid AND
    product_id = nullif(current_setting('app.product_id',true),'')::uuid
);
REVOKE ALL ON chat_payment FROM all_app;
GRANT SELECT, INSERT, UPDATE(delivery) ON chat_payment TO all_app;

-- migrate:down
DROP TABLE chat_payment;
