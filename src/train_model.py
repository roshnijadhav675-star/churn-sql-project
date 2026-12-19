"""Step 2 - train and evaluate churn models on the feature table built in SQL.

Method (kept deliberately simple and leak-free):
  * features come from the SQL table `customer_features` (none derived from the label)
  * stratified 80/20 train/test split; the test set is touched once, at the end
  * models compared by 5-fold CV ROC-AUC on the TRAIN set only
  * decision threshold is picked from out-of-fold train predictions, not from test
  * a dummy baseline shows what "no skill" looks like

Run from the project root (after build_database.py):  python src/train_model.py
"""
import json
import sqlite3
from pathlib import Path

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, confusion_matrix, f1_score,
                             precision_recall_curve, precision_score, recall_score,
                             roc_auc_score, roc_curve)
from sklearn.model_selection import StratifiedKFold, cross_val_predict, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

import plot_style as ps

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "churn.db"
OUT = ROOT / "outputs"
TABLES = OUT / "tables"
FIGS = OUT / "figures"
MODELS = ROOT / "models"
SEED = 42

NUMERIC = [
    "tenure_months", "monthly_charges", "total_charges", "avg_monthly_billed",
    "price_increase_gap", "price_vs_peers_ratio", "total_addons", "protective_addons",
    "senior_citizen", "has_partner", "has_dependents", "has_household", "is_first_year",
    "phone_service", "has_internet", "paperless_billing", "is_month_to_month", "is_autopay",
]
CATEGORICAL = [
    "multiple_lines", "internet_service", "online_security", "online_backup",
    "device_protection", "tech_support", "streaming_tv", "streaming_movies",
    "contract", "payment_method", "tenure_bucket",
]


def preprocessor():
    return ColumnTransformer([
        ("num", StandardScaler(), NUMERIC),
        ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAL),
    ])


def build_models():
    return {
        "Baseline (no skill)": DummyClassifier(strategy="prior"),
        "Logistic Regression": LogisticRegression(max_iter=3000, class_weight="balanced", C=0.5),
        "Random Forest": RandomForestClassifier(
            n_estimators=400, min_samples_leaf=5, class_weight="balanced_subsample",
            n_jobs=-1, random_state=SEED),
        "Gradient Boosting": HistGradientBoostingClassifier(
            learning_rate=0.05, max_iter=250, max_depth=3, l2_regularization=1.0,
            random_state=SEED),
    }


def pipe(model):
    return Pipeline([("prep", preprocessor()), ("model", model)])


