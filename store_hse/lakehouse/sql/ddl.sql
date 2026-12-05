CREATE SCHEMA IF NOT EXISTS iceberg.marts;

CREATE TABLE IF NOT EXISTS iceberg.marts.fct_orders (
    order_id INTEGER,
    customer_id INTEGER,
    order_date DATE,
    ordered_at TIMESTAMP(6),
    order_status VARCHAR,
    order_amount DECIMAL(12, 2),
    paid_amount DECIMAL(12, 2),
    refunded_amount DECIMAL(12, 2),
    net_paid_amount DECIMAL(12, 2),
    successful_payments_count BIGINT,
    first_paid_at TIMESTAMP(6),
    is_confirmed BOOLEAN,
    items_count BIGINT
)
WITH (partitioning = ARRAY['order_date']);

CREATE TABLE IF NOT EXISTS iceberg.marts.fct_order_items (
    order_item_id VARCHAR,
    order_id INTEGER,
    product_id INTEGER,
    customer_id INTEGER,
    order_date DATE,
    quantity INTEGER,
    unit_price DECIMAL(12, 2),
    discount_amount DECIMAL(12, 2),
    line_amount DECIMAL(24, 2),
    is_confirmed BOOLEAN
)
WITH (partitioning = ARRAY['order_date']);

CREATE TABLE IF NOT EXISTS iceberg.marts.dim_customers (
    customer_id INTEGER,
    registered_at TIMESTAMP(6),
    city VARCHAR,
    acquisition_channel VARCHAR,
    first_confirmed_order_id INTEGER,
    first_confirmed_at TIMESTAMP(6),
    confirmed_orders_count BIGINT,
    confirmed_revenue DECIMAL(18, 2),
    is_buyer BOOLEAN
);

CREATE TABLE IF NOT EXISTS iceberg.marts.dim_products (
    product_id INTEGER,
    product_name VARCHAR,
    brand VARCHAR,
    category_name VARCHAR,
    parent_category_name VARCHAR,
    root_category_name VARCHAR
);

CREATE TABLE IF NOT EXISTS iceberg.marts.dim_dates (
    order_date DATE,
    year BIGINT,
    quarter BIGINT,
    month BIGINT,
    day_of_week BIGINT,
    is_weekend BOOLEAN
);
