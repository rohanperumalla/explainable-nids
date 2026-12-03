"""Train a small, real baseline on a stratified UNSW-NB15 subsample.

Outputs are intentionally saved to CSV/text so they can be pasted directly into
the Original Work Assessment as evidence of progress.
"""

import time
from pathlib import Path

import numpy as np
import pandas as pd
import shap
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.preprocessing import LabelEncoder, StandardScaler
from xgboost import XGBClassifier

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
OUT = ROOT / "outputs"
SEED = 42
TRAIN_N = 40_000
TEST_N = 20_000
SHAP_N = 200

CAT_COLS = ["proto", "service", "state"]
DROP_COLS = ["id", "attack_cat", "label"]


def stratified_sample(df: pd.DataFrame, n: int, seed: int) -> pd.DataFrame:
    """Approximate a stratified sample without relying on pandas `stratify`."""
    parts = []
    for _, group in df.groupby("label", sort=True):
        take = max(1, round(n * len(group) / len(df)))
        parts.append(group.sample(n=min(take, len(group)), random_state=seed))
    return pd.concat(parts).sample(n=n, random_state=seed + 1)


def metrics(y_true, y_pred, y_prob) -> dict:
    cm = confusion_matrix(y_true, y_pred)
    tn, fp, fn, tp = cm.ravel()
    return {
        "accuracy": accuracy_score(y_true, y_pred),
        "precision": precision_score(y_true, y_pred, zero_division=0),
        "recall": recall_score(y_true, y_pred, zero_division=0),
        "f1": f1_score(y_true, y_pred, zero_division=0),
        "fpr": fp / (tn + fp),
        "roc_auc": roc_auc_score(y_true, y_prob),
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "tp": tp,
    }


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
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
    x_test = combined.iloc[len(x_train_raw) :].copy()

    medians = x_train.median(numeric_only=True)
    x_train = x_train.fillna(medians)
    x_test = x_test.fillna(medians)

    scaler = StandardScaler()
    x_train_s = pd.DataFrame(
        scaler.fit_transform(x_train), columns=x_train.columns, index=x_train.index
    )
    x_test_s = pd.DataFrame(
        scaler.transform(x_test), columns=x_test.columns, index=x_test.index
    )

    models = {
        "Logistic Regression": LogisticRegression(max_iter=1000, random_state=SEED),
        "Random Forest": RandomForestClassifier(
            n_estimators=120, n_jobs=-1, random_state=SEED
        ),
        "XGBoost": XGBClassifier(
            n_estimators=120,
            max_depth=4,
            learning_rate=0.1,
            n_jobs=-1,
            eval_metric="logloss",
            random_state=SEED,
        ),
    }

    results = []
    fitted = {}
    for name, model in models.items():
        start = time.perf_counter()
        model.fit(x_train_s, y_train)
        train_seconds = time.perf_counter() - start
        start = time.perf_counter()
        prob = model.predict_proba(x_test_s)[:, 1]
        infer_seconds = time.perf_counter() - start
        pred = (prob >= 0.5).astype(int)
        row = {"model": name, "train_s": train_seconds, "infer_s": infer_seconds}
        row.update(metrics(y_test, pred, prob))
        results.append(row)
        fitted[name] = model
        pd.DataFrame(
            confusion_matrix(y_test, pred),
            index=["actual_normal", "actual_attack"],
            columns=["pred_normal", "pred_attack"],
        ).to_csv(OUT / f"confusion_{name.lower().replace(' ', '_')}.csv")

    metrics_df = pd.DataFrame(results)
    metrics_df.to_csv(OUT / "model_metrics.csv", index=False)

    best_name = metrics_df.loc[metrics_df["f1"].idxmax(), "model"]
    best_model = fitted[best_name]

    shap_X = x_test_s.iloc[:SHAP_N]
    if best_name == "Logistic Regression":
        explainer = shap.LinearExplainer(best_model, x_train_s)
    else:
        explainer = shap.TreeExplainer(best_model)
    shap_values = np.asarray(explainer.shap_values(shap_X))
    if shap_values.ndim == 3:
        shap_values = shap_values[:, :, 1] if shap_values.shape[-1] == 2 else shap_values.mean(axis=-1)

    mean_abs = np.abs(shap_values).mean(axis=0)
    shap_top = (
        pd.DataFrame({"feature": x_train_s.columns, "mean_abs_shap": mean_abs})
        .sort_values("mean_abs_shap", ascending=False)
        .head(15)
        .reset_index(drop=True)
    )
    shap_top.to_csv(OUT / "shap_top_features.csv", index=False)

    probs = best_model.predict_proba(shap_X)[:, 1]
    explanations = []
    for i in range(min(5, SHAP_N)):
        order = np.argsort(np.abs(shap_values[i]))[::-1][:5]
        for rank, idx in enumerate(order, start=1):
            explanations.append(
                {
                    "flow": i + 1,
                    "rank": rank,
                    "feature": x_train_s.columns[idx],
                    "feature_value": float(shap_X.iloc[i, idx]),
                    "shap_value": float(shap_values[i, idx]),
                    "pred_attack_prob": float(probs[i]),
                    "true_label": int(y_test.iloc[i]),
                }
            )
    pd.DataFrame(explanations).to_csv(OUT / "example_explanations.csv", index=False)

    # Multiclass attack-category check with Random Forest.
    le = LabelEncoder()
    y_train_cat = le.fit_transform(train["attack_cat"].fillna("Normal").astype(str))
    y_test_cat = le.transform(test["attack_cat"].fillna("Normal").astype(str))
    rf_multi = RandomForestClassifier(
        n_estimators=120, n_jobs=-1, random_state=SEED
    )
    start = time.perf_counter()
    rf_multi.fit(x_train_s, y_train_cat)
    multi_train_s = time.perf_counter() - start
    y_pred_cat = rf_multi.predict(x_test_s)
    multi_df = pd.DataFrame(
        {
            "metric": ["accuracy", "macro_f1", "train_s"],
            "value": [
                accuracy_score(y_test_cat, y_pred_cat),
                f1_score(y_test_cat, y_pred_cat, average="macro", zero_division=0),
                multi_train_s,
            ],
        }
    )
    multi_df.to_csv(OUT / "multiclass_metrics.csv", index=False)
    recall_rows = []
    for idx, cls in enumerate(le.classes_):
        mask = y_test_cat == idx
        recall_rows.append(
            {
                "attack_category": cls,
                "support": int(mask.sum()),
                "recall": (
                    float((y_pred_cat[mask] == idx).sum() / mask.sum())
                    if mask.sum()
                    else None
                ),
            }
        )
    pd.DataFrame(recall_rows).to_csv(OUT / "attack_cat_recall.csv", index=False)

    summary = [
        "Baseline run summary",
        "=" * 60,
        f"Training subsample: {len(train):,} stratified rows from verified training split",
        f"Testing subsample:  {len(test):,} stratified rows from verified testing split",
        f"Encoded feature count: {x_train_s.shape[1]}",
        f"Best binary model by F1: {best_name}",
        f"SHAP explanations generated for {SHAP_N} flows",
        "",
        metrics_df.to_string(index=False),
        "",
        "Multiclass:",
        multi_df.to_string(index=False),
    ]
    (OUT / "baseline_run_summary.txt").write_text("\n".join(summary) + "\n")
    print("\n".join(summary))


if __name__ == "__main__":
    main()
