-- DB2 Grant Parallel Users Access to Schema Objects
-- Run this script AFTER the application creates schema objects
-- This grants parallel users access to all tables, procedures, and functions
-- Generated from config.json

-- Usage:
--   su - db2inst1
--   db2 -tvf sql/setup_users/grant_parallel_users_access.sql

CONNECT TO functest;

ECHO ================================================================================;
ECHO Granting Parallel Users Access to Schema Objects;
ECHO ================================================================================;
ECHO This script grants vendor, customer, provider, dealer, showuser access to:;
ECHO   - All tables (SELECT, INSERT, UPDATE, DELETE);
ECHO   - All procedures (EXECUTE);
ECHO   - All functions (EXECUTE);
ECHO   - All sequences (USAGE);
ECHO ================================================================================;

-- ============================================================================
-- GRANT ACCESS TO TABLES
-- ============================================================================

ECHO;
ECHO [1/4] Granting access to all tables;
ECHO ================================================================================;

-- Get current schema
VALUES CURRENT SCHEMA;

-- Grant table privileges
BEGIN
    FOR v_table AS
        SELECT tabname 
        FROM syscat.tables 
        WHERE tabschema = CURRENT SCHEMA 
          AND type = 'T'
    DO
        EXECUTE IMMEDIATE 'GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE ' || v_table.tabname || ' TO USER vendor';
        EXECUTE IMMEDIATE 'GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE ' || v_table.tabname || ' TO USER customer';
        EXECUTE IMMEDIATE 'GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE ' || v_table.tabname || ' TO USER provider';
        EXECUTE IMMEDIATE 'GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE ' || v_table.tabname || ' TO USER dealer';
        EXECUTE IMMEDIATE 'GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE ' || v_table.tabname || ' TO USER showuser';
        
        CALL DBMS_OUTPUT.PUT_LINE('  Granted access to table: ' || v_table.tabname);
    END FOR;
END;

ECHO Table privileges granted successfully!;

-- ============================================================================
-- GRANT ACCESS TO PROCEDURES
-- ============================================================================

ECHO;
ECHO [2/4] Granting access to all procedures;
ECHO ================================================================================;

BEGIN
    FOR v_proc AS
        SELECT routinename 
        FROM syscat.routines 
        WHERE routineschema = CURRENT SCHEMA 
          AND routinetype = 'P'
    DO
        EXECUTE IMMEDIATE 'GRANT EXECUTE ON PROCEDURE ' || v_proc.routinename || ' TO USER vendor';
        EXECUTE IMMEDIATE 'GRANT EXECUTE ON PROCEDURE ' || v_proc.routinename || ' TO USER customer';
        EXECUTE IMMEDIATE 'GRANT EXECUTE ON PROCEDURE ' || v_proc.routinename || ' TO USER provider';
        EXECUTE IMMEDIATE 'GRANT EXECUTE ON PROCEDURE ' || v_proc.routinename || ' TO USER dealer';
        EXECUTE IMMEDIATE 'GRANT EXECUTE ON PROCEDURE ' || v_proc.routinename || ' TO USER showuser';
        
        CALL DBMS_OUTPUT.PUT_LINE('  Granted access to procedure: ' || v_proc.routinename);
    END FOR;
END;

ECHO Procedure privileges granted successfully!;

-- ============================================================================
-- GRANT ACCESS TO FUNCTIONS
-- ============================================================================

ECHO;
ECHO [3/4] Granting access to all functions;
ECHO ================================================================================;

BEGIN
    FOR v_func AS
        SELECT routinename 
        FROM syscat.routines 
        WHERE routineschema = CURRENT SCHEMA 
          AND routinetype = 'F'
    DO
        EXECUTE IMMEDIATE 'GRANT EXECUTE ON FUNCTION ' || v_func.routinename || ' TO USER vendor';
        EXECUTE IMMEDIATE 'GRANT EXECUTE ON FUNCTION ' || v_func.routinename || ' TO USER customer';
        EXECUTE IMMEDIATE 'GRANT EXECUTE ON FUNCTION ' || v_func.routinename || ' TO USER provider';
        EXECUTE IMMEDIATE 'GRANT EXECUTE ON FUNCTION ' || v_func.routinename || ' TO USER dealer';
        EXECUTE IMMEDIATE 'GRANT EXECUTE ON FUNCTION ' || v_func.routinename || ' TO USER showuser';
        
        CALL DBMS_OUTPUT.PUT_LINE('  Granted access to function: ' || v_func.routinename);
    END FOR;
END;

ECHO Function privileges granted successfully!;

-- ============================================================================
-- GRANT ACCESS TO SEQUENCES
-- ============================================================================

ECHO;
ECHO [4/4] Granting access to all sequences;
ECHO ================================================================================;

BEGIN
    FOR v_seq AS
        SELECT seqname 
        FROM syscat.sequences 
        WHERE seqschema = CURRENT SCHEMA
          AND seqtype = 'S'
    DO
        EXECUTE IMMEDIATE 'GRANT USAGE ON SEQUENCE ' || v_seq.seqname || ' TO USER vendor';
        EXECUTE IMMEDIATE 'GRANT USAGE ON SEQUENCE ' || v_seq.seqname || ' TO USER customer';
        EXECUTE IMMEDIATE 'GRANT USAGE ON SEQUENCE ' || v_seq.seqname || ' TO USER provider';
        EXECUTE IMMEDIATE 'GRANT USAGE ON SEQUENCE ' || v_seq.seqname || ' TO USER dealer';
        EXECUTE IMMEDIATE 'GRANT USAGE ON SEQUENCE ' || v_seq.seqname || ' TO USER showuser';
        
        CALL DBMS_OUTPUT.PUT_LINE('  Granted access to sequence: ' || v_seq.seqname);
    END FOR;
END;

ECHO Sequence privileges granted successfully!;

-- ============================================================================
-- VERIFY GRANTS
-- ============================================================================

ECHO;
ECHO Verifying grants for parallel users;
ECHO ================================================================================;

ECHO;
ECHO Table privileges:;
SELECT 
    grantee,
    tabname,
    controlauth,
    selectauth,
    insertauth,
    updateauth,
    deleteauth
FROM syscat.tabauth
WHERE grantee IN ('VENDOR', 'CUSTOMER', 'PROVIDER', 'DEALER', 'SHOWUSER')
  AND tabschema = CURRENT SCHEMA
ORDER BY grantee, tabname;

ECHO;
ECHO Routine privileges:;
SELECT 
    grantee,
    routinename,
    routinetype,
    executeauth
FROM syscat.routineauth
WHERE grantee IN ('VENDOR', 'CUSTOMER', 'PROVIDER', 'DEALER', 'SHOWUSER'')
  AND routineschema = CURRENT SCHEMA
ORDER BY grantee, routinename;

COMMIT;

ECHO;
ECHO ================================================================================;
ECHO Parallel Users Access Granted Successfully!;
ECHO ================================================================================;
ECHO;
ECHO All parallel users now have access to:;
ECHO   - Tables: SELECT, INSERT, UPDATE, DELETE;
ECHO   - Procedures: EXECUTE;
ECHO   - Functions: EXECUTE;
ECHO   - Sequences: USAGE;
ECHO;
ECHO You can now run performance tests with parallel users:;
ECHO   python main.py;
ECHO;
ECHO ================================================================================;
ECHO;

CONNECT RESET;
