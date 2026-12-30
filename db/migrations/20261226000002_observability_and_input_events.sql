-- migrate:up
-- Microobjetivo 3.2: tablas de analitica de entrada y observabilidad OTel-compatible (ADR-015, ADR-016, ADR-019, EVO-019)
-- Resuelve BD-001 (RLS por app.company_id + app.product_id), BD-002 (cast ::uuid seguro con nullif)
-- y BD-004 (indices unicos parciales WHERE deleted_at IS NULL) en las nuevas tablas.
-- BD-003 (revocar DELETE a all_app en local) y BD-006 (escalation_alert) quedan diferidos a pre-VPS / migracion CRM.

SET lock_timeout = '3s';

-- 1) input_event: 1 fila por mensaje/evento recibido (atribucion, tiempo, geo aproximada sin IP cruda, extras flexibles)
CREATE TABLE input_event (
    id                  uuid        PRIMARY KEY DEFAULT gen_random_uuid(),
    company_id          uuid        NOT NULL,
    product_id          uuid        NOT NULL,
    input_connection_id uuid,
    conversation_id     uuid,
    message_id          uuid,
    trace_id            uuid        NOT NULL,
    is_test             boolean     NOT NULL DEFAULT false,

    -- Tiempo canonico (dia, hora local, mes y cruces macro se calculan por SQL/JOIN)
    received_at         timestamptz NOT NULL DEFAULT now(),
    client_timezone     text        CHECK (client_timezone IS NULL OR length(trim(client_timezone)) > 0),

    -- Canal y atribucion de marketing / ventas
    channel_code        text        NOT NULL CHECK (channel_code ~ '^[a-z0-9][a-z0-9_-]*$'),
    entry_point         text        NOT NULL DEFAULT 'unknown' CHECK (
                            entry_point IN ('direct', 'comment', 'dm', 'qr_scan', 'ad_click', 'web_widget', 'referral', 'unknown')
                        ),
    external_event_id   text        CHECK (external_event_id IS NULL OR length(trim(external_event_id)) > 0),
    external_post_id    text        CHECK (external_post_id IS NULL OR length(trim(external_post_id)) > 0),
    referrer_url        text,
    campaign_code       text,
    ad_id               text,
    utm_source          text,
    utm_medium          text,
    utm_campaign        text,
    utm_content         text,
    utm_term            text,
    attribution_meta    jsonb       NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(attribution_meta) = 'object'),

    -- Ubicacion aproximada (nullable, nunca inventada, sin guardar IP cruda por LOPDP-EC)
    geo_country         text,
    geo_region          text,
    geo_city            text,
    geo_source          text        NOT NULL DEFAULT 'unknown' CHECK (
                            geo_source IN ('unknown', 'ip_approx', 'user_stated', 'channel_meta')
                        ),

    -- Dispositivo, idioma y bolsa flexible para variables nuevas en etapa local
    device_type         text        NOT NULL DEFAULT 'unknown' CHECK (
                            device_type IN ('mobile', 'desktop', 'tablet', 'unknown')
                        ),
    locale              text        CHECK (locale IS NULL OR length(trim(locale)) > 0),
    extra_meta          jsonb       NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(extra_meta) = 'object'),

    created_at          timestamptz NOT NULL DEFAULT now(),
    updated_at          timestamptz NOT NULL DEFAULT now(),
    deleted_at          timestamptz,

    CONSTRAINT fk_input_event_product FOREIGN KEY (company_id, product_id)
        REFERENCES product_instance (company_id, id),
    CONSTRAINT uq_input_event_scope_id UNIQUE (company_id, product_id, id)
);

CREATE UNIQUE INDEX uq_input_event_external_dedup
    ON input_event (company_id, product_id, channel_code, external_event_id)
    WHERE external_event_id IS NOT NULL AND deleted_at IS NULL;

CREATE INDEX idx_input_event_scope_received
    ON input_event (company_id, product_id, received_at DESC)
    WHERE deleted_at IS NULL;

CREATE INDEX idx_input_event_trace
    ON input_event (company_id, product_id, trace_id);

CREATE INDEX idx_input_event_campaign
    ON input_event (company_id, product_id, campaign_code, received_at DESC)
    WHERE campaign_code IS NOT NULL AND deleted_at IS NULL;

