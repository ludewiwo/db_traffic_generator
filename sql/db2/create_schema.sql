-- DB2 Database Schema Creation Script
-- Car Ordering Domain Schema
-- Note: DROP statements will fail on first run (objects don't exist yet)
-- This is expected and handled by the Python script

-- Drop tables if they exist
DROP TABLE order_timeline@
DROP TABLE car_orders@
DROP TABLE customers@
DROP TABLE car_models@
DROP TABLE car_colors@
DROP TABLE vendors@
DROP TABLE performance_test_data@

-- Drop sequences if they exist
DROP SEQUENCE customers_seq@
DROP SEQUENCE vendors_seq@
DROP SEQUENCE car_models_seq@
DROP SEQUENCE car_colors_seq@
DROP SEQUENCE car_orders_seq@
DROP SEQUENCE order_timeline_seq@
DROP SEQUENCE performance_test_data_seq@

CREATE SEQUENCE customers_seq START WITH 1 INCREMENT BY 1 NO CYCLE NO CACHE@
CREATE SEQUENCE vendors_seq START WITH 1 INCREMENT BY 1 NO CYCLE NO CACHE@
CREATE SEQUENCE car_models_seq START WITH 1 INCREMENT BY 1 NO CYCLE NO CACHE@
CREATE SEQUENCE car_colors_seq START WITH 1 INCREMENT BY 1 NO CYCLE NO CACHE@
CREATE SEQUENCE car_orders_seq START WITH 1 INCREMENT BY 1 NO CYCLE NO CACHE@
CREATE SEQUENCE order_timeline_seq START WITH 1 INCREMENT BY 1 NO CYCLE NO CACHE@

CREATE TABLE customers (
    id BIGINT NOT NULL PRIMARY KEY,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(150) NOT NULL,
    phone_number VARCHAR(40),
    street_address VARCHAR(200),
    city VARCHAR(100),
    country VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)@

CREATE TABLE vendors (
    id BIGINT NOT NULL PRIMARY KEY,
    vendor_name VARCHAR(120) NOT NULL UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)@

CREATE TABLE car_models (
    id BIGINT NOT NULL PRIMARY KEY,
    brand VARCHAR(80) NOT NULL,
    model_name VARCHAR(80) NOT NULL,
    model_year INTEGER NOT NULL,
    base_price DECIMAL(12,2) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)@

CREATE TABLE car_colors (
    id BIGINT NOT NULL PRIMARY KEY,
    color_name VARCHAR(50) NOT NULL UNIQUE
)@

CREATE TABLE car_orders (
    id BIGINT NOT NULL PRIMARY KEY,
    customer_id BIGINT NOT NULL,
    vendor_id BIGINT NOT NULL,
    car_model_id BIGINT NOT NULL,
    color_id BIGINT NOT NULL,
    order_date TIMESTAMP NOT NULL,
    delivery_date TIMESTAMP,
    payment_date TIMESTAMP,
    status VARCHAR(20) NOT NULL,
    total_price DECIMAL(12,2) NOT NULL,
    quantity INTEGER NOT NULL DEFAULT 1,
    customer_note VARCHAR(500),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_car_orders_status CHECK (status IN ('ORDERED', 'DELIVERED', 'PAID')),
    CONSTRAINT fk_orders_customer FOREIGN KEY (customer_id) REFERENCES customers(id),
    CONSTRAINT fk_orders_vendor FOREIGN KEY (vendor_id) REFERENCES vendors(id),
    CONSTRAINT fk_orders_model FOREIGN KEY (car_model_id) REFERENCES car_models(id),
    CONSTRAINT fk_orders_color FOREIGN KEY (color_id) REFERENCES car_colors(id)
)@

CREATE TABLE order_timeline (
    id BIGINT NOT NULL PRIMARY KEY,
    order_id BIGINT NOT NULL,
    event_status VARCHAR(20) NOT NULL,
    event_time TIMESTAMP NOT NULL,
    notes VARCHAR(500),
    CONSTRAINT chk_timeline_status CHECK (event_status IN ('ORDERED', 'DELIVERED', 'PAID')),
    CONSTRAINT fk_timeline_order FOREIGN KEY (order_id) REFERENCES car_orders(id) ON DELETE CASCADE
)@

CREATE INDEX idx_customers_email ON customers(email)@
CREATE INDEX idx_car_models_brand_model ON car_models(brand, model_name)@
CREATE INDEX idx_car_orders_customer ON car_orders(customer_id)@
CREATE INDEX idx_car_orders_vendor ON car_orders(vendor_id)@
CREATE INDEX idx_car_orders_status ON car_orders(status)@
CREATE INDEX idx_car_orders_color ON car_orders(color_id)@
CREATE INDEX idx_order_timeline_order ON order_timeline(order_id)@
CREATE INDEX idx_order_timeline_status_time ON order_timeline(event_status, event_time)@

CREATE OR REPLACE TRIGGER customers_bir
NO CASCADE BEFORE INSERT ON customers
REFERENCING NEW AS n
FOR EACH ROW
MODE DB2SQL
BEGIN ATOMIC
    IF n.id IS NULL THEN
        SET n.id = NEXT VALUE FOR customers_seq;
    END IF;
END@

CREATE OR REPLACE TRIGGER vendors_bir
NO CASCADE BEFORE INSERT ON vendors
REFERENCING NEW AS n
FOR EACH ROW
MODE DB2SQL
BEGIN ATOMIC
    IF n.id IS NULL THEN
        SET n.id = NEXT VALUE FOR vendors_seq;
    END IF;
END@

CREATE OR REPLACE TRIGGER car_models_bir
NO CASCADE BEFORE INSERT ON car_models
REFERENCING NEW AS n
FOR EACH ROW
MODE DB2SQL
BEGIN ATOMIC
    IF n.id IS NULL THEN
        SET n.id = NEXT VALUE FOR car_models_seq;
    END IF;
END@

CREATE OR REPLACE TRIGGER car_colors_bir
NO CASCADE BEFORE INSERT ON car_colors
REFERENCING NEW AS n
FOR EACH ROW
MODE DB2SQL
BEGIN ATOMIC
    IF n.id IS NULL THEN
        SET n.id = NEXT VALUE FOR car_colors_seq;
    END IF;
END@

CREATE OR REPLACE TRIGGER car_orders_bir
NO CASCADE BEFORE INSERT ON car_orders
REFERENCING NEW AS n
FOR EACH ROW
MODE DB2SQL
BEGIN ATOMIC
    IF n.id IS NULL THEN
        SET n.id = NEXT VALUE FOR car_orders_seq;
    END IF;

    IF n.status IN ('DELIVERED', 'PAID') AND n.delivery_date IS NULL THEN
        SET n.delivery_date = CURRENT TIMESTAMP;
    END IF;

    IF n.status = 'PAID' AND n.payment_date IS NULL THEN
        SET n.payment_date = CURRENT TIMESTAMP;
    END IF;
END@

CREATE OR REPLACE TRIGGER order_timeline_bir
NO CASCADE BEFORE INSERT ON order_timeline
REFERENCING NEW AS n
FOR EACH ROW
MODE DB2SQL
BEGIN ATOMIC
    IF n.id IS NULL THEN
        SET n.id = NEXT VALUE FOR order_timeline_seq;
    END IF;
END@

CREATE OR REPLACE TRIGGER customers_bur
NO CASCADE BEFORE UPDATE ON customers
REFERENCING NEW AS n OLD AS o
FOR EACH ROW
MODE DB2SQL
BEGIN ATOMIC
    SET n.updated_at = CURRENT TIMESTAMP;
END@

CREATE OR REPLACE TRIGGER car_orders_bur
NO CASCADE BEFORE UPDATE ON car_orders
REFERENCING NEW AS n OLD AS o
FOR EACH ROW
MODE DB2SQL
BEGIN ATOMIC
    SET n.updated_at = CURRENT TIMESTAMP;

    IF n.status IN ('DELIVERED', 'PAID') AND n.delivery_date IS NULL THEN
        SET n.delivery_date = CURRENT TIMESTAMP;
    END IF;

    IF n.status = 'PAID' AND n.payment_date IS NULL THEN
        SET n.payment_date = CURRENT TIMESTAMP;
    END IF;
END@

-- Performance test data table for stored procedures/functions testing
CREATE TABLE performance_test_data (
    id BIGINT NOT NULL PRIMARY KEY,
    department VARCHAR(50),
    status VARCHAR(20),
    salary DECIMAL(10,2),
    hire_date DATE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)@

CREATE SEQUENCE performance_test_data_seq START WITH 1 INCREMENT BY 1 NO CYCLE NO CACHE@

CREATE OR REPLACE TRIGGER performance_test_data_bir
NO CASCADE BEFORE INSERT ON performance_test_data
REFERENCING NEW AS n
FOR EACH ROW
MODE DB2SQL
BEGIN ATOMIC
    IF n.id IS NULL THEN
        SET n.id = NEXT VALUE FOR performance_test_data_seq;
    END IF;
END@

CREATE OR REPLACE TRIGGER performance_test_data_bur
NO CASCADE BEFORE UPDATE ON performance_test_data
REFERENCING NEW AS n OLD AS o
FOR EACH ROW
MODE DB2SQL
BEGIN ATOMIC
    SET n.updated_at = CURRENT TIMESTAMP;
END@

COMMIT@

-- Made with Bob
