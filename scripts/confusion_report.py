"""Diagnose why DoS and Analysis recall stay low: top confusions."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import confusion_matrix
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

train = pd.read_csv(DATA / "UNSW_NB15_training-set_verified.csv")
test = pd.read_csv(DATA / "UNSW_NB15_testing-set_verified.csv")

x_tr_raw, x_te_raw = train.drop(columns=DROP_COLS), test.drop(columns=DROP_COLS)
combined = pd.get_dummies(pd.concat([x_tr_raw, x_te_raw], ignore_index=True),
                          columns=CAT_COLS, dtype=float)
x_tr, x_te = combined.iloc[: len(x_tr_raw)].copy(), combined.iloc[len(x_tr_raw):].copy()
med = x_tr.median(numeric_only=True)
x_tr, x_te = x_tr.fillna(med), x_te.fillna(med)
sc = StandardScaler()
x_tr = pd.DataFrame(sc.fit_transform(x_tr), columns=x_tr.columns)
x_te = pd.DataFrame(sc.transform(x_te), columns=x_te.columns)

atk_tr, atk_te = train["attack_cat"] != "Normal", test["attack_cat"] != "Normal"
y_tr = train.loc[atk_tr, "attack_cat"].astype(str)
y_te = test.loc[atk_te, "attack_cat"].astype(str)
x_tr, x_te = x_tr.loc[atk_tr.values], x_te.loc[atk_te.values]

classes = sorted(y_te.unique())
idx = {c: i for i, c in enumerate(classes)}
y_tr_i, y_te_i = y_tr.map(idx).to_numpy(), y_te.map(idx).to_numpy()

model = XGBClassifier(n_estimators=300, max_depth=6, learning_rate=0.1, subsample=0.9,
                      colsample_bytree=0.8, tree_method="hist", objective="multi:softprob",
                      num_class=len(classes), eval_metric="mlogloss", random_state=SEED, n_jobs=-1)
model.fit(x_tr, y_tr_i, sample_weight=compute_sample_weight("balanced", y_tr_i))
pred = model.predict(x_te)

cm = confusion_matrix(y_te_i, pred, labels=range(len(classes)))
rows = []
for i, c in enumerate(classes):
    total = cm[i].sum()
    others = sorted(((cm[i, j], classes[j]) for j in range(len(classes)) if j != i), reverse=True)
    rows.append({"true": c, "support": int(total), "recall": float(cm[i, i] / total),
                 "top_confusions": [(n, int(v), round(v / total, 3)) for v, n in others[:3] if v]})
for r in rows:
    print(f"{r['true']:<15} recall={r['recall']:.3f} support={r['support']:>6}  confusions={r['top_confusions']}")

(OUT / "multiclass_confusions.json").write_text(json.dumps(rows, indent=2))
print("wrote outputs/multiclass_confusions.json")
