# Explainable NIDS - Analyst Dashboard Prototype

[![ci](https://github.com/rohanperumalla/explainable-nids/actions/workflows/ci.yml/badge.svg)](https://github.com/rohanperumalla/explainable-nids/actions/workflows/ci.yml)

An explainable machine-learning network intrusion detection system built for the ISM Original Work. It trains and compares intrusion-detection models on UNSW-NB15, explains individual alerts with SHAP, and serves the results through a local Streamlit dashboard aimed at Tier 1 and Tier 2 SOC analysts.

**Status:** research prototype. The dashboard reads saved artifacts; it does not score live traffic.

---

## The problem

A detection model can post a strong F1 and still be useless in a SOC. At a 0.5 threshold this model flags roughly one in six normal flows as an attack. An analyst who sees that many false positives stops trusting the queue, and the model gets switched off.

The question behind this project was not "can a model detect intrusions" - XGBoost does that well on UNSW-NB15. It was: can the operating point and the explanation make the output usable by a human who has to triage it?

## Approach

1. Verify the UNSW-NB15 partitions by row count before training, so a shuffled split cannot silently inflate results.
2. Train a binary detector (normal vs attack) and a nine-class attack-category model.
3. Sweep the decision threshold from 0.05 to 0.98 and choose an operating point against a false-positive budget, not against F1 alone.
4. Test robustness by perturbing numeric features by plus or minus 5 percent.
5. Explain individual alerts with SHAP, then test whether the explanation is faithful (deletion test) and stable (bootstrap refits).
6. Serve the saved results and explanations through a Streamlit dashboard that mirrors an analyst workflow.

## Results

Full split: 175,341 training rows, 82,332 test rows.

Binary detection, XGBoost, operating point chosen for a false-positive rate at or below 5 percent:

| Metric | Value |
|---|---|
| Threshold | 0.83 |
| F1 | **0.9344** |
| Precision | 0.9678 |
| Recall | 0.9031 |
| False positive rate | **3.68%** |

Why the threshold is the contribution:

| Operating point | F1 | False positive rate |
|---|---|---|
| 0.50, full split | 0.9180 | 16.84% |
| 0.50, earlier subsample sweep | 0.8906 | 27.97% |
| **0.83, full split** | **0.9344** | **3.68%** |

Moving from 0.5 to 0.83 buys a 4.6x reduction in false positives and slightly higher F1. The model did not change. The operating point did. The 0.50 subsample row is included for transparency; the full-split rows are the ones to use.

Nine-class attack-category model (balanced class weights, full split):

| Category | Recall | Category | Recall |
|---|---|---|---|
| Generic | 0.971 | Exploits | 0.612 |
| Shellcode | 0.966 | DoS | 0.171 |
| Reconnaissance | 0.847 | Analysis | 0.158 |
| Worms | 0.773 | **Macro-F1** | **0.5541** |
| Fuzzers | 0.700 | Accuracy | 0.7489 |

Robustness: plus or minus 5 percent multiplicative noise on numeric features drops F1 from 0.9344 to 0.8436, a 9.08 percentage point loss, inside the 10 point budget.

SHAP reliability, 300 held-out flows, half attack and half normal:

| Check | Result |
|---|---|
| Deletion faithfulness | Zeroing the top-5 SHAP features moves P(attack) by **0.377**, against **0.015** for five random features: **24x** |
| Flows where top-5 deletion beats random | **97.3%** |
| Stability across 3 bootstrap refits | Spearman **0.935** (min 0.930), top-10 overlap **9 of 10** |
| Refit accuracy spread on the full test split | 0.8653 to 0.8707 |

The stability run bootstraps the training split and enables subsampling. XGBoost with default settings is deterministic, so changing `random_state` alone retrains an identical model and measures nothing.

## The dashboard

![Analyst dashboard: alert queue, SHAP explanation, and per-flow lookup](outputs/dashboard_full.png)

The Streamlit app presents the same saved artifacts an analyst would see: a threshold-controlled alert queue, the top SHAP features for a selected flow, and a per-flow lookup.

## Reproduce it

Requires Python 3.13 and the UNSW-NB15 CSVs (see Data below).

```bash
./setup.sh
source .venv/bin/activate
python scripts/verify_split.py     # rebuild data/processed from data/raw
python scripts/train_baseline.py   # three-model baseline on a subsample
python scripts/final_eval.py       # full-split models, robustness test
streamlit run app.py
```

On macOS, `setup.sh` installs `libomp` because XGBoost requires OpenMP.

Every number in this README is read from a saved file in `outputs/`. Nothing is hand-typed from a notebook. `python -m unittest discover -s tests` checks that the two still agree.

## Repository layout

```
app.py                      Streamlit analyst dashboard
scripts/verify_split.py     row-count verification of train/test partitions
scripts/train_baseline.py   logistic regression / random forest / XGBoost on a subsample
scripts/threshold_sweep.py  FPR and F1 trade-off across 0.05 to 0.95
scripts/final_eval.py       full-split nine-class model, binary model, robustness
scripts/shap_reliability.py deletion faithfulness and bootstrap stability
outputs/                    every reported number, as CSV or JSON
data/raw/                   UNSW-NB15 CSVs (not committed)
data/processed/             verified partitions (not committed)
```

## Limitations

- Nine-class macro-F1 is 0.554 against a 0.80 target, and the gap looks like the labels rather than the model. Two deeper XGBoost configurations (0.595, 0.595 on validation), a balanced random forest (0.555), per-class bias tuning (0.570 on test) and a class-weight sweep from alpha 0 to 1 (best 0.5725 on test) all land in the same 0.55 to 0.60 band.
- The confusion report shows why: at full class balancing, 56 percent of DoS rows and 68 percent of Analysis rows are predicted as Backdoor. Rare-class weighting trades one failure for another, and DoS and Analysis overlap heavily with Backdoor and Exploits at the feature level. That is consistent with known annotation ambiguity in UNSW-NB15.
- The robustness test uses a single plus or minus 5 percent perturbation draw at a fixed seed.
- The SHAP deletion test separates top-5 features from random ones overall, but the effect is much larger on normal flows (0.578) than on attack flows (0.175). The explainer is better at saying why a flow was cleared than why it was flagged. Whether that comes from redundancy among attack indicators or from the base rate is not separated here.
- The dashboard reads saved artifacts and does not score live traffic. It is a research interface, not a deployable sensor.

## Data and citation

UNSW-NB15 is not committed (92 MB). Download the training and testing partitions into `data/raw/` as `UNSW_NB15_training-set.csv` and `UNSW_NB15_testing-set.csv`. `verify_split.py` confirms which is which by row count before writing `data/processed/`.

If you use this work, cite the dataset and the SHAP method:

- Moustafa, N., and Slay, J. (2015). UNSW-NB15: A comprehensive data set for network intrusion detection systems. *Military Communications and Information Systems Conference (MilCIS)*, 1-6.
- Lundberg, S. M., and Lee, S.-I. (2017). A unified approach to interpreting model predictions. *Advances in Neural Information Processing Systems*, 30.

## Contributing

Bug reports, data notes and pull requests are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for how to run the tests and what a change needs to include.

## License

MIT. See [LICENSE](LICENSE).
