-- Oracle Drop Procedures and Functions Script
-- Car Ordering Domain

-- Drop procedures
DROP PROCEDURE update_order_status;
DROP PROCEDURE update_car_price_batch;
DROP PROCEDURE archive_old_orders;

-- Drop functions
DROP FUNCTION calculate_order_discount;
DROP FUNCTION get_vendor_order_count;
DROP FUNCTION get_avg_price_by_status;
DROP FUNCTION is_order_overdue;
DROP FUNCTION get_order_price_percentile;

-- Made with Bob
