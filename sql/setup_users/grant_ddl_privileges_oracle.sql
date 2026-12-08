-- Grant DDL privileges to Oracle parallel users for testing
-- Run this as SYSTEM or a DBA user
-- This script grants CREATE TABLE, CREATE VIEW, and CREATE SEQUENCE privileges
-- to parallel users so they can perform DDL operations during testing

PROMPT Granting DDL privileges to Oracle parallel users...
PROMPT ================================================================================

-- Grant to vendor
PROMPT Granting DDL privileges to vendor...
GRANT CREATE TABLE TO vendor;
GRANT CREATE VIEW TO vendor;
GRANT CREATE SEQUENCE TO vendor;

-- Grant to dealer
PROMPT Granting DDL privileges to dealer...
GRANT CREATE TABLE TO dealer;
GRANT CREATE VIEW TO dealer;
GRANT CREATE SEQUENCE TO dealer;

-- Grant to customer
PROMPT Granting DDL privileges to customer...
GRANT CREATE TABLE TO customer;
GRANT CREATE VIEW TO customer;
GRANT CREATE SEQUENCE TO customer;

-- Grant to readuser
PROMPT Granting DDL privileges to readuser...
GRANT CREATE TABLE TO readuser;
GRANT CREATE VIEW TO readuser;
GRANT CREATE SEQUENCE TO readuser;

PROMPT
PROMPT ✅ DDL privileges granted successfully!
PROMPT
PROMPT Verifying privileges...
SELECT grantee, privilege
FROM dba_sys_privs
WHERE grantee IN ('VENDOR', 'DEALER', 'CUSTOMER', 'READUSER')
  AND privilege IN ('CREATE TABLE', 'CREATE VIEW', 'CREATE SEQUENCE')
ORDER BY grantee, privilege;

PROMPT
PROMPT Done!

-- Made with Bob
