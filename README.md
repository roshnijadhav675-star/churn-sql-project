# Telecom Customer Churn: SQL Analysis + Machine Learning

An end-to-end data science project: **raw CSV → SQL database → data-quality checks → 12 business questions in SQL → feature engineering in SQL → churn prediction model → retention recommendations.**

SQL does the heavy lifting (cleaning, analysis and feature engineering). Python is used for loading, modelling and charts, which mirrors how analytics teams actually work.

**Author:** Roshni Balasaheb Jadhav · [GitHub](https://github.com/roshnijadhav675-star)

---

## The business problem

A telecom company loses customers every month. Which customers leave, when do they leave, and can we predict who is about to leave early enough for the retention team to act?

**Data:** the public IBM *Telco Customer Churn* sample dataset (7,043 customers, 21 columns: demographics, services, contract, billing, and whether the customer churned). Source: <https://github.com/IBM/telco-customer-churn-on-icp4d>

## Key findings

| | Finding | Evidence |
|---|---|---|
| 1 | **26.5% of customers churned**, taking **30.5% of monthly revenue** with them ($139k of $456k) | SQL Q1 |
| 2 | **Contract type is the strongest lever:** month-to-month churn is 42.7% vs 2.8% on two-year contracts (15x) | SQL Q2 |
| 3 | **Early life is the danger zone:** 52.9% churn for customers with 0-6 months tenure vs 9.5% after 4+ years; the first year alone accounts for 55% of all churn | SQL Q3, Q10 |
| 4 | **Worst segment:** month-to-month + fiber optic + manual payment: 1,508 customers, **59% churn** | SQL Q8 |
| 5 | **Electronic-check payers churn at 45%** vs 15-17% for autopay customers | SQL Q5, Q9 |
| 6 | **Protective add-ons are associated with loyalty:** churn drops from 57% (no add-ons) to 5% (all four) | SQL Q6 |
| 7 | **Price is not what separates churners from stayers:** within each internet product, churners pay slightly *less* than retained customers | SQL Q11 |

![Churn by contract](outputs/figures/churn_by_contract.png)
![Churn by tenure](outputs/figures/churn_by_tenure.png)

## Model results

Logistic Regression, Random Forest and Gradient Boosting were compared with 5-fold cross-validation **on the training set only**; the test set was used once at the end.

| Model | CV ROC-AUC | Test ROC-AUC | Test PR-AUC |
|---|---|---|---|
| Baseline (no skill) | 0.500 | 0.500 | 0.265 |
| **Logistic Regression** | **0.850 ± 0.003** | **0.840** | **0.652** |
| Random Forest | 0.847 ± 0.004 | 0.833 | 0.639 |
| Gradient Boosting | 0.846 ± 0.006 | 0.841 | 0.641 |

The three models perform almost identically (differences are within noise), so I chose the **simplest and most explainable one, Logistic Regression**, selected by CV score rather than test score.

At the decision threshold chosen from out-of-fold *training* predictions (0.54), the model on the 1,409 held-out customers gives **precision 0.52 and recall 0.78**: it finds 293 of 374 churners, at the cost of 271 false alarms.

**Business view:** ranking customers by predicted risk, the **top 20% contain 51% of all churners**, and the single riskiest decile churns at **77%** (2.9x the average).

![Cumulative gains](outputs/figures/cumulative_gains.png)

| ROC curves | Feature importance |
|---|---|
| ![ROC](outputs/figures/roc_curves.png) | ![Importance](outputs/figures/feature_importance.png) |

## Recommendations (what the business would do)

1. **Convert month-to-month customers to annual contracts**, especially in the first year (discount or free add-on for committing).
2. **Move manual payers to autopay.** Electronic-check customers churn about 3x as often.
3. **Bundle protective add-ons** (security, backup, device protection, tech support) for new customers; each additional add-on is associated with far lower churn.
4. **Run a 90-day onboarding programme** for new fiber customers, the highest-risk group.
5. **Use the model's top-risk 20% as the call list**; SQL query `q12` already produces a prioritised list of high-value, high-risk active customers.

## Project structure

```
churn-sql-project/
├── data/raw/telco.csv            # original dataset (untouched)
├── sql/
│   ├── 01_schema.sql             # typed tables with constraints
│   ├── 02_cleaning.sql           # raw text -> typed, validated table
│   ├── 03_data_quality_checks.sql# 5 automated checks (pipeline stops on failure)
│   ├── 04_business_analysis.sql  # 12 business questions
│   └── 05_feature_engineering.sql# model-ready feature table
├── src/
│   ├── build_database.py         # loads CSV, runs all SQL, saves result tables
│   ├── make_charts.py            # charts for the SQL findings
│   ├── train_model.py            # trains / evaluates models, saves charts + model
│   └── plot_style.py             # shared chart style
├── notebooks/churn_analysis.ipynb# narrative walkthrough with outputs
├── outputs/{tables,figures}/     # every query result and chart
├── models/churn_model.joblib     # trained pipeline + decision threshold
└── run_all.sh
```

## How to run

```bash
pip install -r requirements.txt
bash run_all.sh        # or run the three scripts in src/ in order
```

No database server is needed: the project uses **SQLite** (a single file, `data/churn.db`, created by the script). SQLite 3.25+ is required for window functions (any recent Python includes it).

## SQL techniques demonstrated

- **Schema design:** typed columns, `PRIMARY KEY`, `CHECK` constraints, indexes
- **Cleaning:** `TRIM`, `NULLIF`, `CAST`, `CASE` (e.g. blank `TotalCharges` for the 11 brand-new customers becomes `NULL`)
- **Automated data-quality checks** that stop the pipeline when violated
- **CTEs**, multi-step logic, `HAVING` to ignore tiny segments
- **Window functions:** `RANK() OVER (PARTITION BY ...)`, running `SUM() OVER (ORDER BY ...)`, share-of-total with `SUM() OVER ()`, peer comparison with `AVG() OVER (PARTITION BY ...)`
- **Conditional aggregation** and boolean arithmetic to count add-ons
- **Feature engineering in SQL:** tenure buckets, average billed per month, price relative to peers on the same product, add-on counts, autopay flag

## Modelling approach (and why it is trustworthy)

- **No data leakage:** no feature is derived from the churn label; `customer_id` is excluded; preprocessing is inside a scikit-learn `Pipeline`, so scaling and encoding are fit on training folds only.
- **Stratified** 80/20 split to keep the 26.5% churn rate in both sets.
- **Model chosen by cross-validation**, not by peeking at the test set; the threshold is also picked on training data.
- **Baseline model** included to show what "no skill" scores.
- **Class imbalance** handled with class weights / PR-AUC reporting rather than accuracy alone.

## Limitations (honest caveats)

- The data is a **single snapshot of a sample dataset**, not a live business. I could not test whether the model holds up over time.
- Findings are **associations, not causes.** For example, customers with more add-ons churn less, but that does not prove that giving someone an add-on will keep them; engaged customers may simply choose more services.
- Permutation importance understates features that are correlated with each other (e.g. `contract` and `is_month_to_month` share credit).
- The threshold maximises F1 for illustration. A real team would choose it from the cost of a retention offer versus the value of a saved customer.
- Test-set metrics come from 1,409 customers, so expect roughly ±0.02 uncertainty on AUC.

## Next steps

- Calibrate probabilities and choose the threshold from an explicit cost/benefit model
- Add survival analysis (time-to-churn) using the tenure data
- Wrap the scoring function in a small API or Streamlit app
- Re-run the SQL layer on PostgreSQL to show portability
