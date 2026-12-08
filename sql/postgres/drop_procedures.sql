-- PostgreSQL Drop Procedures and Functions Script
-- Car Ordering Domain

-- Drop procedures
DROP PROCEDURE IF EXISTS update_order_status(BIGINT, VARCHAR);
DROP PROCEDURE IF EXISTS update_car_price_batch(VARCHAR, NUMERIC);
DROP PROCEDURE IF EXISTS archive_old_orders(INTEGER);

-- Drop functions
DROP FUNCTION IF EXISTS calculate_order_discount(NUMERIC, INTEGER);
DROP FUNCTION IF EXISTS get_vendor_order_count(BIGINT);
DROP FUNCTION IF EXISTS get_avg_price_by_status(VARCHAR);
DROP FUNCTION IF EXISTS is_order_overdue(BIGINT);
DROP FUNCTION IF EXISTS get_customer_stats(BIGINT);
DROP FUNCTION IF EXISTS get_order_price_percentile(BIGINT);

-- Drop custom types
DROP TYPE IF EXISTS customer_stats CASCADE;

-- Made with Bob
