"""Step 3 - charts for the SQL business questions (reads outputs/tables/*.csv).

Run from the project root (after build_database.py):  python src/make_charts.py
"""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

import plot_style as ps

ROOT = Path(__file__).resolve().parent.parent
TABLES = ROOT / "outputs" / "tables"
FIGS = ROOT / "outputs" / "figures"


def bar_chart(df, cat, val, title, subtitle, fname, overall, xlabel=None, horizontal=False, size=(6.6, 4.6)):
    fig, ax = plt.subplots(figsize=size)
    labels = df[cat].tolist()
    if horizontal:
        bars = ax.barh(labels[::-1], df[val].tolist()[::-1], height=0.5, color=ps.BLUE)
        n = len(labels)
        if overall is not None:
            ax.axvline(overall, color=ps.INK_2, lw=1.2, ls="--")
            ax.set_ylim(-0.5, n - 0.5 + 0.45)
            ax.text(overall + 0.6, n - 0.5 + 0.2, f"All customers {overall:.1f}%", color=ps.INK_2,
                    fontsize=9, va="center")
        ax.grid(axis="y", visible=False)
        ax.set_xlim(0, max(df[val]) * 1.15)
        ax.set_xlabel("Churn rate (%)")
        for b in bars:
            ax.text(b.get_width() + 0.8, b.get_y() + b.get_height() / 2, f"{b.get_width():.1f}%",
                    va="center", color=ps.INK, fontsize=10)
    else:
        bars = ax.bar(labels, df[val], width=0.55, color=ps.BLUE)
        if overall is not None:
            ax.axhline(overall, color=ps.INK_2, lw=1.2, ls="--")
            ax.text(len(labels) - 0.5, overall + 0.8, f"All customers {overall:.1f}%", color=ps.INK_2,
                    fontsize=9, ha="right")
        ax.grid(axis="x", visible=False)
        ax.set_ylim(0, max(df[val]) * 1.15)
        ax.set_ylabel("Churn rate (%)")
        if xlabel:
            ax.set_xlabel(xlabel)
        for b in bars:
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.8, f"{b.get_height():.1f}%",
                    ha="center", color=ps.INK, fontsize=10)
    ps.titled(ax, title, subtitle)
    ps.save(fig, FIGS / fname)


def main():
    ps.apply_style()
    overall = float(pd.read_csv(TABLES / "q01_overall_churn.csv")["churn_rate_pct"].iloc[0])

    d = pd.read_csv(TABLES / "q02_churn_by_contract.csv")
    bar_chart(d, "contract", "churn_rate_pct",
              "Month-to-month customers churn 15x more than two-year ones",
              "Churn rate by contract type, 7,043 customers", "churn_by_contract.png", overall,
              xlabel="Contract")

    d = pd.read_csv(TABLES / "q03_churn_by_tenure_bucket.csv")
    d["tenure_bucket"] = d["tenure_bucket"].str.replace(r"^\d\. ", "", regex=True)
    bar_chart(d, "tenure_bucket", "churn_rate_pct",
              "Churn falls from 53% for new customers to under 10% after 4 years",
              "Churn rate by months as a customer", "churn_by_tenure.png", overall,
              xlabel="Tenure", size=(8.2, 4.6))

    d = pd.read_csv(TABLES / "q05_churn_by_payment_method.csv")
    bar_chart(d, "payment_method", "churn_rate_pct",
              "Electronic-check payers churn at about 3x the autopay rate",
              "Churn rate by payment method", "churn_by_payment_method.png", overall,
              horizontal=True, size=(7.2, 3.8))

    d = pd.read_csv(TABLES / "q06_churn_by_number_of_protective_services.csv")
    d["protective_addons"] = d["protective_addons"].astype(str)
    bar_chart(d, "protective_addons", "churn_rate_pct",
              "Each protective add-on cuts churn sharply",
              "Churn rate by number of protective add-ons taken (internet customers only)",
              "churn_by_addons.png", None,
              xlabel="Protective add-ons taken (0-4)")

    print("charts written to", FIGS)


if __name__ == "__main__":
    main()
