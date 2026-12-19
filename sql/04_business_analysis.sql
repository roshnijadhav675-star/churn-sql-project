-- =====================================================================
-- 04_business_analysis.sql
-- 12 business questions answered in SQL (CTEs, window functions, CASE,
-- conditional aggregation, self-contained subqueries).
-- Each block starts with "-- @query <name>" so the pipeline can run it
-- and save the result to outputs/tables/<name>.csv
-- =====================================================================

-- @query q01_overall_churn
-- Q1. What share of customers churn, and how much monthly revenue is that?
SELECT
    COUNT(*)                                                    AS customers,
    SUM(churned)                                                AS churned_customers,
    ROUND(100.0 * AVG(churned), 2)                              AS churn_rate_pct,
    ROUND(SUM(monthly_charges), 2)                              AS total_monthly_revenue,
    ROUND(SUM(CASE WHEN churned = 1 THEN monthly_charges END), 2) AS monthly_revenue_lost,
    ROUND(100.0 * SUM(CASE WHEN churned = 1 THEN monthly_charges END)
                / SUM(monthly_charges), 2)                      AS revenue_lost_pct
FROM customers;

-- @query q02_churn_by_contract
-- Q2. Which contract type loses the most customers?
SELECT
    contract,
    COUNT(*)                          AS customers,
    SUM(churned)                      AS churned_customers,
    ROUND(100.0 * AVG(churned), 2)    AS churn_rate_pct,
    ROUND(AVG(monthly_charges), 2)    AS avg_monthly_charge
FROM customers
GROUP BY contract
ORDER BY churn_rate_pct DESC;

-- @query q03_churn_by_tenure_bucket
-- Q3. When in the customer lifetime does churn happen?
WITH bucketed AS (
    SELECT
        churned,
        CASE
            WHEN tenure_months <= 6  THEN '1. 0-6 months'
            WHEN tenure_months <= 12 THEN '2. 7-12 months'
            WHEN tenure_months <= 24 THEN '3. 13-24 months'
            WHEN tenure_months <= 48 THEN '4. 25-48 months'
            ELSE                          '5. 49+ months'
        END AS tenure_bucket
    FROM customers
)
SELECT
    tenure_bucket,
    COUNT(*)                        AS customers,
    SUM(churned)                    AS churned_customers,
    ROUND(100.0 * AVG(churned), 2)  AS churn_rate_pct
FROM bucketed
GROUP BY tenure_bucket
ORDER BY tenure_bucket;

-- @query q04_churn_by_internet_service
-- Q4. Is a particular internet product driving churn?
SELECT
    internet_service,
    COUNT(*)                          AS customers,
    ROUND(100.0 * AVG(churned), 2)    AS churn_rate_pct,
    ROUND(AVG(monthly_charges), 2)    AS avg_monthly_charge
FROM customers
GROUP BY internet_service
ORDER BY churn_rate_pct DESC;

-- @query q05_churn_by_payment_method
-- Q5. Does the way people pay relate to churn? (also compare with autopay)
SELECT
    payment_method,
    COUNT(*)                          AS customers,
    ROUND(100.0 * AVG(churned), 2)    AS churn_rate_pct,
    CASE WHEN payment_method LIKE '%automatic%' THEN 'autopay' ELSE 'manual' END AS payment_type
FROM customers
GROUP BY payment_method
ORDER BY churn_rate_pct DESC;

-- @query q06_churn_by_number_of_protective_services
-- Q6. Do customers who take "sticky" add-ons (security, backup, protection,
--     tech support) churn less?  Conditional aggregation counts add-ons per customer.
WITH addon_counts AS (
    SELECT
        churned,
        (online_security   = 'Yes') + (online_backup  = 'Yes') +
        (device_protection = 'Yes') + (tech_support   = 'Yes') AS protective_addons
    FROM customers
    WHERE internet_service <> 'No'
)
SELECT
    protective_addons,
    COUNT(*)                          AS customers,
    ROUND(100.0 * AVG(churned), 2)    AS churn_rate_pct
FROM addon_counts
GROUP BY protective_addons
ORDER BY protective_addons;

-- @query q07_senior_and_family_status
-- Q7. Churn by senior status and household (partner / dependents).
SELECT
    CASE senior_citizen WHEN 1 THEN 'Senior' ELSE 'Non-senior' END         AS age_group,
    CASE WHEN has_partner = 1 OR has_dependents = 1 THEN 'Has partner/dependents'
         ELSE 'Single, no dependents' END                                  AS household,
    COUNT(*)                                                               AS customers,
    ROUND(100.0 * AVG(churned), 2)                                         AS churn_rate_pct
