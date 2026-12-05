"""SHAP reliability checks for the Original Work.

Two questions the proposal promises to answer and the earlier passes left open:

1. Faithfulness - do the features SHAP ranks highest actually drive the model's
   decision? Tested by deletion: zero out (set to the training median, which is
   the origin of the scaled space) the top-k SHAP features for a flow and see how
   far P(attack) moves, against zeroing k random features on the same flow.

2. Stability - is the ranking an artifact of one fit? The model is retrained
   under three more seeds and the mean-|SHAP| ranking is compared to the
   seed-42 baseline by Spearman correlation and top-10 overlap.

Writes outputs/shap_reliability.json and outputs/shap_reliability_by_flow.csv.
Reads only; no model artifacts are persisted by the other scripts, so training
happens here with the same XGBoost configuration train_baseline.py uses.
"""

import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

import shap

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
OUT = ROOT / "outputs"

SEED = 42
CAT_COLS = ["proto", "service", "state"]
DROP_COLS = ["id", "attack_cat", "label"]
SHAP_N = 300          # flows explained per fit
TOP_K = 5             # features deleted in the faithfulness test
RANDOM_DRAWS = 20     # random-k comparisons per flow
EXTRA_SEEDS = [43, 44, 45]


def load():
    train = pd.read_csv(DATA / "UNSW_NB15_training-set_verified.csv")
    test = pd.read_csv(DATA / "UNSW_NB15_testing-set_verified.csv")
    return train, test


def prep(train, test):
    x_tr_raw = train.drop(columns=DROP_COLS)
    x_te_raw = test.drop(columns=DROP_COLS)
    combined = pd.concat([x_tr_raw, x_te_raw], ignore_index=True)
    combined = pd.get_dummies(combined, columns=CAT_COLS, dtype=float)
    x_tr = combined.iloc[: len(x_tr_raw)].copy()
    x_te = combined.iloc[len(x_tr_raw):].copy()

    medians = x_tr.median(numeric_only=True)
    x_tr = x_tr.fillna(medians)
    x_te = x_te.fillna(medians)

    scaler = StandardScaler()
    x_tr_s = pd.DataFrame(scaler.fit_transform(x_tr), columns=x_tr.columns)
    x_te_s = pd.DataFrame(scaler.transform(x_te), columns=x_te.columns)
    return x_tr_s, x_te_s, combined.columns.tolist()


def make_model(seed: int, stochastic: bool = False) -> XGBClassifier:
    params = dict(
        n_estimators=120,
        max_depth=4,
        learning_rate=0.1,
        n_jobs=-1,
        eval_metric="logloss",
        random_state=seed,
    )
    if stochastic:
        # Without subsampling XGBoost is deterministic, so changing random_state
        # alone retrains an identical model and the stability test measures nothing.
        params.update(subsample=0.8, colsample_bytree=0.8)
    return XGBClassifier(**params)


