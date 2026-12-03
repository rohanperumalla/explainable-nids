"""Minimal Streamlit dashboard for the OW baseline prototype."""

import json
from pathlib import Path

import pandas as pd
import streamlit as st

OUT = Path(__file__).resolve().parent / "outputs"

st.set_page_config(page_title="Explainable NIDS", layout="wide")
st.title("Explainable NIDS — Analyst Dashboard")
st.caption("UNSW-NB15 · full-split evaluation · SHAP explanations")

final_path = OUT / "final_eval.json"
if final_path.exists():
    final = json.loads(final_path.read_text())
    b, m, r = final["binary_full"], final["nine_class"], final["robustness"]

    st.subheader("1. Full-split results (175,341 train / 82,332 test)")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Binary F1", f"{b['f1']:.3f}")
    c2.metric("False positive rate", f"{b['fpr'] * 100:.2f}%")
    c3.metric("9-class macro-F1", f"{m['macro_f1']:.3f}")
    c4.metric("Robustness drop", f"{r['drop_pp']:.1f} pp")
    st.caption(
        f"Operating point t={b['threshold']:.2f} · precision {b['precision']:.3f} · "
        f"recall {b['recall']:.3f} · perturbed F1 {r['perturbed_f1']:.3f} "
        f"({'within' if r['passes_10pp'] else 'outside'} the 10 pp budget)"
    )
    left, right = st.columns(2)
    with left:
        st.dataframe(pd.read_csv(OUT / "final_multiclass_recall.csv"), use_container_width=True)
    with right:
        sweep = pd.read_csv(OUT / "final_threshold_sweep.csv")
        st.line_chart(sweep.set_index("threshold")[["f1", "fpr"]])

split = pd.read_csv(OUT / "split_verification.csv")
metrics = pd.read_csv(OUT / "model_metrics.csv")
shap_top = pd.read_csv(OUT / "shap_top_features.csv")
explanations = pd.read_csv(OUT / "example_explanations.csv")
multi = pd.read_csv(OUT / "multiclass_metrics.csv")
recall = pd.read_csv(OUT / "attack_cat_recall.csv")

st.subheader("2. Split verification")
st.dataframe(split, use_container_width=True)

st.subheader("3. Binary model comparison (stratified subsample)")
st.dataframe(metrics, use_container_width=True)
st.bar_chart(metrics.set_index("model")[["f1", "roc_auc"]])

st.subheader("4. Nine-category attack classification (subsample baseline)")
st.dataframe(multi, use_container_width=True)
st.dataframe(recall, use_container_width=True)

st.subheader("5. Global SHAP feature ranking")
st.bar_chart(shap_top.set_index("feature")["mean_abs_shap"])

st.subheader("6. Per-flow explanation lookup")
flow = st.selectbox("Choose an example flow", sorted(explanations["flow"].unique()))
view = explanations[explanations["flow"] == flow][
    ["rank", "feature", "feature_value", "shap_value", "pred_attack_prob", "true_label"]
]
st.dataframe(view, use_container_width=True)
st.caption(
    "Positive SHAP values push the model toward 'attack'; negative values push toward 'normal'."
)
