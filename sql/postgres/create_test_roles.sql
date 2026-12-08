-- Create test roles for PostgreSQL
-- These roles are used for GRANT/REVOKE testing
-- Note: This requires CREATEROLE privilege. If it fails, the test will continue anyway.

-- Drop roles if they exist (may fail if user lacks CREATEROLE privilege)
DO $$
BEGIN
    DROP ROLE IF EXISTS test_role_reader;
EXCEPTION WHEN insufficient_privilege THEN
    RAISE NOTICE 'Insufficient privilege to drop test_role_reader, skipping';
END $$;

DO $$
BEGIN
    DROP ROLE IF EXISTS test_role_writer;
EXCEPTION WHEN insufficient_privilege THEN
    RAISE NOTICE 'Insufficient privilege to drop test_role_writer, skipping';
END $$;

DO $$
BEGIN
    DROP ROLE IF EXISTS test_role_admin;
EXCEPTION WHEN insufficient_privilege THEN
    RAISE NOTICE 'Insufficient privilege to drop test_role_admin, skipping';
END $$;

-- Create test roles (may fail if user lacks CREATEROLE privilege)
DO $$
BEGIN
    CREATE ROLE test_role_reader;
    RAISE NOTICE 'Created test_role_reader';
EXCEPTION
    WHEN insufficient_privilege THEN
        RAISE NOTICE 'Insufficient privilege to create test_role_reader, skipping';
    WHEN duplicate_object THEN
        RAISE NOTICE 'test_role_reader already exists, skipping';
END $$;

DO $$
BEGIN
    CREATE ROLE test_role_writer;
    RAISE NOTICE 'Created test_role_writer';
EXCEPTION
    WHEN insufficient_privilege THEN
        RAISE NOTICE 'Insufficient privilege to create test_role_writer, skipping';
    WHEN duplicate_object THEN
        RAISE NOTICE 'test_role_writer already exists, skipping';
END $$;

DO $$
BEGIN
    CREATE ROLE test_role_admin;
    RAISE NOTICE 'Created test_role_admin';
EXCEPTION
    WHEN insufficient_privilege THEN
        RAISE NOTICE 'Insufficient privilege to create test_role_admin, skipping';
    WHEN duplicate_object THEN
        RAISE NOTICE 'test_role_admin already exists, skipping';
END $$;

-- Log completion
SELECT 'Test roles script completed (some operations may have been skipped due to privileges)' AS status;
