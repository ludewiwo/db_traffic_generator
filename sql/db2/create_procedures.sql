-- DB2 Stored Procedures and Functions for Performance Testing
-- Car Ordering Domain Schema

-- Function: Calculate order discount based on total price and quantity
CREATE OR REPLACE FUNCTION calculate_order_discount(
    p_total_price DECIMAL(10,2),
    p_quantity INTEGER
) RETURNS DECIMAL(10,2)
LANGUAGE SQL
DETERMINISTIC
BEGIN ATOMIC
    DECLARE v_discount DECIMAL(10,2);
    -- Calculate discount: 5% per car ordered, max 25%
    SET v_discount = p_total_price * (p_quantity * 0.05);
    IF v_discount > (p_total_price * 0.25) THEN
        SET v_discount = p_total_price * 0.25;
    END IF;
    RETURN ROUND(v_discount, 2);
END@

-- Function: Get order count by vendor
CREATE OR REPLACE FUNCTION get_vendor_order_count(
    p_vendor_id INTEGER
) RETURNS INTEGER
LANGUAGE SQL
READS SQL DATA
BEGIN ATOMIC
    DECLARE v_count INTEGER;
    SET v_count = (SELECT COUNT(*) FROM car_orders WHERE vendor_id = p_vendor_id);
    RETURN v_count;
END@

-- Function: Get average price by order status
CREATE OR REPLACE FUNCTION get_avg_price_by_status(
    p_status VARCHAR(20)
) RETURNS DECIMAL(10,2)
LANGUAGE SQL
READS SQL DATA
BEGIN ATOMIC
    DECLARE v_avg_price DECIMAL(10,2);
    SET v_avg_price = (SELECT COALESCE(AVG(total_price), 0) FROM car_orders WHERE status = p_status);
    RETURN ROUND(v_avg_price, 2);
END@

-- Function: Check if order is overdue (no delivery after 30 days)
CREATE OR REPLACE FUNCTION is_order_overdue(
    p_order_id BIGINT
) RETURNS VARCHAR(10)
LANGUAGE SQL
READS SQL DATA
BEGIN ATOMIC
    DECLARE v_order_date TIMESTAMP;
    DECLARE v_delivery_date TIMESTAMP;
    DECLARE v_status VARCHAR(20);
    DECLARE v_days_since_order INTEGER;
    
    -- Get order details
    SET (v_order_date, v_delivery_date, v_status) = (
        SELECT order_date, delivery_date, status
        FROM car_orders
        WHERE id = p_order_id
    );
    
    -- If already delivered, not overdue
    IF v_status IN ('DELIVERED', 'PAID') THEN
        RETURN 'NO';
    END IF;
    
    -- Calculate days since order
    SET v_days_since_order = DAYS(CURRENT_DATE) - DAYS(DATE(v_order_date));
    
    IF v_days_since_order > 30 THEN
        RETURN 'YES';
    ELSE
        RETURN 'NO';
    END IF;
END@

-- Procedure: Update order status
CREATE OR REPLACE PROCEDURE update_order_status(
    IN p_order_id BIGINT,
    IN p_new_status VARCHAR(20)
)
LANGUAGE SQL
MODIFIES SQL DATA
BEGIN
    DECLARE v_count INTEGER;
    DECLARE CONTINUE HANDLER FOR SQLEXCEPTION
    BEGIN
        -- Error handling - rollback on error
        ROLLBACK;
    END;
    
    -- Check if order exists first
    SET v_count = (SELECT COUNT(*) FROM car_orders WHERE id = p_order_id);
    
    -- Only update if order exists
    IF v_count > 0 THEN
        UPDATE car_orders
        SET status = p_new_status,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = p_order_id;
        
        -- Add timeline entry if update was successful
        IF v_count > 0 THEN
            INSERT INTO order_timeline (order_id, event_status, event_time)
            VALUES (p_order_id, p_new_status, CURRENT_TIMESTAMP);
        END IF;
    END IF;
    
    COMMIT;
END@

-- Procedure: Update car model price for a specific brand
CREATE OR REPLACE PROCEDURE update_car_price_batch(
    IN p_brand VARCHAR(50),
    IN p_price_adjustment DECIMAL(10,2)
)
LANGUAGE SQL
MODIFIES SQL DATA
BEGIN
    DECLARE v_count INTEGER;
    DECLARE CONTINUE HANDLER FOR SQLEXCEPTION
    BEGIN
        -- Error handling - rollback on error
        ROLLBACK;
    END;
    
    UPDATE car_models
    SET base_price = base_price + p_price_adjustment
    WHERE brand = p_brand;
    
    GET DIAGNOSTICS v_count = ROW_COUNT;
    
    COMMIT;
END@

-- Procedure: Archive old orders (demonstration of complex logic)
CREATE OR REPLACE PROCEDURE archive_old_orders(
    IN p_days_old INTEGER
)
LANGUAGE SQL
MODIFIES SQL DATA
BEGIN
    DECLARE v_cutoff_date TIMESTAMP;
    DECLARE v_archived_count INTEGER;
    DECLARE CONTINUE HANDLER FOR SQLEXCEPTION
    BEGIN
        -- Error handling - rollback on error
        ROLLBACK;
    END;
    
    SET v_cutoff_date = CURRENT_TIMESTAMP - p_days_old DAYS;
    
    -- In a real scenario, this would move data to an archive table
    -- For testing, we'll just update a note in the order
    UPDATE car_orders
    SET customer_note = COALESCE(customer_note || ' ', '') || '[ARCHIVED]',
        updated_at = CURRENT_TIMESTAMP
    WHERE status = 'PAID'
    AND order_date < v_cutoff_date
    AND (customer_note IS NULL OR customer_note NOT LIKE '%[ARCHIVED]%');
    
    GET DIAGNOSTICS v_archived_count = ROW_COUNT;
    
    COMMIT;
END@

-- Procedure: Get order statistics by vendor
CREATE OR REPLACE PROCEDURE get_vendor_statistics(
    IN p_vendor_id INTEGER,
    OUT p_total_orders INTEGER,
    OUT p_total_revenue DECIMAL(15,2),
    OUT p_avg_order_value DECIMAL(10,2)
)
LANGUAGE SQL
READS SQL DATA
BEGIN
    SELECT 
        COUNT(*),
        COALESCE(SUM(total_price), 0),
        COALESCE(AVG(total_price), 0)
    INTO 
        p_total_orders,
        p_total_revenue,
        p_avg_order_value
    FROM car_orders
    WHERE vendor_id = p_vendor_id;
END@

-- Made with Bob
