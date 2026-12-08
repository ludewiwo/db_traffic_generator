-- PostgreSQL Stored Procedures and Functions for Performance Testing
-- Car Ordering Domain - Procedures and Functions

-- Drop existing procedures and functions first to ensure clean recreation
DROP PROCEDURE IF EXISTS update_order_status(BIGINT, VARCHAR);
DROP PROCEDURE IF EXISTS update_car_price_batch(VARCHAR, NUMERIC);
DROP PROCEDURE IF EXISTS archive_old_orders(INTEGER);
DROP FUNCTION IF EXISTS calculate_order_discount(NUMERIC, INTEGER);
DROP FUNCTION IF EXISTS get_vendor_order_count(BIGINT);
DROP FUNCTION IF EXISTS get_avg_price_by_status(VARCHAR);
DROP FUNCTION IF EXISTS is_order_overdue(BIGINT);
DROP FUNCTION IF EXISTS get_customer_stats(BIGINT);
DROP FUNCTION IF EXISTS get_order_price_percentile(BIGINT);
DROP TYPE IF EXISTS customer_stats CASCADE;

-- Function: Calculate order discount based on total price and quantity
CREATE OR REPLACE FUNCTION calculate_order_discount(
    p_total_price NUMERIC,
    p_quantity INTEGER
) RETURNS NUMERIC
LANGUAGE plpgsql
AS $$
DECLARE
    v_discount NUMERIC;
BEGIN
    -- Calculate discount: 5% per car ordered, max 25%
    v_discount := p_total_price * (p_quantity * 0.05);
    IF v_discount > (p_total_price * 0.25) THEN
        v_discount := p_total_price * 0.25;
    END IF;
    RETURN v_discount;
END;
$$;

-- Function: Get order count by vendor
CREATE OR REPLACE FUNCTION get_vendor_order_count(
    p_vendor_id BIGINT
) RETURNS INTEGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_count INTEGER;
BEGIN
    SELECT COUNT(*) INTO v_count
    FROM car_orders
    WHERE vendor_id = p_vendor_id;
    RETURN v_count;
END;
$$;

-- Function: Get average price by order status
CREATE OR REPLACE FUNCTION get_avg_price_by_status(
    p_status VARCHAR
) RETURNS NUMERIC
LANGUAGE plpgsql
AS $$
DECLARE
    v_avg_price NUMERIC;
BEGIN
    SELECT AVG(total_price) INTO v_avg_price
    FROM car_orders
    WHERE status = p_status;
    RETURN COALESCE(v_avg_price, 0);
END;
$$;

-- Procedure: Update order status
CREATE OR REPLACE PROCEDURE update_order_status(
    p_order_id BIGINT,
    p_new_status VARCHAR
)
LANGUAGE plpgsql
AS $$
DECLARE
    v_count INTEGER;
    v_updated BOOLEAN;
BEGIN
    -- Check if order exists first
    SELECT COUNT(*) INTO v_count
    FROM car_orders
    WHERE id = p_order_id;
    
    -- Only update if order exists
    IF v_count > 0 THEN
        UPDATE car_orders
        SET status = p_new_status,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = p_order_id;
        
        -- Check if update was successful
        GET DIAGNOSTICS v_count = ROW_COUNT;
        
        -- Only add timeline entry if order was actually updated
        IF v_count > 0 THEN
            INSERT INTO order_timeline (order_id, event_status, event_time)
            VALUES (p_order_id, p_new_status, CURRENT_TIMESTAMP);
        END IF;
    END IF;
END;
$$;

-- Procedure: Update car model price for a specific brand
CREATE OR REPLACE PROCEDURE update_car_price_batch(
    p_brand VARCHAR,
    p_price_adjustment NUMERIC
)
LANGUAGE plpgsql
AS $$
DECLARE
    v_count INTEGER;
    v_model_id BIGINT;
BEGIN
    -- Lock rows first to prevent deadlocks, then update
    -- Using FOR UPDATE SKIP LOCKED to avoid waiting
    FOR v_model_id IN
        SELECT id FROM car_models
        WHERE brand = p_brand
        FOR UPDATE SKIP LOCKED
    LOOP
        UPDATE car_models
        SET base_price = base_price + p_price_adjustment
        WHERE id = v_model_id;
    END LOOP;
    
    GET DIAGNOSTICS v_count = ROW_COUNT;
    
    RAISE NOTICE 'Updated % car models', v_count;
END;
$$;

-- Function: Get customer statistics (returns composite type)
CREATE TYPE customer_stats AS (
    order_count INTEGER,
    avg_order_price NUMERIC,
    max_order_price NUMERIC,
    min_order_price NUMERIC
);

