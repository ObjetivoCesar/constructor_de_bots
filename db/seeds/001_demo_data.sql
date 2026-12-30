-- Datos sintéticos locales (Microobjetivo 2.2) — nunca usar datos reales de clientes.
-- Idempotente: puede ejecutarse más de una vez sin duplicar filas.

INSERT INTO company (code, name, status)
VALUES
    ('activaqr', 'ActivaQR (demo local)', 'active'),
    ('demo-barber', 'Barbería Demo (solo prueba de aislamiento)', 'active')
ON CONFLICT (code) DO NOTHING;

INSERT INTO product_instance (company_id, code, name, status)
SELECT c.id, p.code, p.name, 'active'
FROM company c
JOIN (VALUES
    ('activaqr', 'contacto-digital', 'Contacto Digital'),
    ('demo-barber', 'agenda-demo', 'Agenda Demo (ficticio)')
) AS p(company_code, code, name) ON p.company_code = c.code
ON CONFLICT (company_id, code) DO NOTHING;
