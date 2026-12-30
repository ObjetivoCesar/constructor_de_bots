-- migrate:up
SET lock_timeout = '3s';
ALTER TABLE conversation ADD CONSTRAINT follow_owner UNIQUE(company_id,product_id,contact_id,id);
CREATE TABLE follow_up_task (
 company_id uuid NOT NULL, product_id uuid NOT NULL, contact_id uuid NOT NULL,
 conversation_id uuid NOT NULL, turn_id uuid NOT NULL, message_id uuid NOT NULL,
 id uuid PRIMARY KEY, reference uuid NOT NULL UNIQUE, mode text NOT NULL CHECK(mode IN ('personal','humana')),
 subject text NOT NULL, evidence jsonb NOT NULL, zone text NOT NULL, due timestamptz NOT NULL,
 state text NOT NULL DEFAULT 'programada' CHECK(state IN ('programada','en curso','realizada','cancelada')),
 revision integer NOT NULL DEFAULT 1 CHECK(revision>0), created_at timestamptz NOT NULL DEFAULT now(),
 updated_at timestamptz NOT NULL DEFAULT now(),
 UNIQUE(company_id,product_id,id), UNIQUE(turn_id,subject,mode),
 FOREIGN KEY(company_id,product_id,contact_id,conversation_id) REFERENCES conversation(company_id,product_id,contact_id,id),
 FOREIGN KEY(company_id,product_id,conversation_id,turn_id) REFERENCES conversation_turn(company_id,product_id,conversation_id,id),
 FOREIGN KEY(company_id,product_id,turn_id,message_id) REFERENCES conversation_message(company_id,product_id,turn_id,id)
);
CREATE UNIQUE INDEX follow_open ON follow_up_task(conversation_id,subject,mode)
 WHERE state IN ('programada','en curso');
CREATE INDEX follow_due ON follow_up_task(company_id,product_id,state,due);
CREATE TABLE follow_up_event (
 company_id uuid NOT NULL, product_id uuid NOT NULL, task_id uuid NOT NULL,
 seq bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, request uuid NOT NULL,
 kind text NOT NULL, revision int NOT NULL, actor text NOT NULL, fingerprint text NOT NULL,
 witness jsonb, created_at timestamptz NOT NULL DEFAULT now(),
 UNIQUE(company_id,product_id,request),
 FOREIGN KEY(company_id,product_id,task_id) REFERENCES follow_up_task(company_id,product_id,id)
);
CREATE UNIQUE INDEX follow_notice ON follow_up_event(task_id,revision) WHERE kind='aviso interno';
CREATE INDEX follow_history ON follow_up_event(task_id,seq);
CREATE TABLE follow_up_pass (
 company_id uuid NOT NULL, product_id uuid NOT NULL, task_id uuid NOT NULL,
 digest text PRIMARY KEY, revision int NOT NULL, expires timestamptz NOT NULL, used boolean NOT NULL DEFAULT false,
 FOREIGN KEY(company_id,product_id,task_id) REFERENCES follow_up_task(company_id,product_id,id)
);
ALTER TABLE follow_up_task ENABLE ROW LEVEL SECURITY;
ALTER TABLE follow_up_task FORCE ROW LEVEL SECURITY;
CREATE POLICY follow_scope ON follow_up_task USING (
 company_id=nullif(current_setting('app.company_id',true),'')::uuid AND
 product_id=nullif(current_setting('app.product_id',true),'')::uuid);
REVOKE UPDATE,DELETE,TRUNCATE ON follow_up_task FROM all_app;
ALTER TABLE follow_up_event ENABLE ROW LEVEL SECURITY;
ALTER TABLE follow_up_event FORCE ROW LEVEL SECURITY;
CREATE POLICY follow_scope ON follow_up_event USING (
 company_id=nullif(current_setting('app.company_id',true),'')::uuid AND
 product_id=nullif(current_setting('app.product_id',true),'')::uuid);
REVOKE UPDATE,DELETE,TRUNCATE ON follow_up_event FROM all_app;
ALTER TABLE follow_up_pass ENABLE ROW LEVEL SECURITY;
ALTER TABLE follow_up_pass FORCE ROW LEVEL SECURITY;
CREATE POLICY follow_scope ON follow_up_pass USING (
 company_id=nullif(current_setting('app.company_id',true),'')::uuid AND
 product_id=nullif(current_setting('app.product_id',true),'')::uuid);
REVOKE UPDATE,DELETE,TRUNCATE ON follow_up_pass FROM all_app;
GRANT UPDATE(state,revision,due,updated_at,reference) ON follow_up_task TO all_app;
GRANT UPDATE(used) ON follow_up_pass TO all_app;
-- migrate:down
DROP TABLE follow_up_pass, follow_up_event, follow_up_task;
ALTER TABLE conversation DROP CONSTRAINT follow_owner;