ALTER TABLE input_event ENABLE ROW LEVEL SECURITY;
ALTER TABLE input_event FORCE ROW LEVEL SECURITY;

CREATE POLICY input_event_scope_isolation ON input_event
    USING (
        company_id = nullif(current_setting('app.company_id', true), '')::uuid
        AND product_id = nullif(current_setting('app.product_id', true), '')::uuid
    )
    WITH CHECK (
        company_id = nullif(current_setting('app.company_id', true), '')::uuid
        AND product_id = nullif(current_setting('app.product_id', true), '')::uuid
    );

-- 2) execution_trace: 1 fila por etapa/nodo real del backend (compatible con OpenTelemetry y semaforo del mapa)
CREATE TABLE execution_trace (
    id              uuid        PRIMARY KEY DEFAULT gen_random_uuid(),
    company_id      uuid        NOT NULL,
    product_id      uuid        NOT NULL,
    input_event_id  uuid,
    conversation_id uuid,
    message_id      uuid,
    is_test         boolean     NOT NULL DEFAULT false,

    -- Campos de traza compatibles con OpenTelemetry y bibliotecario-datos v0.1.0
    trace_id        uuid        NOT NULL,
    event_id        uuid        NOT NULL,
    parent_span_id  uuid,
    otel_span_id    text        CHECK (otel_span_id IS NULL OR otel_span_id ~ '^[0-9a-f]{16}$'),
    component       text        NOT NULL CHECK (component ~ '^[a-z][a-z0-9_]{1,50}$'),
    event_type      text        NOT NULL CHECK (event_type ~ '^[a-z][a-z0-9_.]{1,60}$'),
    status          text        NOT NULL CHECK (
                        status IN ('pending', 'running', 'succeeded', 'failed', 'skipped', 'waiting_human')
                    ),
    started_at      timestamptz NOT NULL,
    ended_at        timestamptz,
    duration_ms     integer     CHECK (duration_ms IS NULL OR duration_ms >= 0),

    -- Inspeccion segura (sin claves, secretos ni chain-of-thought)
    contract_version text       NOT NULL DEFAULT '0.1.0' CHECK (length(trim(contract_version)) > 0),
    safe_summary    text        NOT NULL CHECK (length(trim(safe_summary)) > 0 AND length(safe_summary) <= 1000),
    input_summary   jsonb       NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(input_summary) = 'object'),
    output_summary  jsonb       NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(output_summary) = 'object'),
    source_refs     jsonb       NOT NULL DEFAULT '[]'::jsonb CHECK (jsonb_typeof(source_refs) = 'array'),
    provider        text,
    model           text,
    prompt_version  text,
    tokens_in       integer     CHECK (tokens_in IS NULL OR tokens_in >= 0),
    tokens_out      integer     CHECK (tokens_out IS NULL OR tokens_out >= 0),
    error_code      text,
    error_message   text,
    attributes      jsonb       NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(attributes) = 'object'),

    created_at      timestamptz NOT NULL DEFAULT now(),

    CONSTRAINT fk_execution_trace_product FOREIGN KEY (company_id, product_id)
        REFERENCES product_instance (company_id, id),
    CONSTRAINT fk_execution_trace_input_event FOREIGN KEY (company_id, product_id, input_event_id)
        REFERENCES input_event (company_id, product_id, id),
    CONSTRAINT uq_execution_trace_event UNIQUE (company_id, product_id, event_id),
    CONSTRAINT chk_execution_trace_terminal_timing CHECK (
        status NOT IN ('succeeded', 'failed', 'skipped')
        OR (ended_at IS NOT NULL AND duration_ms IS NOT NULL)
    ),
    CONSTRAINT chk_execution_trace_time_order CHECK (
        ended_at IS NULL OR ended_at >= started_at
    )
);

CREATE INDEX idx_execution_trace_trace
    ON execution_trace (company_id, product_id, trace_id, started_at);

CREATE INDEX idx_execution_trace_status
    ON execution_trace (company_id, product_id, status, started_at DESC);

CREATE INDEX idx_execution_trace_input_event
    ON execution_trace (company_id, product_id, input_event_id)
    WHERE input_event_id IS NOT NULL;

