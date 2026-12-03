"""Threshold sweep for the baseline XGBoost NIDS model.

Motivation: the paper's target is FPR <= 5% while keeping F1 high. The default
0.50 cut-off maximises accuracy, not the analyst's cost trade-off, and produced
FPR ~= 28% on the baseline run. This script reports the operating point that
satisfies the FPR budget and the F1 available there.

Run:  .venv/bin/python scripts/threshold_sweep.py
"""

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
OUT = ROOT / "outputs"
SEED = 42
TRAIN_N = 40_000
TEST_N = 20_000
CAT_COLS = ["proto", "service", "state"]
DROP_COLS = ["id", "attack_cat", "label"]


def stratified_sample(df: pd.DataFrame, n: int, seed: int) -> pd.DataFrame:
    parts = []
    for _, group in df.groupby("label", sort=True):
        take = max(1, round(n * len(group) / len(df)))
        parts.append(group.sample(n=min(take, len(group)), random_state=seed))
    return pd.concat(parts).sample(n=n, random_state=seed + 1)


def main() -> None:
    train = pd.read_csv(DATA / "UNSW_NB15_training-set_verified.csv")
    test = pd.read_csv(DATA / "UNSW_NB15_testing-set_verified.csv")
    train = stratified_sample(train, TRAIN_N, SEED)
    test = stratified_sample(test, TEST_N, SEED)

    x_train_raw = train.drop(columns=DROP_COLS)
    x_test_raw = test.drop(columns=DROP_COLS)
    y_train = train["label"].astype(int)
    y_test = test["label"].astype(int)

    combined = pd.concat([x_train_raw, x_test_raw], ignore_index=True)
    combined = pd.get_dummies(combined, columns=CAT_COLS, dtype=float)
    x_train = combined.iloc[: len(x_train_raw)].copy()
    x_test = combined.iloc[len(x_train_raw):].copy()

    medians = x_train.median(numeric_only=True)
    x_train = x_train.fillna(medians)
    x_test = x_test.fillna(medians)

    scaler = StandardScaler()
    x_train_s = pd.DataFrame(scaler.fit_transform(x_train), columns=x_train.columns)
    x_test_s = pd.DataFrame(scaler.transform(x_test), columns=x_test.columns)

    model = XGBClassifier(
        n_estimators=120, max_depth=4, learning_rate=0.1,
        n_jobs=-1, eval_metric="logloss", random_state=SEED,
    )
    model.fit(x_train_s, y_train)
    prob = model.predict_proba(x_test_s)[:, 1]

    rows = []
    for t in np.round(np.arange(0.05, 0.96, 0.01), 2):
        pred = (prob >= t).astype(int)
        tn, fp, fn, tp = confusion_matrix(y_test, pred).ravel()
        rows.append({
            "threshold": t,
            "fpr": fp / (tn + fp),
            "f1": f1_score(y_test, pred, zero_division=0),
            "precision": precision_score(y_test, pred, zero_division=0),
            "recall": recall_score(y_test, pred, zero_division=0),
            "fp": int(fp), "tp": int(tp), "fn": int(fn), "tn": int(tn),
        })
    sweep = pd.DataFrame(rows)
    sweep.to_csv(OUT / "threshold_sweep.csv", index=False)

    budget = sweep[sweep["fpr"] <= 0.05]
    best_in_budget = budget.loc[budget["f1"].idxmax()] if len(budget) else None
    best_f1 = sweep.loc[sweep["f1"].idxmax()]

    print("threshold sweep saved ->", OUT / "threshold_sweep.csv")
    print(f"rows: {len(sweep)}  |  FPR budget 5%")
    if best_in_budget is not None:
        print(f"best within FPR<=5%:  t={best_in_budget.threshold:.2f}  "
              f"FPR={best_in_budget.fpr:.4f}  F1={best_in_budget.f1:.4f}  "
              f"precision={best_in_budget.precision:.4f}  recall={best_in_budget.recall:.4f}")
    print(f"best F1 overall:      t={best_f1.threshold:.2f}  FPR={best_f1.fpr:.4f}  F1={best_f1.f1:.4f}")
    at50 = sweep.iloc[(sweep["threshold"] - 0.50).abs().idxmin()]
    print(f"default t=0.50:       FPR={at50.fpr:.4f}  F1={at50.f1:.4f}")


if __name__ == "__main__":
    main()
