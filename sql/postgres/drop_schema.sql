-- PostgreSQL Database Schema Cleanup Script
-- Drop Performance Test Objects

-- Drop tables if they exist
DROP TABLE IF EXISTS order_timeline CASCADE;
DROP TABLE IF EXISTS car_orders CASCADE;
DROP TABLE IF EXISTS customers CASCADE;
DROP TABLE IF EXISTS car_models CASCADE;
DROP TABLE IF EXISTS car_colors CASCADE;
DROP TABLE IF EXISTS vendors CASCADE;
DROP TABLE IF EXISTS performance_test_data CASCADE;

-- Drop sequences if they exist
DROP SEQUENCE IF EXISTS customers_seq CASCADE;
DROP SEQUENCE IF EXISTS vendors_seq CASCADE;
DROP SEQUENCE IF EXISTS car_models_seq CASCADE;
DROP SEQUENCE IF EXISTS car_colors_seq CASCADE;
DROP SEQUENCE IF EXISTS car_orders_seq CASCADE;
DROP SEQUENCE IF EXISTS order_timeline_seq CASCADE;
DROP SEQUENCE IF EXISTS performance_test_seq CASCADE;

-- Drop functions if they exist
DROP FUNCTION IF EXISTS update_updated_at_column() CASCADE;
DROP FUNCTION IF EXISTS sync_order_dates_from_status() CASCADE;

-- Made with Bob
