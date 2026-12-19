-- =====================================================================
-- 05_feature_engineering.sql
-- Build the model-ready table `customer_features` entirely in SQL.
-- Rules:
--   * No column is derived from the target (churned) -> no data leakage.
--   * customer_id is kept for traceability but is NOT used as a feature.
--   * churned is carried through as the label only.
-- =====================================================================

CREATE TABLE customer_features AS
SELECT
    customer_id,

    -- ---- demographics --------------------------------------------------
    senior_citizen,
    has_partner,
    has_dependents,
    CASE WHEN has_partner = 1 OR has_dependents = 1 THEN 1 ELSE 0 END    AS has_household,

    -- ---- relationship length ---------------------------------------------
    tenure_months,
    CASE
        WHEN tenure_months <= 6  THEN '0-6'
        WHEN tenure_months <= 12 THEN '7-12'
        WHEN tenure_months <= 24 THEN '13-24'
        WHEN tenure_months <= 48 THEN '25-48'
        ELSE '49+'
    END                                                                   AS tenure_bucket,
    CASE WHEN tenure_months <= 12 THEN 1 ELSE 0 END                       AS is_first_year,

    -- ---- money -----------------------------------------------------------
    monthly_charges,
    COALESCE(total_charges, 0)                                            AS total_charges,
    -- average billed per month so far; falls back to current price for new customers
    ROUND(CASE WHEN tenure_months > 0 THEN total_charges / tenure_months
               ELSE monthly_charges END, 2)                               AS avg_monthly_billed,
    -- positive gap = current price is higher than what they have historically paid
    ROUND(monthly_charges -
          CASE WHEN tenure_months > 0 THEN total_charges / tenure_months
               ELSE monthly_charges END, 2)                               AS price_increase_gap,
    -- price relative to the average customer on the same internet product
    ROUND(monthly_charges / AVG(monthly_charges) OVER (PARTITION BY internet_service), 3)
                                                                          AS price_vs_peers_ratio,

    -- ---- products --------------------------------------------------------
    phone_service,
    multiple_lines,
    internet_service,
    CASE WHEN internet_service = 'No' THEN 0 ELSE 1 END                   AS has_internet,
    online_security,
    online_backup,
    device_protection,
    tech_support,
    streaming_tv,
    streaming_movies,
    -- how many of the 6 internet add-ons does the customer actually use?
    (online_security = 'Yes') + (online_backup = 'Yes') + (device_protection = 'Yes') +
    (tech_support = 'Yes')    + (streaming_tv = 'Yes')  + (streaming_movies = 'Yes')
                                                                          AS total_addons,
    -- "sticky" protective services only
    (online_security = 'Yes') + (online_backup = 'Yes') +
    (device_protection = 'Yes') + (tech_support = 'Yes')                  AS protective_addons,

    -- ---- contract & billing ----------------------------------------------
    contract,
    CASE WHEN contract = 'Month-to-month' THEN 1 ELSE 0 END               AS is_month_to_month,
    paperless_billing,
    payment_method,
    CASE WHEN payment_method LIKE '%automatic%' THEN 1 ELSE 0 END         AS is_autopay,

    -- ---- label -------------------------------------------------------------
    churned
FROM customers;

CREATE UNIQUE INDEX idx_features_customer ON customer_features (customer_id);
