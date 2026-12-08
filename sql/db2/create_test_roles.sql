-- Create test roles for DB2
-- These roles are used for GRANT/REVOKE testing

-- Note: DB2 roles may require specific configuration
-- Ensure your DB2 instance supports role-based access control

-- Create test roles (ignore errors if they exist)
CREATE ROLE test_role_reader;
CREATE ROLE test_role_writer;
CREATE ROLE test_role_admin;

-- Log success
VALUES ('Test roles created successfully');

-- Made with Bob
