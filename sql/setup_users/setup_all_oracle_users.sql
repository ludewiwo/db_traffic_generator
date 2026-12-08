-- Oracle Complete User Setup Script
-- Run this script as SYSDBA or a user with CREATE USER and GRANT privileges
-- This creates ALL users (primary + parallel) with ALL necessary privileges
-- Generated from config.json

-- The password for all created users is requested at run time, it is not stored here.
SET VERIFY OFF
ACCEPT user_password CHAR PROMPT 'Password for the new users: ' HIDE

SET ECHO ON
SET FEEDBACK ON
WHENEVER SQLERROR CONTINUE

PROMPT ================================================================================
PROMPT Oracle Complete User Setup for Database Traffic Generator
PROMPT ================================================================================
PROMPT This script will create:
PROMPT   - Primary user: cars (schema owner with full privileges)
PROMPT   - Parallel users: vendor, dealer, customer, readuser
PROMPT ================================================================================

-- ============================================================================
-- PART 1: DROP EXISTING USERS (if they exist)
-- ============================================================================

PROMPT
PROMPT [1/4] Dropping Existing Users (if any)
PROMPT ================================================================================

DROP USER cars CASCADE;
DROP USER vendor CASCADE;
DROP USER dealer CASCADE;
DROP USER customer CASCADE;
DROP USER readuser CASCADE;

PROMPT Existing users dropped (errors are OK if users didn't exist)

-- ============================================================================
-- PART 2: CREATE PRIMARY USER (SCHEMA OWNER)
-- ============================================================================

PROMPT
PROMPT [2/4] Creating Primary User (Schema Owner)
PROMPT ================================================================================

-- Create the primary application user (cars) - this is the schema owner
PROMPT Creating primary user: cars
CREATE USER cars IDENTIFIED BY "&user_password"
  DEFAULT TABLESPACE USERS
  TEMPORARY TABLESPACE TEMP
  QUOTA UNLIMITED ON USERS;

-- Grant ALL necessary privileges to cars (schema owner)
PROMPT Granting privileges to cars...

-- Session and basic privileges
GRANT CREATE SESSION TO cars;
GRANT RESOURCE TO cars;           -- Includes CREATE TABLE, SEQUENCE, PROCEDURE, TRIGGER

-- Object creation privileges (explicit grants for clarity)
GRANT CREATE TABLE TO cars;
GRANT CREATE VIEW TO cars;
GRANT CREATE SEQUENCE TO cars;
GRANT CREATE PROCEDURE TO cars;
GRANT CREATE TRIGGER TO cars;
GRANT CREATE SYNONYM TO cars;
GRANT CREATE TYPE TO cars;
GRANT CREATE ROLE, DROP ANY ROLE TO cars;
GRANT CREATE USER, DROP USER TO cars;


-- Note: CREATE ROLE privilege requires DBA role or explicit grant from SYSDBA
-- If you need test roles, grant manually: GRANT CREATE ROLE TO cars;
-- For this application, test roles are optional (DCL operations disabled by default)

PROMPT Primary user 'cars' created with full privileges!

-- ============================================================================
-- PART 3: CREATE PARALLEL USERS
-- ============================================================================

PROMPT
PROMPT [3/4] Creating Parallel Users
PROMPT ================================================================================

-- Create user vendor
PROMPT Creating parallel user: vendor
CREATE USER vendor IDENTIFIED BY "&user_password"
  DEFAULT TABLESPACE USERS
  TEMPORARY TABLESPACE TEMP
  QUOTA UNLIMITED ON USERS;

-- Grant basic privileges + DDL privileges for testing
GRANT CREATE SESSION TO vendor;
GRANT CREATE TABLE TO vendor;
GRANT CREATE VIEW TO vendor;
GRANT CREATE SEQUENCE TO vendor;

-- Create user dealer
PROMPT Creating parallel user: dealer
CREATE USER dealer IDENTIFIED BY "&user_password"
  DEFAULT TABLESPACE USERS
  TEMPORARY TABLESPACE TEMP
  QUOTA UNLIMITED ON USERS;

GRANT CREATE SESSION TO dealer;
GRANT CREATE TABLE TO dealer;
GRANT CREATE VIEW TO dealer;
GRANT CREATE SEQUENCE TO dealer;

-- Create user customer
PROMPT Creating parallel user: customer
CREATE USER customer IDENTIFIED BY "&user_password"
  DEFAULT TABLESPACE USERS
  TEMPORARY TABLESPACE TEMP
  QUOTA UNLIMITED ON USERS;

GRANT CREATE SESSION TO customer;
GRANT CREATE TABLE TO customer;
GRANT CREATE VIEW TO customer;
GRANT CREATE SEQUENCE TO customer;

-- Create user readuser
PROMPT Creating parallel user: readuser
CREATE USER readuser IDENTIFIED BY "&user_password"
  DEFAULT TABLESPACE USERS
  TEMPORARY TABLESPACE TEMP
  QUOTA UNLIMITED ON USERS;

GRANT CREATE SESSION TO readuser;
GRANT CREATE TABLE TO readuser;
GRANT CREATE VIEW TO readuser;
GRANT CREATE SEQUENCE TO readuser;

PROMPT All parallel users created successfully!

-- ============================================================================
-- PART 4: VERIFY USER CREATION
-- ============================================================================

PROMPT
PROMPT [4/4] Verifying User Creation
PROMPT ================================================================================

SELECT username, account_status, default_tablespace, created
FROM dba_users
WHERE username IN ('CARS', 'VENDOR', 'DEALER', 'CUSTOMER', 'READUSER')
ORDER BY username;

COMMIT;

PROMPT
PROMPT ================================================================================
PROMPT User setup completed successfully!
PROMPT ================================================================================
PROMPT
PROMPT Users Created:
PROMPT   Primary (Schema Owner): cars
PROMPT     - Full privileges including CREATE ROLE
PROMPT     - Will own all schema objects (tables, procedures, etc.)
PROMPT
PROMPT   Parallel Workers: vendor, dealer, customer, readuser
PROMPT     - Basic connection privileges
PROMPT     - Will receive table/procedure access from application
PROMPT
PROMPT Next Steps:
PROMPT   1. Run the application: python main.py
PROMPT      - Creates schema objects in CARS schema
PROMPT      - Automatically grants parallel users access to:
PROMPT        * All tables (SELECT, INSERT, UPDATE, DELETE)
PROMPT        * All procedures and functions (EXECUTE)
PROMPT
PROMPT   2. The application handles all privilege grants automatically
PROMPT      - No manual grants needed
PROMPT      - Parallel users get access after schema creation
PROMPT
PROMPT ================================================================================
PROMPT

-- Made with Bob
