-- PostgreSQL Database Schema Creation Script
-- Car Ordering Domain Schema

DROP TABLE IF EXISTS order_timeline CASCADE;
DROP TABLE IF EXISTS car_orders CASCADE;
DROP TABLE IF EXISTS customers CASCADE;
DROP TABLE IF EXISTS car_models CASCADE;
DROP TABLE IF EXISTS car_colors CASCADE;
DROP TABLE IF EXISTS vendors CASCADE;

DROP SEQUENCE IF EXISTS customers_seq CASCADE;
DROP SEQUENCE IF EXISTS vendors_seq CASCADE;
DROP SEQUENCE IF EXISTS car_models_seq CASCADE;
DROP SEQUENCE IF EXISTS car_colors_seq CASCADE;
DROP SEQUENCE IF EXISTS car_orders_seq CASCADE;
DROP SEQUENCE IF EXISTS order_timeline_seq CASCADE;

CREATE SEQUENCE customers_seq START WITH 1 INCREMENT BY 1 NO CYCLE;
CREATE SEQUENCE vendors_seq START WITH 1 INCREMENT BY 1 NO CYCLE;
CREATE SEQUENCE car_models_seq START WITH 1 INCREMENT BY 1 NO CYCLE;
CREATE SEQUENCE car_colors_seq START WITH 1 INCREMENT BY 1 NO CYCLE;
CREATE SEQUENCE car_orders_seq START WITH 1 INCREMENT BY 1 NO CYCLE;
CREATE SEQUENCE order_timeline_seq START WITH 1 INCREMENT BY 1 NO CYCLE;

CREATE TABLE customers (
    id BIGINT PRIMARY KEY DEFAULT nextval('customers_seq'),
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(150) NOT NULL,
    phone_number VARCHAR(40),
    street_address VARCHAR(200),
    city VARCHAR(100),
    country VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE vendors (
    id BIGINT PRIMARY KEY DEFAULT nextval('vendors_seq'),
    vendor_name VARCHAR(120) NOT NULL UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE car_models (
    id BIGINT PRIMARY KEY DEFAULT nextval('car_models_seq'),
    brand VARCHAR(80) NOT NULL,
    model_name VARCHAR(80) NOT NULL,
    model_year INTEGER NOT NULL,
    base_price NUMERIC(12,2) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE car_colors (
    id BIGINT PRIMARY KEY DEFAULT nextval('car_colors_seq'),
    color_name VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE car_orders (
    id BIGINT PRIMARY KEY DEFAULT nextval('car_orders_seq'),
    customer_id BIGINT NOT NULL REFERENCES customers(id),
    vendor_id BIGINT NOT NULL REFERENCES vendors(id),
    car_model_id BIGINT NOT NULL REFERENCES car_models(id),
    color_id BIGINT NOT NULL REFERENCES car_colors(id),
    order_date TIMESTAMP NOT NULL,
    delivery_date TIMESTAMP,
    payment_date TIMESTAMP,
    status VARCHAR(20) NOT NULL CHECK (status IN ('ORDERED', 'DELIVERED', 'PAID')),
    total_price NUMERIC(12,2) NOT NULL,
    quantity INTEGER NOT NULL DEFAULT 1,
    customer_note VARCHAR(500),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE order_timeline (
    id BIGINT PRIMARY KEY DEFAULT nextval('order_timeline_seq'),
    order_id BIGINT NOT NULL REFERENCES car_orders(id) ON DELETE CASCADE,
    event_status VARCHAR(20) NOT NULL CHECK (event_status IN ('ORDERED', 'DELIVERED', 'PAID')),
    event_time TIMESTAMP NOT NULL,
    notes VARCHAR(500)
);

CREATE INDEX idx_customers_email ON customers(email);
CREATE INDEX idx_car_models_brand_model ON car_models(brand, model_name);
CREATE INDEX idx_car_orders_customer ON car_orders(customer_id);
CREATE INDEX idx_car_orders_vendor ON car_orders(vendor_id);
CREATE INDEX idx_car_orders_status ON car_orders(status);
CREATE INDEX idx_car_orders_color ON car_orders(color_id);
CREATE INDEX idx_order_timeline_order ON order_timeline(order_id);
CREATE INDEX idx_order_timeline_status_time ON order_timeline(event_status, event_time);

CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION sync_order_dates_from_status()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.status IN ('DELIVERED', 'PAID') AND NEW.delivery_date IS NULL THEN
        NEW.delivery_date = CURRENT_TIMESTAMP;
    END IF;

    IF NEW.status = 'PAID' AND NEW.payment_date IS NULL THEN
        NEW.payment_date = CURRENT_TIMESTAMP;
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER update_customers_updated_at
BEFORE UPDATE ON customers
FOR EACH ROW
EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_car_orders_updated_at
BEFORE UPDATE ON car_orders
FOR EACH ROW
EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER sync_car_order_dates
BEFORE INSERT OR UPDATE ON car_orders
FOR EACH ROW
EXECUTE FUNCTION sync_order_dates_from_status();

-- Made with Bob
