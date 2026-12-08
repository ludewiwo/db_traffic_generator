-- Create test roles for Oracle
-- These roles are used for GRANT/REVOKE testing

-- Drop roles if they exist (ignore errors)
BEGIN
    EXECUTE IMMEDIATE 'DROP ROLE test_role_reader';
EXCEPTION
    WHEN OTHERS THEN NULL;
END;
/

BEGIN
    EXECUTE IMMEDIATE 'DROP ROLE test_role_writer';
EXCEPTION
    WHEN OTHERS THEN NULL;
END;
/

BEGIN
    EXECUTE IMMEDIATE 'DROP ROLE test_role_admin';
EXCEPTION
    WHEN OTHERS THEN NULL;
END;
/

-- Create test roles
CREATE ROLE test_role_reader;
CREATE ROLE test_role_writer;
CREATE ROLE test_role_admin;

-- Grant basic privileges to roles (CREATE SESSION instead of CONNECT)
GRANT CREATE SESSION TO test_role_reader;
GRANT CREATE SESSION TO test_role_writer;
GRANT CREATE SESSION TO test_role_admin;

-- Log success
SELECT 'Test roles created successfully' AS status FROM DUAL;

-- Made with Bob
