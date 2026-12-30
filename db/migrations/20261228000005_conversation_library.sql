-- migrate:up
SET lock_timeout = '3s';
ALTER TABLE conversation ADD COLUMN library_version text
    CHECK (library_version IN ('V1','V2'));
COMMENT ON COLUMN conversation.library_version IS 'Local comparison selected when opening the chat. NULL preserves the original pipeline.';
-- migrate:down
ALTER TABLE conversation DROP COLUMN library_version;
