"""Sweep class-weight strength for the nine-class model.

Balanced weights (alpha=1) over-predict the rare Backdoor class: 56% of DoS and
68% of Analysis test rows land there. This sweeps w ~ (1/count)^alpha so the
model stops over-correcting.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, f1_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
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
    x_tr_raw, x_te_raw = train.drop(columns=DROP_COLS), test.drop(columns=DROP_COLS)
    comb = pd.get_dummies(pd.concat([x_tr_raw, x_te_raw], ignore_index=True),
                          columns=CAT_COLS, dtype=float)
    x_tr, x_te = comb.iloc[: len(x_tr_raw)].copy(), comb.iloc[len(x_tr_raw):].copy()
    med = x_tr.median(numeric_only=True)
    x_tr, x_te = x_tr.fillna(med), x_te.fillna(med)
    sc = StandardScaler()
    x_tr = pd.DataFrame(sc.fit_transform(x_tr), columns=x_tr.columns)
    x_te = pd.DataFrame(sc.transform(x_te), columns=x_te.columns)
    atk_tr, atk_te = train["attack_cat"] != "Normal", test["attack_cat"] != "Normal"
    return (x_tr.loc[atk_tr.values], train.loc[atk_tr, "attack_cat"].astype(str),
            x_te.loc[atk_te.values], test.loc[atk_te, "attack_cat"].astype(str))


def weights(y, alpha):
    counts = np.bincount(y, minlength=y.max() + 1).astype(float)
    w_class = (1.0 / counts) ** alpha
    w_class = w_class / w_class.sum() * len(w_class)
    return w_class[y]


def main():
    x_tr, y_tr_s, x_te, y_te_s = build()
    classes = sorted(y_te_s.unique())
    idx = {c: i for i, c in enumerate(classes)}
    y_tr, y_te = y_tr_s.map(idx).to_numpy(), y_te_s.map(idx).to_numpy()

    x_a, x_val, y_a, y_val = train_test_split(
        x_tr, y_tr, test_size=0.2, random_state=SEED, stratify=y_tr)

    rows = []
    for alpha in [0.0, 0.25, 0.5, 0.75, 1.0]:
        model = XGBClassifier(n_estimators=300, max_depth=6, learning_rate=0.1,
                              subsample=0.9, colsample_bytree=0.8, tree_method="hist",
                              objective="multi:softprob", num_class=len(classes),
                              eval_metric="mlogloss", random_state=SEED, n_jobs=-1)
        model.fit(x_a, y_a, sample_weight=weights(y_a, alpha))
        val_macro = f1_score(y_val, model.predict(x_val), average="macro", zero_division=0)
        pred_te = model.predict(x_te)
        test_macro = f1_score(y_te, pred_te, average="macro", zero_division=0)
        acc = accuracy_score(y_te, pred_te)
        rec = recall_score(y_te, pred_te, average=None, labels=range(len(classes)), zero_division=0)
        rows.append({"alpha": alpha, "val_macro_f1": round(float(val_macro), 4),
                     "test_macro_f1": round(float(test_macro), 4),
                     "test_accuracy": round(float(acc), 4),
                     "recall": {c: round(float(r), 3) for c, r in zip(classes, rec)}})
        print(f"alpha={alpha:<4} val={val_macro:.4f} test={test_macro:.4f} acc={acc:.4f} "
              f"DoS={dict(zip(classes, np.round(rec,2)))['DoS']:.2f} "
              f"Analysis={dict(zip(classes, np.round(rec,2)))['Analysis']:.2f} "
              f"Backdoor={dict(zip(classes, np.round(rec,2)))['Backdoor']:.2f}")

    best = max(rows, key=lambda r: r["val_macro_f1"])
    print(f"\nbest by validation: alpha={best['alpha']} (val {best['val_macro_f1']}, "
          f"test {best['test_macro_f1']})")
    (OUT / "weight_sweep.json").write_text(json.dumps({"rows": rows, "best": best}, indent=2))
    print("wrote outputs/weight_sweep.json")


if __name__ == "__main__":
    main()
