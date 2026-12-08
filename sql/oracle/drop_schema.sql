-- Oracle Database Schema Cleanup Script
-- Drop Performance Test Objects

-- Drop table
BEGIN
   EXECUTE IMMEDIATE 'DROP TABLE performance_test_data CASCADE CONSTRAINTS';
EXCEPTION
   WHEN OTHERS THEN
      IF SQLCODE != -942 THEN
         RAISE;
      END IF;
END;
/

-- Drop sequence
BEGIN
   EXECUTE IMMEDIATE 'DROP SEQUENCE performance_test_seq';
EXCEPTION
   WHEN OTHERS THEN
      IF SQLCODE != -2289 THEN
         RAISE;
      END IF;
END;
/

COMMIT;

-- Made with Bob
