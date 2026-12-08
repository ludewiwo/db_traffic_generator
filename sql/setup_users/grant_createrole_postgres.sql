-- PostgreSQL: Grant CREATEROLE privilege to all test users
-- This script must be run as a PostgreSQL superuser (e.g., postgres)
-- 
-- Purpose: Enable users to create and drop roles/users for testing
-- Required for: CREATE ROLE, DROP ROLE, CREATE USER, DROP USER operations
--
-- Usage:
--   psql -U postgres -d functiontest -f grant_createrole_postgres.sql

\echo 'Granting CREATEROLE privilege to test users...'

-- Connect to the test database
\c functiontest

-- Grant CREATEROLE to schema owner
ALTER ROLE cars WITH CREATEROLE;
\echo 'Granted CREATEROLE to cars'

-- Grant CREATEROLE to parallel users
ALTER ROLE vendor WITH CREATEROLE;
\echo 'Granted CREATEROLE to vendor'

ALTER ROLE customer WITH CREATEROLE;
\echo 'Granted CREATEROLE to customer'

ALTER ROLE dealer WITH CREATEROLE;
\echo 'Granted CREATEROLE to dealer'

ALTER ROLE reader WITH CREATEROLE;
\echo 'Granted CREATEROLE to reader'

-- Verify privileges
\echo ''
\echo 'Verifying CREATEROLE privileges:'
SELECT 
    rolname AS "Role Name",
    CASE WHEN rolcreaterole THEN 'YES' ELSE 'NO' END AS "Can Create Roles"
FROM pg_roles 
WHERE rolname IN ('cars', 'vendor', 'customer', 'dealer', 'reader')
ORDER BY rolname;

\echo ''
\echo 'CREATEROLE privileges granted successfully!'
\echo 'Users can now create and drop roles/users for testing.'

-- Made with Bob
