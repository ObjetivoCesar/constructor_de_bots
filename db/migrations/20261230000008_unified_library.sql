-- migrate:up
SET lock_timeout = '3s';
ALTER TABLE conversation DROP CONSTRAINT conversation_library_version_check,
    ADD CONSTRAINT conversation_library_version_check CHECK (library_version IN ('V1','V2','UNICA'));
COMMENT ON COLUMN conversation.library_version IS 'Library at creation. Each turn records the actual guidance in turn_evidence.';

-- migrate:down
-- Refuse rollback if it would invalidate a conversation. Never relabel history.
ALTER TABLE conversation DROP CONSTRAINT conversation_library_version_check,
    ADD CONSTRAINT conversation_library_version_check CHECK (library_version IN ('V1','V2'));
COMMENT ON COLUMN conversation.library_version IS 'Local comparison selected when opening the chat. NULL preserves the original pipeline.';
