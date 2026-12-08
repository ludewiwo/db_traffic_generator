-- PostgreSQL Complete User Setup Script
-- Run this script as a superuser (e.g., postgres)
-- This creates ALL users (primary + parallel) in one script
-- Generated from config.json
--
-- The password for all created users is passed on the command line, it is not stored here:
--   psql -U postgres -d <db> -v user_password='<password>' -f setup_all_postgres_users.sql

\if :{?user_password}
\else
  \echo 'ERROR: pass the password with  -v user_password=<password>'
  \quit
\endif

\echo '================================================================================'
\echo 'PostgreSQL Complete User Setup for Database Traffic Generator'
\echo '================================================================================'
\echo 'This script will create:'
\echo '  - Primary user: cars'
\echo '  - Parallel users: vendor, customer, dealer, reader, readuser'
\echo '================================================================================'

-- ============================================================================
-- PART 1: CREATE PRIMARY USER
-- ============================================================================

\echo ''
\echo '[1/3] Creating Primary User'
\echo '================================================================================'

-- Create the primary application user (cars)
\echo 'Creating primary user: cars'
CREATE USER cars WITH PASSWORD :'user_password';

-- Grant database connection
GRANT CONNECT ON DATABASE functiontest TO cars;

-- Grant schema creation privilege
GRANT CREATE ON DATABASE functiontest TO cars;

-- Grant all privileges on public schema
GRANT ALL PRIVILEGES ON SCHEMA public TO cars;

ALTER USER cars WITH CREATEROLE;

-- Make cars owner of public schema to avoid ownership issues
ALTER SCHEMA public OWNER TO cars;

-- Set default privileges for future objects created by cars
ALTER DEFAULT PRIVILEGES FOR USER cars IN SCHEMA public
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO cars;

ALTER DEFAULT PRIVILEGES FOR USER cars IN SCHEMA public
  GRANT USAGE, SELECT ON SEQUENCES TO cars;

ALTER DEFAULT PRIVILEGES FOR USER cars IN SCHEMA public
  GRANT EXECUTE ON FUNCTIONS TO cars;

ALTER DEFAULT PRIVILEGES FOR USER cars IN SCHEMA public
  GRANT EXECUTE ON ROUTINES TO cars;

\echo 'Primary user cars created successfully!'

-- ============================================================================
-- PART 2: CREATE PARALLEL USERS
-- ============================================================================

\echo ''
\echo '[2/3] Creating Parallel Users'
\echo '================================================================================'

-- Create user vendor
\echo 'Creating parallel user: vendor'
CREATE USER vendor WITH PASSWORD :'user_password';
GRANT CONNECT ON DATABASE functiontest TO vendor;
GRANT USAGE ON SCHEMA public TO vendor;
ALTER USER vendor WITH CREATEROLE;

-- Create user customer
\echo 'Creating parallel user: customer'
CREATE USER customer WITH PASSWORD :'user_password';
GRANT CONNECT ON DATABASE functiontest TO customer;
GRANT USAGE ON SCHEMA public TO customer;
ALTER USER customer WITH CREATEROLE;

-- Create user dealer
\echo 'Creating parallel user: dealer'
CREATE USER dealer WITH PASSWORD :'user_password';
GRANT CONNECT ON DATABASE functiontest TO dealer;
GRANT USAGE ON SCHEMA public TO dealer;
ALTER USER dealer WITH CREATEROLE;

-- Create user reader
\echo 'Creating parallel user: reader'
CREATE USER reader WITH PASSWORD :'user_password';
GRANT CONNECT ON DATABASE functiontest TO reader;
GRANT USAGE ON SCHEMA public TO reader;
ALTER USER reader WITH CREATEROLE;

-- Create user readuser
\echo 'Creating parallel user: readuser'
CREATE USER readuser WITH PASSWORD :'user_password';
GRANT CONNECT ON DATABASE functiontest TO readuser;
GRANT USAGE ON SCHEMA public TO readuser;
ALTER USER readuser WITH CREATEROLE;

\echo 'All parallel users created successfully!'

-- ============================================================================
-- PART 3: GRANT ACCESS TO SCHEMA OBJECTS
-- ============================================================================

\echo ''
\echo '[3/3] Setting Up Schema Access Permissions'
\echo '================================================================================'

-- Grant cars ability to grant privileges to other users
GRANT cars TO CURRENT_USER;

-- Set default privileges so parallel users get access to future objects
ALTER DEFAULT PRIVILEGES FOR USER cars IN SCHEMA public
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO vendor, customer, dealer, reader, readuser;

ALTER DEFAULT PRIVILEGES FOR USER cars IN SCHEMA public
  GRANT USAGE, SELECT ON SEQUENCES TO vendor, customer, dealer, reader, readuser;

ALTER DEFAULT PRIVILEGES FOR USER cars IN SCHEMA public
  GRANT EXECUTE ON FUNCTIONS TO vendor, customer, dealer, reader, readuser;

ALTER DEFAULT PRIVILEGES FOR USER cars IN SCHEMA public
  GRANT EXECUTE ON ROUTINES TO vendor, customer, dealer, reader, readuser;

\echo 'Schema access permissions configured!'
\echo ''
\echo 'Note: After schema objects are created, run this to grant access to existing objects:'
\echo '  GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO vendor, customer, dealer, reader, readuser;'
\echo '  GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO vendor, customer, dealer, reader, readuser;'
\echo '  GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO vendor, customer, dealer, reader, readuser;'
\echo '  GRANT EXECUTE ON ALL PROCEDURES IN SCHEMA public TO vendor, customer, dealer, reader, readuser;'

-- Verify all users were created
\echo ''
\echo 'Verifying user creation:'
\echo ''

SELECT usename AS username, 
       usecreatedb AS can_create_db,
       usesuper AS is_superuser,
       valuntil AS password_expiry
FROM pg_user
WHERE usename IN ('cars', 'vendor', 'customer', 'dealer', 'reader', 'readuser')
ORDER BY usename;

\echo ''
\echo '================================================================================'
\echo 'User setup completed successfully!'
\echo '================================================================================'
\echo ''
\echo 'Users Created:'
\echo '  Primary:  cars'
\echo '  Parallel: vendor, customer, dealer, reader, readuser'
\echo ''
\echo 'Next Steps:'
\echo '  1. Run the application: python main.py'
\echo '     This will create schema objects in the public schema'
\echo ''
\echo '  2. The application will automatically grant parallel users access to:'
\echo '     - All tables (SELECT, INSERT, UPDATE, DELETE)'
\echo '     - All sequences (USAGE, SELECT)'
\echo '     - All functions and procedures (EXECUTE)'
\echo ''
\echo '================================================================================'
\echo ''