CREATE OR REPLACE FUNCTION get_customer_stats(
    p_customer_id BIGINT
) RETURNS customer_stats
LANGUAGE plpgsql
AS $$
DECLARE
    result customer_stats;
BEGIN
    SELECT COUNT(*),
           AVG(total_price),
           MAX(total_price),
           MIN(total_price)
    INTO result.order_count, result.avg_order_price, result.max_order_price, result.min_order_price
    FROM car_orders
    WHERE customer_id = p_customer_id;
    
    IF result.order_count IS NULL THEN
        result.order_count := 0;
        result.avg_order_price := 0;
        result.max_order_price := 0;
        result.min_order_price := 0;
    END IF;
    
    RETURN result;
END;
$$;

-- Function: Check if order is overdue (no delivery after 30 days)
CREATE OR REPLACE FUNCTION is_order_overdue(
    p_order_id BIGINT
) RETURNS VARCHAR
LANGUAGE plpgsql
AS $$
DECLARE
    v_order_date TIMESTAMP;
    v_delivery_date TIMESTAMP;
    v_status VARCHAR;
    v_days_since_order INTEGER;
BEGIN
    SELECT order_date, delivery_date, status 
    INTO v_order_date, v_delivery_date, v_status
    FROM car_orders
    WHERE id = p_order_id;
    
    IF NOT FOUND THEN
        RETURN 'UNKNOWN';
    END IF;
    
    -- If already delivered, not overdue
    IF v_status = 'DELIVERED' OR v_status = 'PAID' THEN
        RETURN 'NO';
    END IF;
    
    v_days_since_order := EXTRACT(DAY FROM AGE(CURRENT_TIMESTAMP, v_order_date));
    
    IF v_days_since_order > 30 THEN
        RETURN 'YES';
    ELSE
        RETURN 'NO';
    END IF;
END;
$$;

-- Procedure: Archive old orders (demonstration of complex logic)
CREATE OR REPLACE PROCEDURE archive_old_orders(
    p_days_old INTEGER DEFAULT 365
)
LANGUAGE plpgsql
AS $$
DECLARE
    v_cutoff_date TIMESTAMP;
    v_archived_count INTEGER;
BEGIN
    v_cutoff_date := CURRENT_TIMESTAMP - (p_days_old || ' days')::INTERVAL;
    
    -- In a real scenario, this would move data to an archive table
    -- For testing, we'll just update a note in the order
    UPDATE car_orders
    SET customer_note = COALESCE(customer_note || ' ', '') || '[ARCHIVED]',
        updated_at = CURRENT_TIMESTAMP
    WHERE status = 'PAID'
    AND order_date < v_cutoff_date
    AND (customer_note IS NULL OR customer_note NOT LIKE '%[ARCHIVED]%');
    
    GET DIAGNOSTICS v_archived_count = ROW_COUNT;
    
    RAISE NOTICE 'Archived % orders', v_archived_count;
END;
$$;

-- Function: Get price percentile for an order
CREATE OR REPLACE FUNCTION get_order_price_percentile(
    p_order_id BIGINT
) RETURNS NUMERIC
LANGUAGE plpgsql
AS $$
DECLARE
    v_price NUMERIC;
    v_percentile NUMERIC;
BEGIN
    SELECT total_price INTO v_price
    FROM car_orders
    WHERE id = p_order_id;
    
    IF NOT FOUND THEN
        RETURN NULL;
    END IF;
    
    SELECT PERCENT_RANK() OVER (ORDER BY total_price) * 100 INTO v_percentile
    FROM car_orders
    WHERE total_price <= v_price
    ORDER BY total_price DESC
    LIMIT 1;
    
    RETURN ROUND(v_percentile, 2);
END;
$$;

-- Grant execute permissions to all users
GRANT EXECUTE ON FUNCTION calculate_order_discount TO PUBLIC;
GRANT EXECUTE ON FUNCTION get_vendor_order_count TO PUBLIC;
GRANT EXECUTE ON FUNCTION get_avg_price_by_status TO PUBLIC;
GRANT EXECUTE ON FUNCTION is_order_overdue TO PUBLIC;
GRANT EXECUTE ON FUNCTION get_customer_stats TO PUBLIC;
GRANT EXECUTE ON FUNCTION get_order_price_percentile TO PUBLIC;
GRANT EXECUTE ON PROCEDURE update_order_status TO PUBLIC;
GRANT EXECUTE ON PROCEDURE update_car_price_batch TO PUBLIC;
GRANT EXECUTE ON PROCEDURE archive_old_orders TO PUBLIC;

-- Made with Bob
