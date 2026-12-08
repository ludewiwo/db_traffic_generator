-- DB2 Database Schema Cleanup Script
-- Drop Performance Test Objects

-- Drop table if exists
DROP TABLE performance_test_data;

-- Drop sequence if exists
DROP SEQUENCE performance_test_seq;

COMMIT;

-- Made with Bob