ALTER TABLE execution_trace ENABLE ROW LEVEL SECURITY;
ALTER TABLE execution_trace FORCE ROW LEVEL SECURITY;

CREATE POLICY execution_trace_scope_isolation ON execution_trace
    USING (
        company_id = nullif(current_setting('app.company_id', true), '')::uuid
        AND product_id = nullif(current_setting('app.product_id', true), '')::uuid
    )
    WITH CHECK (
        company_id = nullif(current_setting('app.company_id', true), '')::uuid
        AND product_id = nullif(current_setting('app.product_id', true), '')::uuid
    );

-- 3) system_log: registro deterministico de bloqueos, alertas y errores (append-only para all_app)
-- company_id y product_id son nullable SOLO para registrar bloqueos donde justamente falto el alcance.
CREATE TABLE system_log (
    id               uuid        PRIMARY KEY DEFAULT gen_random_uuid(),
    company_id       uuid,
    product_id       uuid,
    trace_id         uuid,
    parent_span_id   uuid,
    conversation_id  uuid,
    message_id       uuid,
    is_test          boolean     NOT NULL DEFAULT false,

    log_level        text        NOT NULL CHECK (log_level IN ('INFO', 'WARNING', 'ERROR', 'CRITICAL')),
    log_code         text        NOT NULL CHECK (log_code ~ '^[A-Z][A-Z0-9_]{2,59}$'),
    component        text        NOT NULL DEFAULT 'bibliotecario_datos' CHECK (component ~ '^[a-z][a-z0-9_]{1,50}$'),
    log_message      text        NOT NULL CHECK (length(trim(log_message)) >= 5 AND length(log_message) <= 1000),
    contract_version text        NOT NULL DEFAULT '0.1.0' CHECK (length(trim(contract_version)) > 0),
    details          jsonb       NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(details) = 'object'),

    occurred_at      timestamptz NOT NULL DEFAULT now(),
    created_at       timestamptz NOT NULL DEFAULT now(),

    CONSTRAINT chk_system_log_scope_pair CHECK (product_id IS NULL OR company_id IS NOT NULL),
    CONSTRAINT fk_system_log_company FOREIGN KEY (company_id) REFERENCES company (id),
    CONSTRAINT fk_system_log_product FOREIGN KEY (company_id, product_id)
        REFERENCES product_instance (company_id, id)
);

CREATE INDEX idx_system_log_scope_occurred
    ON system_log (company_id, product_id, occurred_at DESC);

CREATE INDEX idx_system_log_trace
    ON system_log (trace_id, occurred_at)
    WHERE trace_id IS NOT NULL;

CREATE INDEX idx_system_log_level
    ON system_log (log_level, occurred_at DESC)
    WHERE log_level IN ('WARNING', 'ERROR', 'CRITICAL');

ALTER TABLE system_log ENABLE ROW LEVEL SECURITY;
ALTER TABLE system_log FORCE ROW LEVEL SECURITY;

-- Lectura aislada estrictamente por ambos IDs (un tenant nunca lee logs ajenos ni globales).
CREATE POLICY system_log_select ON system_log
    FOR SELECT
    USING (
        company_id = nullif(current_setting('app.company_id', true), '')::uuid
        AND product_id = nullif(current_setting('app.product_id', true), '')::uuid
    );

-- Insercion permitida con alcance completo o sin alcance completo solo para registrar bloqueos MISSING_SCOPE.
CREATE POLICY system_log_insert ON system_log
    FOR INSERT
    WITH CHECK (
        (
            company_id = nullif(current_setting('app.company_id', true), '')::uuid
            AND product_id = nullif(current_setting('app.product_id', true), '')::uuid
        )
        OR (company_id IS NULL AND product_id IS NULL)
        OR (
            company_id = nullif(current_setting('app.company_id', true), '')::uuid
            AND product_id IS NULL
        )
    );

-- migrate:down
DROP POLICY IF EXISTS system_log_insert ON system_log;
DROP POLICY IF EXISTS system_log_select ON system_log;
DROP TABLE IF EXISTS system_log;

DROP POLICY IF EXISTS execution_trace_scope_isolation ON execution_trace;
DROP TABLE IF EXISTS execution_trace;

DROP POLICY IF EXISTS input_event_scope_isolation ON input_event;
DROP TABLE IF EXISTS input_event;
