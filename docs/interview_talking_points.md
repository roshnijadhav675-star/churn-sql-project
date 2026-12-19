# Interview talking points

Short answers you can give about this project. Every number comes from the project outputs.

**30-second pitch**
"I analysed 7,043 telecom customers. I cleaned and analysed the data in SQL, answered 12 business questions with CTEs and window functions, engineered the model features in SQL, and trained a churn model with ROC-AUC 0.84. The key finding is that month-to-month, electronic-check, fiber customers in their first year churn at around 59%, and the top 20% of customers ranked by predicted risk contain about half of all churners."

**Why SQLite / why SQL for features?**
It keeps the logic in one reproducible place, and in a company the data usually sits in a warehouse, so the same queries would run on PostgreSQL or BigQuery with minor syntax changes.

**What data-quality problem did you find?**
`TotalCharges` was text with blanks for 11 customers. All 11 had tenure 0, so they were new customers with nothing billed yet; I converted blanks to NULL instead of dropping rows or inventing a value. I also added automated checks that stop the pipeline if row counts, duplicates or logical rules are violated.

**How did you avoid data leakage?**
No feature is built from the churn label, `customer_id` is excluded, preprocessing lives inside a scikit-learn Pipeline so it is fit on training folds only, and the test set was used once. The model and the decision threshold were both chosen using training data only.

**Why Logistic Regression instead of a fancier model?**
Random Forest and Gradient Boosting scored the same within noise (CV AUC 0.846-0.850), so I picked the simplest, most explainable model. In a retention setting, being able to explain why a customer is flagged matters.

**Why not report accuracy?**
Only 26.5% of customers churn, so a model that predicts "nobody churns" gets 73.5% accuracy and is useless. I used ROC-AUC, PR-AUC (baseline 0.265), precision and recall, and a lift/gains view.

**What does precision 0.52 / recall 0.78 mean?**
Out of 374 real churners in the test set, the model flags 293 (recall 78%). About half of the customers it flags actually churn (precision 52%), so there are 271 false alarms. Whether that is acceptable depends on the cost of a retention offer versus the value of a saved customer.

**What surprised you?**
I expected churners to pay more than their peers. The SQL showed the opposite: within each internet product they pay slightly less, so price is not the driver. Contract type and tenure matter far more.

**What are the limitations?**
One snapshot of a sample dataset; the findings are associations rather than causes; the threshold maximises F1 rather than business profit; and there is no time dimension, so I could not test how the model holds up over time.

**What would you do next?**
Choose the threshold from an explicit cost/benefit model, calibrate the probabilities, add survival analysis for time-to-churn, and deploy the scoring as a small Streamlit app.
