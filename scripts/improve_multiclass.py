"""Push the nine-class attack-category macro-F1 as far as the data allows.

Steps
1. Stratified 80/20 split of the attack-only training rows (validation set).
2. Four candidate models (three XGBoost depths, one balanced Random Forest).
3. Per-class bias tuning on the validation split (coordinate ascent on macro-F1).
4. Honest test evaluation of the best configuration, with and without the biases.

Writes outputs/improve_multiclass.json and outputs/improve_multiclass_val.csv.
"""

import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import f1_score, accuracy_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.utils.class_weight import compute_sample_weight
from xgboost import XGBClassifier

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
OUT = ROOT / "outputs"
SEED = 42
CAT_COLS = ["proto", "service", "state"]
DROP_COLS = ["id", "attack_cat", "label"]


def build():
    train = pd.read_csv(DATA / "UNSW_NB15_training-set_verified.csv")
    test = pd.read_csv(DATA / "UNSW_NB15_testing-set_verified.csv")

    def feats(df):
        return df.drop(columns=DROP_COLS)

    x_tr_raw, x_te_raw = feats(train), feats(test)
    combined = pd.concat([x_tr_raw, x_te_raw], ignore_index=True)
    combined = pd.get_dummies(combined, columns=CAT_COLS, dtype=float)
    x_tr = combined.iloc[: len(x_tr_raw)].copy()
    x_te = combined.iloc[len(x_tr_raw):].copy()
    med = x_tr.median(numeric_only=True)
    x_tr, x_te = x_tr.fillna(med), x_te.fillna(med)
    sc = StandardScaler()
    x_tr = pd.DataFrame(sc.fit_transform(x_tr), columns=x_tr.columns)
    x_te = pd.DataFrame(sc.transform(x_te), columns=x_te.columns)

    atk_tr = train["attack_cat"] != "Normal"
    atk_te = test["attack_cat"] != "Normal"
    y_tr = train.loc[atk_tr, "attack_cat"].astype(str)
    y_te = test.loc[atk_te, "attack_cat"].astype(str)
    return x_tr.loc[atk_tr.values], y_tr, x_te.loc[atk_te.values], y_te


def tune_biases(proba, y_true, n_classes, rounds=3, grid=np.arange(-1.5, 1.51, 0.25)):
    """Coordinate ascent on per-class log-probability offsets to maximise macro-F1."""
    logp = np.log(np.clip(proba, 1e-9, 1))
    bias = np.zeros(n_classes)
    best = f1_score(y_true, (logp + bias).argmax(axis=1), average="macro", zero_division=0)
    for _ in range(rounds):
        improved = False
        for c in range(n_classes):
            original = bias[c]
            local_best, local_val = best, original
            for delta in grid:
                bias[c] = delta
                score = f1_score(y_true, (logp + bias).argmax(axis=1),
                                 average="macro", zero_division=0)
                if score > local_best + 1e-6:
                    local_best, local_val = score, delta
            bias[c] = local_val
            if local_best > best + 1e-6:
                best, improved = local_best, True
        if not improved:
            break
    return bias, best


