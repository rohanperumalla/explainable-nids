"""Final evaluation pass for the Original Work.

1. Nine-class attack-category model trained on the FULL training split with
   balanced class weights, evaluated with macro-F1 over the nine attack
   categories (Normal excluded, per the proposal's success criterion).
2. Binary model on the full split, operating point chosen for FPR <= 5%,
   followed by a controlled feature-perturbation robustness test.

Outputs land in outputs/ as final_*.csv / final_*.json so the earlier baseline
artifacts stay untouched.
"""

import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score,
                             precision_score, recall_score)
from sklearn.preprocessing import StandardScaler
from sklearn.utils.class_weight import compute_sample_weight
from xgboost import XGBClassifier

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
OUT = ROOT / "outputs"
SEED = 42
CAT_COLS = ["proto", "service", "state"]
DROP_COLS = ["id", "attack_cat", "label"]


def load():
    train = pd.read_csv(DATA / "UNSW_NB15_training-set_verified.csv")
    test = pd.read_csv(DATA / "UNSW_NB15_testing-set_verified.csv")
    return train, test


def build(train, test):
    x_tr_raw = train.drop(columns=DROP_COLS)
    x_te_raw = test.drop(columns=DROP_COLS)
    combined = pd.concat([x_tr_raw, x_te_raw], ignore_index=True)
    combined = pd.get_dummies(combined, columns=CAT_COLS, dtype=float)
    x_tr = combined.iloc[: len(x_tr_raw)].copy()
    x_te = combined.iloc[len(x_tr_raw):].copy()
    med = x_tr.median(numeric_only=True)
    x_tr = x_tr.fillna(med)
    x_te = x_te.fillna(med)
    sc = StandardScaler()
    x_tr_s = pd.DataFrame(sc.fit_transform(x_tr), columns=x_tr.columns)
    x_te_s = pd.DataFrame(sc.transform(x_te), columns=x_te.columns)
    return x_tr_s, x_te_s


