-- migrate:up
SET lock_timeout = '3s';
ALTER TABLE chat_payment ADD COLUMN requested_provider text
    CHECK (requested_provider IN ('paypal','transfer','payphone') AND requested_provider <> provider);
ALTER TABLE chat_payment ADD COLUMN method_version uuid NOT NULL DEFAULT gen_random_uuid();
GRANT UPDATE(requested_provider,method_version,provider,amount_cents,payment_url) ON chat_payment TO all_app;

-- migrate:down
REVOKE UPDATE(provider,amount_cents,payment_url) ON chat_payment FROM all_app;
ALTER TABLE chat_payment DROP COLUMN method_version, DROP COLUMN requested_provider;