def mean_abs_shap(model, x_sample: pd.DataFrame) -> np.ndarray:
    explainer = shap.TreeExplainer(model)
    values = np.asarray(explainer.shap_values(x_sample))
    if values.ndim == 3:
        values = values[:, :, 1] if values.shape[-1] == 2 else values.mean(axis=-1)
    return np.abs(values).mean(axis=0)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()

    train, test = load()
    x_train, x_test, feature_names = prep(train, test)
    y_train = train["label"].astype(int).to_numpy()

    rng = np.random.default_rng(SEED)
    attack_idx = np.flatnonzero(test["label"].to_numpy() == 1)
    normal_idx = np.flatnonzero(test["label"].to_numpy() == 0)
    pick = np.concatenate([
        rng.choice(attack_idx, SHAP_N // 2, replace=False),
        rng.choice(normal_idx, SHAP_N // 2, replace=False),
    ])
    x_sample = x_test.iloc[pick].reset_index(drop=True)
    y_sample = test["label"].to_numpy()[pick]

    model = make_model(SEED)
    model.fit(x_train, y_train)

    explainer = shap.TreeExplainer(model)
    raw_values = np.asarray(explainer.shap_values(x_sample))
    if raw_values.ndim == 3:
        raw_values = raw_values[:, :, 1] if raw_values.shape[-1] == 2 else raw_values.mean(axis=-1)

    base_prob = model.predict_proba(x_sample)[:, 1]
    n_features = x_sample.shape[1]

    # ---------------- faithfulness: deletion test ----------------
    rows = []
    for i in range(len(x_sample)):
        order = np.argsort(np.abs(raw_values[i]))[::-1]
        top = order[:TOP_K]

        deleted = x_sample.iloc[[i]].copy()
        deleted.iloc[0, top] = 0.0
        p_top = model.predict_proba(deleted)[:, 1][0]
        delta_top = abs(p_top - base_prob[i])

        rand_deltas = []
        for _ in range(RANDOM_DRAWS):
            cols = rng.choice(n_features, TOP_K, replace=False)
            rnd = x_sample.iloc[[i]].copy()
            rnd.iloc[0, cols] = 0.0
            rand_deltas.append(abs(model.predict_proba(rnd)[:, 1][0] - base_prob[i]))

        rows.append({
            "flow": int(i),
            "actual_label": int(y_sample[i]),
            "base_p_attack": float(base_prob[i]),
            "p_after_topk_deletion": float(p_top),
            "delta_topk": float(delta_top),
            "delta_random_mean": float(np.mean(rand_deltas)),
            "topk_beats_random": bool(delta_top > np.mean(rand_deltas)),
        })

    by_flow = pd.DataFrame(rows)
    by_flow.to_csv(OUT / "shap_reliability_by_flow.csv", index=False)
    faithfulness = {
        "flows": int(len(by_flow)),
        "top_k": TOP_K,
        "mean_delta_topk": float(by_flow["delta_topk"].mean()),
        "mean_delta_random": float(by_flow["delta_random_mean"].mean()),
        "ratio_topk_to_random": float(
            by_flow["delta_topk"].mean() / max(by_flow["delta_random_mean"].mean(), 1e-9)
        ),
        "share_flows_topk_beats_random": float(by_flow["topk_beats_random"].mean()),
        "mean_delta_topk_attack_flows": float(
            by_flow.loc[by_flow["actual_label"] == 1, "delta_topk"].mean()
        ),
        "mean_delta_topk_normal_flows": float(
            by_flow.loc[by_flow["actual_label"] == 0, "delta_topk"].mean()
        ),
    }

    # ---------------- stability: refit on bootstrap resamples ----------------
    baseline_importance = np.abs(raw_values).mean(axis=0)
    baseline_acc = float((model.predict(x_test) == test["label"].to_numpy()).mean())
    stability_runs = []
    for seed in EXTRA_SEEDS:
        boot_rng = np.random.default_rng(seed)
        boot_idx = boot_rng.integers(0, len(x_train), len(x_train))
        x_boot = x_train.iloc[boot_idx].reset_index(drop=True)
        y_boot = y_train[boot_idx]

        other = make_model(seed, stochastic=True)
        other.fit(x_boot, y_boot)
        imp = mean_abs_shap(other, x_sample)
        rho = spearmanr(baseline_importance, imp).statistic
        top_base = set(np.argsort(baseline_importance)[::-1][:10].tolist())
        top_other = set(np.argsort(imp)[::-1][:10].tolist())
        stability_runs.append({
            "seed": seed,
            "training_rows": int(len(x_boot)),
            "full_test_accuracy": float((other.predict(x_test) == test["label"].to_numpy()).mean()),
            "spearman_vs_baseline": float(rho),
            "top10_overlap": len(top_base & top_other),
            "top10_jaccard": len(top_base & top_other) / len(top_base | top_other),
            "new_entrants": sorted(feature_names[i] for i in (top_other - top_base)),
        })

    stability = {
        "baseline_seed": SEED,
        "design": "bootstrap resample of the training split + subsample/colsample 0.8, so the fit actually differs between runs",
        "baseline_full_test_accuracy": baseline_acc,
        "runs": stability_runs,
        "mean_spearman": float(np.mean([r["spearman_vs_baseline"] for r in stability_runs])),
        "mean_top10_overlap": float(np.mean([r["top10_overlap"] for r in stability_runs])),
        "min_spearman": float(np.min([r["spearman_vs_baseline"] for r in stability_runs])),
    }

    top_features = (
        pd.DataFrame({"feature": feature_names, "mean_abs_shap": baseline_importance})
        .sort_values("mean_abs_shap", ascending=False)
        .head(10)
        .to_dict(orient="records")
    )

    payload = {
        "generated_by": "scripts/shap_reliability.py",
        "sample": {"flows": int(len(x_sample)), "attack": int((y_sample == 1).sum()),
                   "normal": int((y_sample == 0).sum())},
        "faithfulness": faithfulness,
        "stability": stability,
        "top_features_seed42": top_features,
        "runtime_seconds": round(time.perf_counter() - started, 1),
    }
    (OUT / "shap_reliability.json").write_text(json.dumps(payload, indent=2))
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