def main():
    ps.apply_style()
    for d in (TABLES, FIGS, MODELS):
        d.mkdir(parents=True, exist_ok=True)

    # ---- load SQL-built features -------------------------------------------
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("SELECT * FROM customer_features", conn)
    conn.close()
    X, y = df[NUMERIC + CATEGORICAL], df["churned"]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=SEED)
    print(f"train {len(X_train):,} rows | test {len(X_test):,} rows | "
          f"churn rate train {y_train.mean():.1%} / test {y_test.mean():.1%}")

    # ---- compare models ------------------------------------------------------
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    rows, fitted, test_proba = [], {}, {}
    for name, model in build_models().items():
        p = pipe(model)
        scores = cross_val_score(p, X_train, y_train, cv=cv, scoring="roc_auc", n_jobs=1)
        p.fit(X_train, y_train)
        proba = p.predict_proba(X_test)[:, 1]
        fitted[name], test_proba[name] = p, proba
        rows.append({
            "model": name,
            "cv_roc_auc_mean": round(scores.mean(), 4),
            "cv_roc_auc_std": round(scores.std(), 4),
            "test_roc_auc": round(roc_auc_score(y_test, proba), 4),
            "test_pr_auc": round(average_precision_score(y_test, proba), 4),
        })
        print(f"  {name:22s} CV AUC {scores.mean():.3f} +/- {scores.std():.3f} | "
              f"test AUC {rows[-1]['test_roc_auc']:.3f}")
    comparison = pd.DataFrame(rows)
    comparison.to_csv(TABLES / "model_comparison.csv", index=False)

    # best model chosen by CV on train only (never by test score)
    real = comparison[comparison["model"] != "Baseline (no skill)"]
    best_name = real.sort_values("cv_roc_auc_mean", ascending=False).iloc[0]["model"]
    best = fitted[best_name]
    proba = test_proba[best_name]
    print(f"\nbest by CV: {best_name}")

    # ---- decision threshold from out-of-fold TRAIN predictions ----------------
    oof = cross_val_predict(clone(pipe(build_models()[best_name])), X_train, y_train,
                            cv=cv, method="predict_proba")[:, 1]
    prec, rec, thr = precision_recall_curve(y_train, oof)
    f1s = 2 * prec[:-1] * rec[:-1] / np.clip(prec[:-1] + rec[:-1], 1e-9, None)
    threshold = float(thr[np.argmax(f1s)])

    pred = (proba >= threshold).astype(int)
    pred_default = (proba >= 0.5).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_test, pred).ravel()
    metrics = {
        "best_model": best_name,
        "threshold_from_train_oof_f1": round(threshold, 3),
        "test_roc_auc": round(roc_auc_score(y_test, proba), 4),
        "test_pr_auc": round(average_precision_score(y_test, proba), 4),
        "at_tuned_threshold": {
            "precision": round(precision_score(y_test, pred), 4),
            "recall": round(recall_score(y_test, pred), 4),
            "f1": round(f1_score(y_test, pred), 4),
            "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp),
        },
        "at_default_0.5": {
            "precision": round(precision_score(y_test, pred_default), 4),
            "recall": round(recall_score(y_test, pred_default), 4),
            "f1": round(f1_score(y_test, pred_default), 4),
        },
        "train_rows": int(len(X_train)), "test_rows": int(len(X_test)),
        "test_churn_rate": round(float(y_test.mean()), 4),
    }

    # ---- business view: lift by risk decile ----------------------------------
    order = np.argsort(-proba)
    y_sorted = y_test.to_numpy()[order]
    n = len(y_sorted)
    decile = pd.qcut(np.arange(n), 10, labels=False) + 1
    lift = (pd.DataFrame({"risk_decile": decile, "churned": y_sorted})
            .groupby("risk_decile")
            .agg(customers=("churned", "size"), churners=("churned", "sum"))
            .reset_index())
    lift["churn_rate_pct"] = (100 * lift["churners"] / lift["customers"]).round(1)
    lift["lift_vs_average"] = (lift["churn_rate_pct"] / (100 * y_test.mean())).round(2)
    lift["cumulative_capture_pct"] = (100 * lift["churners"].cumsum() / lift["churners"].sum()).round(1)
    lift.to_csv(TABLES / "model_lift_by_decile.csv", index=False)
    top20 = float(lift.loc[lift["risk_decile"] <= 2, "churners"].sum() / lift["churners"].sum())
    metrics["top_20pct_risk_captures_pct_of_churners"] = round(100 * top20, 1)

    # ---- permutation importance on the held-out test set ----------------------
    imp = permutation_importance(best, X_test, y_test, scoring="roc_auc",
                                 n_repeats=10, random_state=SEED, n_jobs=1)
    importance = (pd.DataFrame({"feature": X_test.columns,
                                "auc_drop": imp.importances_mean,
                                "std": imp.importances_std})
                  .sort_values("auc_drop", ascending=False))
    importance.to_csv(TABLES / "feature_importance.csv", index=False)

    # ---- save artefacts --------------------------------------------------------
    joblib.dump({"pipeline": best, "threshold": threshold,
                 "numeric": NUMERIC, "categorical": CATEGORICAL}, MODELS / "churn_model.joblib")
    pd.DataFrame({"customer_id": df.loc[X_test.index, "customer_id"].values,
                  "churn_probability": proba.round(4),
                  "predicted_churn": pred, "actual_churn": y_test.values}) \
        .sort_values("churn_probability", ascending=False) \
        .to_csv(TABLES / "test_set_predictions.csv", index=False)
    (OUT / "metrics.json").write_text(json.dumps(metrics, indent=2))

    # ---- charts -----------------------------------------------------------------
    # 1. ROC curves
    fig, ax = plt.subplots(figsize=(6.4, 5.2))
    ax.plot([0, 1], [0, 1], color=ps.AXIS, lw=1.2, ls="--", label="Baseline (AUC 0.50)")
    for color, name in zip(ps.SERIES, ["Logistic Regression", "Random Forest", "Gradient Boosting"]):
        fpr, tpr, _ = roc_curve(y_test, test_proba[name])
        auc = roc_auc_score(y_test, test_proba[name])
        ax.plot(fpr, tpr, color=color, label=f"{name} (AUC {auc:.3f})")
    ax.set_xlabel("False positive rate")
    ax.set_ylabel("True positive rate")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1.01)
    ax.legend(loc="lower right", frameon=False, labelcolor=ps.INK_2)
    ps.titled(ax, "Three models separate churners about equally well",
              "ROC curves on the held-out test set (1,409 customers)")
    ps.save(fig, FIGS / "roc_curves.png")

    # 2. cumulative gains
    fig, ax = plt.subplots(figsize=(6.4, 5.2))
    x = np.arange(1, n + 1) / n * 100
    gain = np.cumsum(y_sorted) / y_sorted.sum() * 100
    ax.plot([0, 100], [0, 100], color=ps.AXIS, lw=1.2, ls="--")
    ax.plot(np.r_[0, x], np.r_[0, gain], color=ps.BLUE)
    i20 = int(0.2 * n) - 1
    ax.scatter([x[i20]], [gain[i20]], s=50, color=ps.BLUE, zorder=3, edgecolor=ps.SURFACE, linewidth=2)
    ax.annotate(f"Top 20% of customers by risk\ncontain {gain[i20]:.0f}% of churners",
                (x[i20], gain[i20]), xytext=(34, 40), color=ps.INK, fontsize=10,
                arrowprops=dict(arrowstyle="-", color=ps.INK_2, lw=0.8))
    ax.text(62, 52, "Random targeting", color=ps.INK_2, fontsize=9, rotation=36)
    ax.set_xlabel("% of customers contacted (highest predicted risk first)")
    ax.set_ylabel("% of all churners reached")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 101)
    ps.titled(ax, "Calling the riskiest fifth reaches half of all churners",
              f"Cumulative gains, {best_name}, test set")
    ps.save(fig, FIGS / "cumulative_gains.png")

    # 3. permutation importance
    top = importance.head(12).iloc[::-1]
    fig, ax = plt.subplots(figsize=(7, 5))
    ax.barh(top["feature"], top["auc_drop"], xerr=top["std"], height=0.55, color=ps.BLUE,
            error_kw=dict(ecolor=ps.INK_2, lw=1, capsize=2))
    ax.set_xlabel("Drop in test ROC-AUC when the feature is shuffled")
    ax.grid(axis="y", visible=False)
    ps.titled(ax, "Tenure, price versus peers and contract type matter most",
              f"Permutation importance, {best_name} (top 12 of {len(NUMERIC) + len(CATEGORICAL)} features)")
    ps.save(fig, FIGS / "feature_importance.png")

    # 4. confusion matrix at the tuned threshold
    cm = np.array([[tn, fp], [fn, tp]])
    from matplotlib.colors import LinearSegmentedColormap
    cmap = LinearSegmentedColormap.from_list("blue1", [ps.BLUE_LIGHT, ps.BLUE_DARK])
    fig, ax = plt.subplots(figsize=(5.2, 4.6))
    ax.imshow(cm, cmap=cmap)
    ax.grid(False)
    for (i, j), v in np.ndenumerate(cm):
        ax.text(j, i, f"{v:,}", ha="center", va="center", fontsize=16, fontweight="bold",
                color="#ffffff" if v > cm.max() * 0.45 else ps.INK)
    ax.set_xticks([0, 1], ["Predicted: stay", "Predicted: churn"])
    ax.set_yticks([0, 1], ["Actually stayed", "Actually churned"])
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ps.titled(ax, f"Catches {tp} of {tp + fn} churners",
              f"Confusion matrix, threshold {threshold:.2f} (picked on training data)")
    ps.save(fig, FIGS / "confusion_matrix.png")

    # ---- summary --------------------------------------------------------------
    print("\n" + comparison.to_string(index=False))
    print("\n" + json.dumps(metrics, indent=2))
    print("\nlift by decile:\n" + lift.to_string(index=False))
    print("\ntop features:\n" + importance.head(10).to_string(index=False))


if __name__ == "__main__":
    main()
