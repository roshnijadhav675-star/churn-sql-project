-- =====================================================================
-- 03_data_quality_checks.sql
-- Every check returns the number of PROBLEM rows; the pipeline asserts the
-- expected value. "expected" is in the query name after the pipe.
-- =====================================================================

-- @query dq_row_count_matches_raw | 0
SELECT (SELECT COUNT(*) FROM telco_raw) - (SELECT COUNT(*) FROM customers) AS problem_rows;

-- @query dq_duplicate_customer_ids | 0
SELECT COUNT(*) - COUNT(DISTINCT customer_id) AS problem_rows FROM customers;

-- @query dq_null_total_charges_only_for_new_customers | 0
SELECT COUNT(*) AS problem_rows
FROM customers
WHERE total_charges IS NULL AND tenure_months <> 0;

-- @query dq_total_charges_plausible | 0
-- total billed should be roughly tenure * monthly charge (allow 60% drift for plan changes)
SELECT COUNT(*) AS problem_rows
FROM customers
WHERE tenure_months > 0
  AND total_charges IS NOT NULL
  AND ABS(total_charges - tenure_months * monthly_charges) > 0.6 * tenure_months * monthly_charges + 50;

-- @query dq_internet_addons_consistent | 0
-- customers with no internet must show 'No internet service' for every add-on
SELECT COUNT(*) AS problem_rows
FROM customers
WHERE internet_service = 'No'
  AND (online_security <> 'No internet service' OR online_backup <> 'No internet service'
       OR device_protection <> 'No internet service' OR tech_support <> 'No internet service'
       OR streaming_tv <> 'No internet service' OR streaming_movies <> 'No internet service');
