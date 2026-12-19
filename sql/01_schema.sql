-- =====================================================================
-- 01_schema.sql
-- Raw landing table + typed, constrained clean table.
-- Pattern: raw (everything as text, untouched) -> clean (typed + validated).
-- Database: SQLite 3.25+ (window functions required).
-- =====================================================================

DROP TABLE IF EXISTS customers;
DROP TABLE IF EXISTS customer_features;

-- telco_raw is created by the Python loader (all columns TEXT, exactly as in the CSV).

CREATE TABLE customers (
    customer_id        TEXT PRIMARY KEY,
    gender             TEXT NOT NULL CHECK (gender IN ('Male', 'Female')),
    senior_citizen     INTEGER NOT NULL CHECK (senior_citizen IN (0, 1)),
    has_partner        INTEGER NOT NULL CHECK (has_partner IN (0, 1)),
    has_dependents     INTEGER NOT NULL CHECK (has_dependents IN (0, 1)),
    tenure_months      INTEGER NOT NULL CHECK (tenure_months >= 0),
    phone_service      INTEGER NOT NULL CHECK (phone_service IN (0, 1)),
    multiple_lines     TEXT NOT NULL,
    internet_service   TEXT NOT NULL CHECK (internet_service IN ('DSL', 'Fiber optic', 'No')),
    online_security    TEXT NOT NULL,
    online_backup      TEXT NOT NULL,
    device_protection  TEXT NOT NULL,
    tech_support       TEXT NOT NULL,
    streaming_tv       TEXT NOT NULL,
    streaming_movies   TEXT NOT NULL,
    contract           TEXT NOT NULL CHECK (contract IN ('Month-to-month', 'One year', 'Two year')),
    paperless_billing  INTEGER NOT NULL CHECK (paperless_billing IN (0, 1)),
    payment_method     TEXT NOT NULL,
    monthly_charges    REAL NOT NULL CHECK (monthly_charges >= 0),
    total_charges      REAL,                      -- NULL for brand-new customers (tenure = 0)
    churned            INTEGER NOT NULL CHECK (churned IN (0, 1))
);

CREATE INDEX idx_customers_contract ON customers (contract);
CREATE INDEX idx_customers_tenure   ON customers (tenure_months);
CREATE INDEX idx_customers_churned  ON customers (churned);
