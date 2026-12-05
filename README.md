# Explainable NIDS — Analyst Dashboard Prototype

An explainable machine-learning network intrusion detection system (NIDS) for the
ISM Original Work. It trains and compares intrusion-detection models on
UNSW-NB15, explains individual alerts with SHAP, and serves the results through a
local Streamlit dashboard aimed at Tier 1/Tier 2 SOC analysts.

## Results (full split — 175,341 train / 82,332 test)

Binary detection, XGBoost, operating point chosen for a ≤5% false-positive budget:

| Metric | Value |
|---|---|
| Threshold | 0.83 |
| F1 | **0.9344** |
| Precision | 0.9678 |
| Recall | 0.9031 |
| False positive rate | **3.68%** |

The default 0.5 threshold produces a 28% FPR at similar F1; the operating point,
not the model, is what makes this usable for an analyst.

Nine-class attack-category model (balanced class weights, full split):

| Category | Recall | Category | Recall |
|---|---|---|---|
| Generic | 0.971 | Exploits | 0.612 |
| Shellcode | 0.966 | DoS | 0.171 |
| Reconnaissance | 0.847 | Analysis | 0.158 |
| Worms | 0.773 | **Macro-F1** | **0.5541** |
| Fuzzers | 0.700 | Accuracy | 0.7489 |

Feature-perturbation robustness (±5% multiplicative noise on numeric features):
F1 0.9344 → 0.8436, a **9.08 pp** drop, inside the 10 pp budget.

SHAP reliability (`scripts/shap_reliability.py`, 300 held-out flows, half attack
and half normal):

| Check | Result |
|---|---|
| Deletion faithfulness | zeroing the top-5 SHAP features moves P(attack) by **0.377**, against **0.015** for five random features: **24×** |
| Flows where top-5 deletion beats random | **97.3%** |
| Stability across 3 bootstrap refits (subsample and colsample 0.8) | Spearman **0.935** (min 0.930), top-10 overlap **9 of 10** |
| Spread in refit accuracy on the full test split | 0.8653 to 0.8707 |

The stability run bootstraps the training split and enables subsampling, because
XGBoost with default settings is deterministic: changing `random_state` alone
retrains an identical model and measures nothing.

## Dashboard

![Analyst dashboard: alert queue, SHAP explanation, and per-flow lookup](outputs/dashboard_full.png)

The Streamlit app presents the same saved artifacts an analyst would see: a
threshold-controlled alert queue, the top SHAP features for a selected flow,
and a per-flow lookup. It reads saved outputs; it does not score live traffic.

## Quick start

```bash
./setup.sh
source .venv/bin/activate
python scripts/verify_split.py     # rebuild data/processed from data/raw
python scripts/train_baseline.py   # three-model baseline on a subsample
python scripts/final_eval.py       # full-split models + robustness test
streamlit run app.py
```

On macOS, `setup.sh` installs `libomp` because XGBoost requires OpenMP.

## Layout

```
app.py                      Streamlit analyst dashboard
scripts/verify_split.py     row-count verification of the train/test partitions
scripts/train_baseline.py   LR / RF / XGBoost on a stratified subsample
scripts/threshold_sweep.py  FPR/F1 trade-off across 0.05–0.95
scripts/final_eval.py       full-split nine-class model, binary model, robustness
outputs/                    every number reported above lives here as CSV/JSON
data/raw/                   UNSW-NB15 CSVs (not committed)
data/processed/             verified partitions (not committed)
```

## Data

UNSW-NB15 is not committed to the repository (92 MB). Download the training and
testing partitions into `data/raw/` as `UNSW_NB15_training-set.csv` and
`UNSW_NB15_testing-set.csv`; `verify_split.py` will confirm which is which by row
count before writing `data/processed/`.

## Known limitations

- Nine-class macro-F1 is 0.554 against a 0.80 target, and the gap looks like the
  labels rather than the model. Evidence from `outputs/improve_multiclass.json`
  and `outputs/weight_sweep.json`: two deeper XGBoost configurations (0.595,
  0.595 on validation), a balanced random forest (0.555), per-class bias tuning
  (0.570 on test) and a class-weight sweep from alpha 0 to 1 (best 0.5725 on
  test) all land in the same 0.55–0.60 band.
- The confusion report (`outputs/multiclass_confusions.json`) shows why: at full
  class balancing, 56% of DoS rows and 68% of Analysis rows are predicted as
  Backdoor, so the rare-class weighting trades one failure for another. DoS and
  Analysis overlap heavily with Backdoor/Exploits at the feature level, which is
  consistent with known annotation ambiguity in UNSW-NB15.
- The robustness test uses a single ±5% perturbation draw at a fixed seed.
- The SHAP deletion test separates the top-5 features from random ones overall,
  but the effect is far larger on normal flows (0.578) than on attack flows
  (0.175). The explainer is therefore more faithful at saying why a flow was
  cleared than why it was flagged. Whether that gap comes from redundancy among
  attack indicators or from the pull of the base rate is not separated here.
- The dashboard reads saved artifacts; it does not score live traffic.

## Citation

If you use this work, cite the UNSW-NB15 dataset (Moustafa & Slay, 2015) and the
SHAP method (Lundberg & Lee, 2017). See the ISM assessment for the full reference
list.