FROM customers
GROUP BY age_group, household
ORDER BY churn_rate_pct DESC;

-- @query q08_highest_risk_segments
-- Q8. Which contract x internet x payment-type combinations are worst?
--     CTE builds segments; HAVING filters out tiny segments (n >= 100) so
--     the ranking is not driven by noise.
WITH segments AS (
    SELECT
        contract,
        internet_service,
        CASE WHEN payment_method LIKE '%automatic%' THEN 'autopay' ELSE 'manual' END AS payment_type,
        COUNT(*)       AS customers,
        SUM(churned)   AS churned_customers
    FROM customers
    GROUP BY contract, internet_service, payment_type
    HAVING COUNT(*) >= 100
)
SELECT
    contract, internet_service, payment_type, customers, churned_customers,
    ROUND(100.0 * churned_customers / customers, 2) AS churn_rate_pct
FROM segments
ORDER BY churn_rate_pct DESC
LIMIT 10;

-- @query q09_payment_rank_within_contract
-- Q9. Window function: rank payment methods by churn WITHIN each contract type.
WITH rates AS (
    SELECT
        contract,
        payment_method,
        COUNT(*)                        AS customers,
        ROUND(100.0 * AVG(churned), 2)  AS churn_rate_pct
    FROM customers
    GROUP BY contract, payment_method
)
SELECT
    contract,
    payment_method,
    customers,
    churn_rate_pct,
    RANK() OVER (PARTITION BY contract ORDER BY churn_rate_pct DESC) AS risk_rank_in_contract
FROM rates
ORDER BY contract, risk_rank_in_contract;

-- @query q10_share_of_all_churn_by_tenure_year
-- Q10. Window function: what % of ALL churned customers come from each
--      tenure year, and the cumulative share (running SUM OVER).
WITH churn_by_year AS (
    SELECT
        (tenure_months - 1) / 12 + 1  AS tenure_year,      -- 1..6
        COUNT(*)                      AS churned_customers
    FROM customers
    WHERE churned = 1 AND tenure_months >= 1
    GROUP BY tenure_year
)
SELECT
    tenure_year,
    churned_customers,
    ROUND(100.0 * churned_customers / SUM(churned_customers) OVER (), 2)                        AS pct_of_all_churn,
    ROUND(100.0 * SUM(churned_customers) OVER (ORDER BY tenure_year)
                / SUM(churned_customers) OVER (), 2)                                            AS cumulative_pct
FROM churn_by_year
ORDER BY tenure_year;

-- @query q11_price_premium_of_churners
-- Q11. Hypothesis test: within each internet service, do churners pay MORE than
--      their peers? (AVG OVER PARTITION compares each customer to peers.)
--      Result: no - churners pay slightly LESS than retained customers, so
--      "price too high" is not the story; contract and tenure are.
WITH with_peer_avg AS (
    SELECT
        internet_service,
        churned,
        monthly_charges,
        AVG(monthly_charges) OVER (PARTITION BY internet_service) AS peer_avg_charge
    FROM customers
)
SELECT
    internet_service,
    CASE churned WHEN 1 THEN 'Churned' ELSE 'Retained' END   AS status,
    COUNT(*)                                                 AS customers,
    ROUND(AVG(monthly_charges), 2)                           AS avg_monthly_charge,
    ROUND(AVG(monthly_charges - peer_avg_charge), 2)         AS avg_gap_vs_peers
FROM with_peer_avg
GROUP BY internet_service, churned
ORDER BY internet_service, churned DESC;

-- @query q12_at_risk_high_value_active_customers
-- Q12. ACTION LIST for a retention team: still-active customers who match the
--      highest-risk profile found above (month-to-month, first year, electronic
--      check) AND are high value (pay more than the average customer on the same
--      internet product). Sorted by revenue at stake; revenue_rank is a window RANK.
--      (Price is used to prioritise who to call first - Q11 shows price itself
--      is not what separates churners from stayers.)
WITH active AS (
    SELECT
        customer_id, contract, internet_service, payment_method,
        tenure_months, monthly_charges,
        AVG(monthly_charges) OVER (PARTITION BY internet_service) AS peer_avg_charge
    FROM customers
    WHERE churned = 0
),
risky AS (
    SELECT *
    FROM active
    WHERE contract = 'Month-to-month'
      AND tenure_months <= 12
      AND monthly_charges > peer_avg_charge
      AND payment_method = 'Electronic check'
)
SELECT
    RANK() OVER (ORDER BY monthly_charges DESC)  AS revenue_rank,
    customer_id,
    internet_service,
    tenure_months,
    ROUND(monthly_charges, 2)                    AS monthly_charges
FROM risky
ORDER BY revenue_rank
LIMIT 25;