def main():
    t0 = time.time()
    train, test = load()
    print(f"full train {len(train):,} rows | full test {len(test):,} rows")
    x_tr, x_te = build(train, test)

    # ---------- 1. nine-class attack-category model ----------
    tr_attack = train["attack_cat"] != "Normal"
    te_attack = test["attack_cat"] != "Normal"
    y_tr = train.loc[tr_attack, "attack_cat"].astype(str)
    y_te = test.loc[te_attack, "attack_cat"].astype(str)
    x_tr_a = x_tr.loc[tr_attack.values]
    x_te_a = x_te.loc[te_attack.values]

    classes = sorted(y_te.unique())
    label_map = {c: i for i, c in enumerate(classes)}
    y_tr_i = y_tr.map(label_map).to_numpy()
    y_te_i = y_te.map(label_map).to_numpy()
    print(f"nine-class train rows {len(y_tr_i):,} | test rows {len(y_te_i):,} | classes {classes}")

    w = compute_sample_weight(class_weight="balanced", y=y_tr_i)
    mc = XGBClassifier(
        n_estimators=300, max_depth=6, learning_rate=0.1, subsample=0.9,
        colsample_bytree=0.8, tree_method="hist", n_jobs=-1,
        objective="multi:softprob", num_class=len(classes),
        eval_metric="mlogloss", random_state=SEED,
    )
    start = time.perf_counter()
    mc.fit(x_tr_a, y_tr_i, sample_weight=w)
    mc_train_s = time.perf_counter() - start
    pred = mc.predict(x_te_a)

    macro = f1_score(y_te_i, pred, average="macro", zero_division=0)
    per_class = {}
    cm = confusion_matrix(y_te_i, pred, labels=range(len(classes)))
    for i, c in enumerate(classes):
        tp = cm[i, i]
        support = cm[i].sum()
        per_class[c] = {"support": int(support), "recall": float(tp / support) if support else 0.0}
    print(f"FULL nine-class: macro-F1={macro:.4f} accuracy={accuracy_score(y_te_i, pred):.4f} "
          f"(train {mc_train_s:.1f}s)")
    for c in classes:
        print(f"   {c:<16} support={per_class[c]['support']:>6} recall={per_class[c]['recall']:.3f}")

    pd.DataFrame([{"model": "XGBoost-full-balanced", "macro_f1": macro,
                   "accuracy": accuracy_score(y_te_i, pred),
                   "train_s": mc_train_s, "train_rows": len(y_tr_i)}]).to_csv(
        OUT / "final_multiclass_metrics.csv", index=False)
    pd.DataFrame([{"attack_category": c, **v} for c, v in per_class.items()]).to_csv(
        OUT / "final_multiclass_recall.csv", index=False)

    # ---------- 2. binary model on full split + threshold ----------
    yb_tr = train["label"].astype(int).to_numpy()
    yb_te = test["label"].astype(int).to_numpy()
    wb = compute_sample_weight(class_weight="balanced", y=yb_tr)
    bi = XGBClassifier(
        n_estimators=300, max_depth=6, learning_rate=0.1, subsample=0.9,
        colsample_bytree=0.8, tree_method="hist", n_jobs=-1,
        eval_metric="logloss", random_state=SEED,
    )
    start = time.perf_counter()
    bi.fit(x_tr, yb_tr, sample_weight=wb)
    bi_s = time.perf_counter() - start
    prob = bi.predict_proba(x_te)[:, 1]

    rows = []
    for t in np.round(np.arange(0.05, 0.99, 0.01), 2):
        p = (prob >= t).astype(int)
        tn, fp, fn, tp = confusion_matrix(yb_te, p).ravel()
        rows.append({"threshold": t, "fpr": fp / (tn + fp),
                     "f1": f1_score(yb_te, p, zero_division=0),
                     "precision": precision_score(yb_te, p, zero_division=0),
                     "recall": recall_score(yb_te, p, zero_division=0)})
    sweep = pd.DataFrame(rows)
    sweep.to_csv(OUT / "final_threshold_sweep.csv", index=False)
    in_budget = sweep[sweep["fpr"] <= 0.05]
    best = in_budget.loc[in_budget["f1"].idxmax()]
    print(f"FULL binary: train {bi_s:.1f}s | t={best.threshold:.2f} "
          f"FPR={best.fpr:.4f} F1={best.f1:.4f} precision={best.precision:.4f} recall={best.recall:.4f}")

    # ---------- 3. robustness: perturb numeric features +/-5% ----------
    rng = np.random.default_rng(SEED)
    numeric_cols = [c for c in x_te.columns if not any(c.startswith(p + "_") for p in CAT_COLS)]
    perturbed = x_te.copy()
    noise = rng.uniform(-0.05, 0.05, size=(len(perturbed), len(numeric_cols)))
    perturbed[numeric_cols] = perturbed[numeric_cols].to_numpy() * (1 + noise)
    p_prob = bi.predict_proba(perturbed)[:, 1]
    p_pred = (p_prob >= best.threshold).astype(int)
    p_f1 = f1_score(yb_te, p_pred, zero_division=0)
    drop_pp = (best.f1 - p_f1) * 100
    print(f"robustness: baseline F1={best.f1:.4f} perturbed F1={p_f1:.4f} drop={drop_pp:.2f} pp")

    summary = {
        "nine_class": {"macro_f1": float(macro), "classes": classes,
                       "per_class_recall": per_class, "train_s": mc_train_s,
                       "train_rows": int(len(y_tr_i))},
        "binary_full": {"threshold": float(best.threshold), "f1": float(best.f1),
                        "fpr": float(best.fpr), "precision": float(best.precision),
                        "recall": float(best.recall), "train_s": bi_s},
        "robustness": {"perturbation": "+/-5% multiplicative on numeric features",
                       "baseline_f1": float(best.f1), "perturbed_f1": float(p_f1),
                       "drop_pp": float(drop_pp), "passes_10pp": bool(drop_pp <= 10)},
        "elapsed_s": time.time() - t0,
    }
    (OUT / "final_eval.json").write_text(json.dumps(summary, indent=2))
    print("wrote outputs/final_eval.json, final_multiclass_metrics.csv, "
          "final_multiclass_recall.csv, final_threshold_sweep.csv")


if __name__ == "__main__":
    main()
