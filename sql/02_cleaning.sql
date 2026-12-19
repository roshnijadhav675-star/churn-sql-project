-- =====================================================================
-- 02_cleaning.sql
-- Transform telco_raw (text) into customers (typed, validated).
-- Data issues found while profiling the raw table:
--   * TotalCharges is stored as text and is blank (' ') for 11 customers.
--     All 11 have tenure = 0 (they just signed up, nothing billed yet),
--     so the correct value is NULL / 0, not a data-entry error.
--   * Yes/No columns are converted to 1/0 flags so they can be summed.
-- =====================================================================

INSERT INTO customers
SELECT
    TRIM(customerID)                                         AS customer_id,
    TRIM(gender)                                             AS gender,
    CAST(SeniorCitizen AS INTEGER)                           AS senior_citizen,
    CASE WHEN TRIM(Partner)    = 'Yes' THEN 1 ELSE 0 END     AS has_partner,
    CASE WHEN TRIM(Dependents) = 'Yes' THEN 1 ELSE 0 END     AS has_dependents,
    CAST(tenure AS INTEGER)                                  AS tenure_months,
    CASE WHEN TRIM(PhoneService) = 'Yes' THEN 1 ELSE 0 END   AS phone_service,
    TRIM(MultipleLines)                                      AS multiple_lines,
    TRIM(InternetService)                                    AS internet_service,
    TRIM(OnlineSecurity)                                     AS online_security,
    TRIM(OnlineBackup)                                       AS online_backup,
    TRIM(DeviceProtection)                                   AS device_protection,
    TRIM(TechSupport)                                        AS tech_support,
    TRIM(StreamingTV)                                        AS streaming_tv,
    TRIM(StreamingMovies)                                    AS streaming_movies,
    TRIM(Contract)                                           AS contract,
    CASE WHEN TRIM(PaperlessBilling) = 'Yes' THEN 1 ELSE 0 END AS paperless_billing,
    TRIM(PaymentMethod)                                      AS payment_method,
    CAST(MonthlyCharges AS REAL)                             AS monthly_charges,
    CAST(NULLIF(TRIM(TotalCharges), '') AS REAL)             AS total_charges,
    CASE WHEN TRIM(Churn) = 'Yes' THEN 1 ELSE 0 END          AS churned
FROM telco_raw;