def main():
    t0 = time.time()
    x_tr, y_tr, x_te, y_te = build()
    classes = sorted(y_te.unique())
    idx = {c: i for i, c in enumerate(classes)}
    y_tr_i = y_tr.map(idx).to_numpy()
    y_te_i = y_te.map(idx).to_numpy()
    print(f"attack rows: train {len(y_tr_i):,} test {len(y_te_i):,} classes {len(classes)}")

    x_a, x_val, y_a, y_val = train_test_split(
        x_tr, y_tr_i, test_size=0.2, random_state=SEED, stratify=y_tr_i
    )
    w = compute_sample_weight(class_weight="balanced", y=y_a)

    configs = {
        "xgb-d6-n300": XGBClassifier(n_estimators=300, max_depth=6, learning_rate=0.1,
                                     subsample=0.9, colsample_bytree=0.8, tree_method="hist",
                                     objective="multi:softprob", num_class=len(classes),
                                     eval_metric="mlogloss", random_state=SEED, n_jobs=-1),
        "xgb-d8-n600": XGBClassifier(n_estimators=600, max_depth=8, learning_rate=0.07,
                                     subsample=0.9, colsample_bytree=0.7, tree_method="hist",
                                     objective="multi:softprob", num_class=len(classes),
                                     eval_metric="mlogloss", random_state=SEED, n_jobs=-1),
        "xgb-d10-n800": XGBClassifier(n_estimators=800, max_depth=10, learning_rate=0.05,
                                      subsample=0.9, colsample_bytree=0.7, tree_method="hist",
                                      objective="multi:softprob", num_class=len(classes),
                                      eval_metric="mlogloss", random_state=SEED, n_jobs=-1),
        "rf-300": RandomForestClassifier(n_estimators=300, max_features="sqrt",
                                         class_weight="balanced_subsample", random_state=SEED,
                                         n_jobs=-1),
    }

    results = {}
    best_name, best_f1, best_model = None, -1.0, None
    for name, model in configs.items():
        start = time.perf_counter()
        try:
            if name.startswith("rf"):
                model.fit(x_a, y_a)
            else:
                model.fit(x_a, y_a, sample_weight=w)
        except Exception as exc:  # keep the grid going if one config explodes
            print(f"{name}: failed ({exc})")
            continue
        elapsed = time.perf_counter() - start
        proba = model.predict_proba(x_val)
        pred = proba.argmax(axis=1)
        macro = f1_score(y_val, pred, average="macro", zero_division=0)
        acc = accuracy_score(y_val, pred)
        results[name] = {"val_macro_f1": float(macro), "val_accuracy": float(acc),
                         "train_s": float(elapsed)}
        print(f"{name:<14} val macro-F1 {macro:.4f} acc {acc:.4f} ({elapsed:.1f}s)")
        if macro > best_f1:
            best_name, best_f1, best_model = name, macro, model

    print(f"best on validation: {best_name} ({best_f1:.4f})")
    val_proba = best_model.predict_proba(x_val)
    bias, tuned_val = tune_biases(val_proba, y_val, len(classes))
    test_proba = best_model.predict_proba(x_te)
    plain_test = f1_score(y_te_i, test_proba.argmax(axis=1), average="macro", zero_division=0)
    tuned_test = f1_score(y_te_i, (np.log(np.clip(test_proba, 1e-9, 1)) + bias).argmax(axis=1),
                          average="macro", zero_division=0)
    tuned_pred = (np.log(np.clip(test_proba, 1e-9, 1)) + bias).argmax(axis=1)
    print(f"test macro-F1: plain {plain_test:.4f} -> bias-tuned {tuned_test:.4f} "
          f"(val {best_f1:.4f} -> {tuned_val:.4f})")
    print("class order:", classes)
    print("bias:", dict(zip(classes, np.round(bias, 2))))

    from sklearn.metrics import recall_score
    recalls = recall_score(y_te_i, tuned_pred, average=None, zero_division=0,
                           labels=list(range(len(classes))))
    payload = {
        "classes": classes,
        "configs": results,
        "best_config": best_name,
        "val_macro_f1": float(best_f1),
        "val_macro_f1_tuned": float(tuned_val),
        "test_macro_f1_plain": float(plain_test),
        "test_macro_f1_tuned": float(tuned_test),
        "per_class_recall_tuned": {c: float(r) for c, r in zip(classes, recalls)},
        "biases": {c: float(b) for c, b in zip(classes, bias)},
        "elapsed_s": time.time() - t0,
    }
    (OUT / "improve_multiclass.json").write_text(json.dumps(payload, indent=2))
    pd.DataFrame(results).T.to_csv(OUT / "improve_multiclass_val.csv")
    print("wrote outputs/improve_multiclass.json")


if __name__ == "__main__":
    main()
