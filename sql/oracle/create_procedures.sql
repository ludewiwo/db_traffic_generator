-- Oracle Stored Procedures and Functions for Performance Testing
-- Car Ordering Domain Schema

-- Function: Calculate order discount based on total price and quantity
CREATE OR REPLACE FUNCTION calculate_order_discount(
    p_total_price IN NUMBER,
    p_quantity IN NUMBER
) RETURN NUMBER
IS
    v_discount NUMBER;
BEGIN
    -- Calculate discount: 5% per car ordered, max 25%
    v_discount := p_total_price * (p_quantity * 0.05);
    IF v_discount > (p_total_price * 0.25) THEN
        v_discount := p_total_price * 0.25;
    END IF;
    RETURN ROUND(v_discount, 2);
END;
/

-- Function: Get order count by vendor
CREATE OR REPLACE FUNCTION get_vendor_order_count(
    p_vendor_id IN NUMBER
) RETURN NUMBER
IS
    v_count NUMBER;
BEGIN
    SELECT COUNT(*) INTO v_count
    FROM car_orders
    WHERE vendor_id = p_vendor_id;
    RETURN v_count;
END;
/

-- Function: Get average price by order status
CREATE OR REPLACE FUNCTION get_avg_price_by_status(
    p_status IN VARCHAR2
) RETURN NUMBER
IS
    v_avg_price NUMBER;
BEGIN
    SELECT NVL(AVG(total_price), 0) INTO v_avg_price
    FROM car_orders
    WHERE status = p_status;
    RETURN ROUND(v_avg_price, 2);
END;
/

-- Procedure: Update order status
CREATE OR REPLACE PROCEDURE update_order_status(
    p_order_id IN NUMBER,
    p_new_status IN VARCHAR2
)
IS
    v_count NUMBER;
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
        IF SQL%ROWCOUNT > 0 THEN
            -- Add timeline entry
            INSERT INTO order_timeline (order_id, event_status, event_time)
            VALUES (p_order_id, p_new_status, CURRENT_TIMESTAMP);
        END IF;
    END IF;
    COMMIT;
END;
/

-- Procedure: Update car model price for a specific brand
CREATE OR REPLACE PROCEDURE update_car_price_batch(
    p_brand IN VARCHAR2,
    p_price_adjustment IN NUMBER
)
IS
    v_count NUMBER;
BEGIN
    UPDATE car_models
    SET base_price = base_price + p_price_adjustment
    WHERE brand = p_brand;
    
    v_count := SQL%ROWCOUNT;
    
    DBMS_OUTPUT.PUT_LINE('Updated ' || v_count || ' car models');
    COMMIT;
END;
/

-- Function: Check if order is overdue (no delivery after 30 days)
CREATE OR REPLACE FUNCTION is_order_overdue(
    p_order_id IN NUMBER
) RETURN VARCHAR2
IS
    v_order_date TIMESTAMP;
    v_delivery_date TIMESTAMP;
    v_status VARCHAR2(20);
    v_days_since_order NUMBER;
BEGIN
    SELECT order_date, delivery_date, status
    INTO v_order_date, v_delivery_date, v_status
    FROM car_orders
    WHERE id = p_order_id;
    
    -- If already delivered, not overdue
    IF v_status IN ('DELIVERED', 'PAID') THEN
        RETURN 'NO';
    END IF;
    
    -- Convert TIMESTAMP to DATE for date arithmetic
    v_days_since_order := TRUNC(SYSDATE - CAST(v_order_date AS DATE));
    
    IF v_days_since_order > 30 THEN
        RETURN 'YES';
    ELSE
        RETURN 'NO';
    END IF;
EXCEPTION
    WHEN NO_DATA_FOUND THEN
        RETURN 'UNKNOWN';
END;
/

-- Procedure: Archive old orders (demonstration of complex logic)
CREATE OR REPLACE PROCEDURE archive_old_orders(
    p_days_old IN NUMBER DEFAULT 365
)
IS
    v_cutoff_date TIMESTAMP;
    v_archived_count NUMBER;
BEGIN
    v_cutoff_date := SYSTIMESTAMP - NUMTODSINTERVAL(p_days_old, 'DAY');
    
    -- In a real scenario, this would move data to an archive table
    -- For testing, we'll just update a note in the order
    UPDATE car_orders
    SET customer_note = NVL(customer_note || ' ', '') || '[ARCHIVED]',
        updated_at = CURRENT_TIMESTAMP
    WHERE status = 'PAID'
    AND order_date < v_cutoff_date
    AND (customer_note IS NULL OR customer_note NOT LIKE '%[ARCHIVED]%');
    
    v_archived_count := SQL%ROWCOUNT;
    
    DBMS_OUTPUT.PUT_LINE('Archived ' || v_archived_count || ' orders');
    COMMIT;
END;
/

-- Function: Get price percentile for an order
CREATE OR REPLACE FUNCTION get_order_price_percentile(
    p_order_id IN NUMBER
) RETURN NUMBER
IS
    v_price NUMBER;
    v_percentile NUMBER;
BEGIN
    SELECT total_price INTO v_price
    FROM car_orders
    WHERE id = p_order_id;
    
    SELECT PERCENT_RANK() OVER (ORDER BY total_price) * 100 INTO v_percentile
    FROM car_orders
    WHERE total_price <= v_price
    AND ROWNUM = 1
    ORDER BY total_price DESC;
    
    RETURN ROUND(v_percentile, 2);
EXCEPTION
    WHEN NO_DATA_FOUND THEN
        RETURN NULL;
END;
/

-- Grant execute permissions
GRANT EXECUTE ON calculate_order_discount TO PUBLIC;
GRANT EXECUTE ON get_vendor_order_count TO PUBLIC;
GRANT EXECUTE ON get_avg_price_by_status TO PUBLIC;
GRANT EXECUTE ON is_order_overdue TO PUBLIC;
GRANT EXECUTE ON get_order_price_percentile TO PUBLIC;
GRANT EXECUTE ON update_order_status TO PUBLIC;
GRANT EXECUTE ON update_car_price_batch TO PUBLIC;
GRANT EXECUTE ON archive_old_orders TO PUBLIC;

-- Made with Bob
