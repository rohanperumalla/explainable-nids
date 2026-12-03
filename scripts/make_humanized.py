"""Generate the Humanizer-styled Assessment #8 (voice matched to Assessments 4-7)."""

from pathlib import Path

DEST = Path(__file__).resolve().parents[1].parent

PARAS = [
    "Aggul (2026) tests whether SHAP and LIME give reliable explanations in network intrusion detection systems (NIDS), running classifiers over five training seeds on UNSW-NB15, CIC-IDS2017, and NSL-KDD. I think the key point is that high detection scores do not guarantee an explanation reflects what drove the prediction. Explanation quality splits into explainer agreement, seed repeatability, and sensitivity when top features are disturbed. Aggul also warns that public UNSW-NB15 repositories may have swapped the training and testing filenames, so partitions must be checked by row count (175,341 training; 82,332 testing). A leak would invalidate every metric.",

    "Since November 4, I created a Python repository, downloaded UNSW-NB15 (Moustafa & Slay, 2015, 2016), and wrote verify_split.py to verify the split by row count. The filenames were swapped, so I saved labeled copies. I built train_baseline.py to sample 40,000 training and 20,000 testing rows and standardize 191 features. I trained Logistic Regression, Random Forest, and XGBoost, saving results to outputs/model_metrics.csv. XGBoost led with F1 0.891, ROC AUC 0.981, and recall 0.986, but its false-positive rate was 0.280 against my 0.05 target. The nine-category Random Forest model reached 0.761 accuracy and 0.466 macro-F1, with Worms recall at 0.091 and Analysis recall at 0.047.",

    "Aggul's faithfulness experiments center on Transformer models and donor-based replacements, which can create unrealistic flows; tabular tree ensembles handle features differently, so I cannot copy those tests into Random Forest or XGBoost (Aggul, 2026). This makes me question: is the added complexity worth it? It is, because an IDS that flags traffic without a checkable reason is useless to a Tier 1 analyst. My interviews support this: Dr. Eman Hammad stressed auditability and bounded actions (E. Hammad, personal communication, October 22, 2026), and Dr. Izzat Alsmadi stressed that false negatives and false positives both matter (I. Alsmadi, personal communication, October 23, 2026).",

    "Also, the faithfulness findings changed my perspective on the explainability layer of my prototype. I thought summary plots and force plots in my Streamlit dashboard were proof that Tier 1 and Tier 2 analysts could audit my models. My oversight was not seeing that explanations can be unreliable. An unverified explanation gives an analyst false confidence: a feature can carry high SHAP weight without shifting the decision boundary (Aggul, 2026).",

    "The XGBoost matrix shows 2,514 false positives against 153 missed attacks, which I do not accept in a real SOC queue. Using Lundberg and Lee's (2017) SHAP framework on 200 flows, I generated global rankings and per-flow explanations led by sttl and sbytes. Based on this source, I would score explanation methods on agreement across explainers, stability across seeds, and sensitivity when key features change. I do not think accuracy alone should define how trustworthy an intrusion detection model is. Alamro et al. (2025) support my focus on analyst-facing explanations, and Alam et al. (2024) justify evaluating accuracy, cost, and stability as separate dimensions.",

    "Against my proposal, the Nov 4–10 and Nov 11–17 phases are complete, Nov 18–24 has baseline evidence, and Nov 25–Dec 1 is partly complete. Because the guidelines require December 17, I compressed the schedule: Dec 1–3 threshold tuning and faithfulness tests; Dec 4–7 dashboard; Dec 8–11 stability and rare-class recall; Dec 12–14 integration and screenshots; Dec 15–17 final release. No surveys or ethics forms are needed. The remaining tasks are lowering the false-positive rate, validating SHAP, improving rare-class macro-F1, finishing the dashboard, and packaging one-command setup.",

    "Overall, this article strengthens my interest in explainable AI because it proves detection accuracy and explanation reliability are separate problems. Simultaneously, the Transformer-based experiments and donor-based replacements show potential, but not for direct use in a classical pipeline without changes. Lastly, my key takeaway is that explainability methods need their own validation before security analysts can rely on them. High performance on UNSW-NB15 or NSL-KDD does not guarantee auditable explanations.",
]

ARTIFACTS = """## Supporting Artifacts / Evidence of Progress:

Kami-annotated Aggul (2026), which directly shapes the validation pipeline: **[insert your Kami link here before submission]**. All metrics below are saved in `outputs/*.csv`; screenshots can be captured with `streamlit run app.py`.

**Table 1 — Binary model comparison (20,000-row test subsample)**

| Model | Accuracy | F1 | FPR | ROC AUC | Train (s) |
|---|---|---|---|---|---|
| Logistic Regression | 0.808 | 0.848 | 0.394 | 0.956 | 0.371 |
| Random Forest | 0.865 | 0.889 | 0.286 | 0.979 | 0.413 |
| XGBoost | 0.867 | 0.891 | 0.280 | 0.981 | 0.321 |

**Table 2 — Split verification by row count**

| Downloaded file | Rows | Real role |
|---|---|---|
| UNSW_NB15_testing-set.csv | 175,341 | training |
| UNSW_NB15_training-set.csv | 82,332 | testing |

Dashboard wireframe: header, split-verification table, model-metrics table, attack-category recall table, global SHAP chart, and per-flow lookup with top-five SHAP features."""

REFERENCES = """## References:

Aggul, B. (2026). Reliability diagnostics for post-hoc explanations in network intrusion detection: A SHAP–LIME agreement study. *Frontiers in Big Data, 9*, 1934235. https://doi.org/10.3389/fdata.2026.1934235

Alam, M. T., Bhusal, D., Nguyen, L., & Rastogi, N. (2024). CTIBench: A benchmark for evaluating LLMs in cyber threat intelligence. *Advances in Neural Information Processing Systems 37 (NeurIPS 2024)*, 50805–50825. https://arxiv.org/abs/2406.07599

Alamro, H., Alahmari, S., Nemri, N., Aljebreen, M., Alhashmi, A. A., Alamro, S., Alqazzaz, A., & Al Duhayyim, M. (2025). Enhanced intrusion detection in cybersecurity through dimensionality reduction and explainable artificial intelligence. *Scientific Reports, 15*, Article 33848. https://doi.org/10.1038/s41598-025-06761-9

Lundberg, S. M., & Lee, S.-I. (2017). A unified approach to interpreting model predictions. *Advances in Neural Information Processing Systems 30*, 4765–4774.

Moustafa, N., & Slay, J. (2015). UNSW-NB15: A comprehensive data set for network intrusion detection systems. *2015 Military Communications and Information Systems Conference (MilCIS)*, 1–6. https://doi.org/10.1109/MilCIS.2015.7348942

Moustafa, N., & Slay, J. (2016). The evaluation of network anomaly detection systems: Statistical analysis of the UNSW-NB15 data set and the comparison with the KDD99 data set. *Information Security Journal: A Global Perspective, 25(1–3)*, 18–31. https://doi.org/10.1080/19393555.2015.1125974"""

HEADER = """# Assessment #8

Name: Rohan Perumalla
ISM I
Date: November 30, 2026
Subject: Original Work Assessment #1

## Assessment:
"""

if __name__ == "__main__":
    for i, p in enumerate(PARAS, 1):
        print(f"P{i}: {len(p.split())} words")
    print("TOTAL:", sum(len(p.split()) for p in PARAS))
    out = HEADER + "\n" + "\n\n".join(PARAS) + "\n\n" + ARTIFACTS + "\n\n" + REFERENCES + "\n"
    (DEST / "Perumalla - Assessment #8 - HUMANIZED.md").write_text(out)
