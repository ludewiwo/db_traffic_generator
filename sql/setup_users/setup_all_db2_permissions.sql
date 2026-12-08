-- DB2 Database Permissions Setup Script
-- Run this script as db2inst1 (DB2 instance owner)
-- This grants all necessary permissions for database users
-- Part 2 of 2: SQL Permissions
-- Generated from config.json

-- Prerequisites: OS users must already exist (run setup_all_db2_os_users.sh first)

-- Usage:
--   su - db2inst1
--   db2 -tvf sql/setup_users/setup_all_db2_permissions.sql

CONNECT TO functest;

ECHO ================================================================================;
ECHO DB2 Database Permissions Setup for Database Traffic Generator;
ECHO ================================================================================;
ECHO This script will configure DB2 permissions for:;
ECHO   - Primary user: wolf;
ECHO   - Parallel users: vendor, customer, provider, dealer, showuser;
ECHO ================================================================================;

-- ============================================================================
-- PART 1: CREATE DB2 USERS (MAP TO OS USERS)
-- ============================================================================

ECHO;
ECHO [1/3] Creating DB2 Users and Mapping to OS Users;
ECHO ================================================================================;

-- Create primary user (wolf)
ECHO Creating DB2 user: wolf;
CREATE USER wolf;

-- Create user vendor
ECHO Creating DB2 user: vendor;
CREATE USER vendor;

-- Create user customer
ECHO Creating DB2 user: customer;
CREATE USER customer;

-- Create user provider
ECHO Creating DB2 user: provider;
CREATE USER provider;

-- Create user dealer
ECHO Creating DB2 user: dealer;
CREATE USER dealer;

-- Create user showuser
ECHO Creating DB2 user: showuser;
CREATE USER showuser;

ECHO All DB2 users created successfully!;

-- ============================================================================
-- PART 2: GRANT DATABASE-LEVEL PRIVILEGES
-- ============================================================================

ECHO;
ECHO [2/3] Granting Database-Level Privileges;
ECHO ================================================================================;

-- Grant privileges to primary user (wolf)
ECHO Granting privileges to primary user: wolf;
GRANT CONNECT ON DATABASE TO USER wolf;
GRANT CREATETAB ON DATABASE TO USER wolf;
GRANT DBADM ON DATABASE TO USER wolf;
GRANT IMPLICIT_SCHEMA ON DATABASE TO USER wolf;
GRANT BINDADD ON DATABASE TO USER wolf;
GRANT CREATE_NOT_FENCED_ROUTINE ON DATABASE TO USER wolf;
GRANT CREATE_EXTERNAL_ROUTINE ON DATABASE TO USER wolf;
GRANT LOAD ON DATABASE TO USER wolf;
GRANT SECADM ON DATABASE TO USER wolf;

ECHO Primary user wolf configured with DBADM privileges!;

-- Grant privileges to parallel user (vendor)
ECHO Granting privileges to parallel user: vendor;
GRANT CONNECT ON DATABASE TO USER vendor;
GRANT CREATETAB ON DATABASE TO USER vendor;
GRANT IMPLICIT_SCHEMA ON DATABASE TO USER vendor;
GRANT BINDADD ON DATABASE TO USER vendor;

-- Grant privileges to parallel user (customer)
ECHO Granting privileges to parallel user: customer;
GRANT CONNECT ON DATABASE TO USER customer;
GRANT CREATETAB ON DATABASE TO USER customer;
GRANT IMPLICIT_SCHEMA ON DATABASE TO USER customer;
GRANT BINDADD ON DATABASE TO USER customer;

-- Grant privileges to parallel user (provider)
ECHO Granting privileges to parallel user: provider;
GRANT CONNECT ON DATABASE TO USER provider;
GRANT CREATETAB ON DATABASE TO USER provider;
GRANT IMPLICIT_SCHEMA ON DATABASE TO USER provider;
GRANT BINDADD ON DATABASE TO USER provider;

-- Grant privileges to parallel user (dealer)
ECHO Granting privileges to parallel user: dealer;
GRANT CONNECT ON DATABASE TO USER dealer;
GRANT CREATETAB ON DATABASE TO USER dealer;
GRANT IMPLICIT_SCHEMA ON DATABASE TO USER dealer;
GRANT BINDADD ON DATABASE TO USER dealer;

-- Grant privileges to parallel user (showuser)
ECHO Granting privileges to parallel user: showuser;
GRANT CONNECT ON DATABASE TO USER showuser;
GRANT CREATETAB ON DATABASE TO USER showuser;
GRANT IMPLICIT_SCHEMA ON DATABASE TO USER showuser;
GRANT BINDADD ON DATABASE TO USER showuser;

ECHO All parallel users configured successfully!;

-- ============================================================================
-- PART 3: VERIFY USER CREATION AND PRIVILEGES
-- ============================================================================

ECHO;
ECHO [3/3] Verifying User Creation and Privileges;
ECHO ================================================================================;

ECHO;
ECHO Database-level privileges for all users:;
ECHO;

SELECT 
    grantee AS username,
    granteetype AS user_type,
    connectauth AS connect,
    createtabauth AS create_table,
    dbadmauth AS db_admin,
    implschemaauth AS implicit_schema
FROM syscat.dbauth 
WHERE grantee IN ('WOLF', 'VENDOR', 'CUSTOMER', 'PROVIDER', 'DEALER', 'SHOWUSER')
ORDER BY grantee;

COMMIT;

ECHO;
ECHO ================================================================================;
ECHO Database Permissions Setup Completed Successfully!;
ECHO ================================================================================;
ECHO;
ECHO Users Configured:;
ECHO   Primary:  wolf (DBADM);
ECHO   Parallel: vendor, customer, provider, dealer, showuser;
ECHO;
ECHO Next Steps:;
ECHO   1. Run the application to create schema objects:;
ECHO      python main.py;
ECHO;
ECHO   2. After schema creation, grant parallel users access to tables/procedures:;
ECHO      db2 -tvf sql/setup_users/grant_parallel_users_access.sql;
ECHO;
ECHO   3. Or the application will automatically grant privileges if configured;
ECHO;
ECHO ================================================================================;
ECHO;

CONNECT RESET;
