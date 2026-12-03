"""Assessment #8 hybrid: preserves the student's original synthesis and adds OW progress sections."""

from pathlib import Path

from docx import Document
from docx.shared import Pt

from make_assessment import (
    MODEL_TABLE,
    MULTI_TABLE,
    SHAP_TABLE,
    SPLIT_TABLE,
    TIMELINE_TABLE,
    add_table,
)

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT.parent

HEADER = [
    "Assessment #8",
    "Name: Rohan Perumalla",
    "ISM I",
    "Date: November 30, 2026",
    "Subject: Original Work Assessment #1",
]

PARAS = [
    "Aggul (2026) investigates whether post-hoc explanation methods like SHAP (Shapley Additive exPlanations) and LIME (Local Interpretable Model-agnostic Explanations) produce reliable assignments in network intrusion detection systems (NIDS). The study evaluates classifiers across five random training seeds on UNSW-NB15, CIC-IDS2017, and NSL-KDD using the official splits. Aggul demonstrates that high detection scores and convincing feature rankings do not guarantee that an explanation reflects the factors driving a prediction. The study separates explanation quality into three properties: agreement between different explainers, repeatability across training seeds, and prediction sensitivity when top-ranked features are perturbed. Critically, Aggul warns that public UNSW-NB15 repositories may have swapped the training and testing filenames, so researchers should verify partitions by row count (175,341 training; 82,332 testing) to prevent data leakage. This directly shapes my build because I now verify the split before training any model.",
    "However, I think additional testing is needed for these diagnostic checks, especially in classical machine learning pipelines. Aggul's local faithfulness experiments center on Transformer models and rely on donor-based feature replacements, which can occasionally create unrealistic synthetic network flows (Aggul, 2026). Tabular tree ensembles handle feature boundaries differently than neural networks, so these checks still need to be adapted carefully for the Logistic Regression, Random Forest, and XGBoost models I am training. This makes me question whether the increase in explanation detail is worth the additional complexity in a real security context.",
    "Another weakness I found is that the local faithfulness tests focus on specific model architectures instead of giving a general diagnostic framework. An explainer can easily repeat generic class averages instead of explaining a specific network alert (Aggul, 2026). Noting this is important for my research because an IDS can score well on detection benchmarks while producing explanations that do not reflect the real factors behind a prediction.",
    "Also, the SHAP faithfulness findings changed how I think about the explainability layer of my Original Work prototype. Before reading this source, I saw explainability tools like SHAP and LIME as straightforward ways to understand model decisions. My oversight was not considering that the explanations themselves can be unreliable. In my proposal, I thought generating SHAP summary plots and per-flow force plots inside my Streamlit dashboard was automatic proof that Tier 1 and Tier 2 SOC analysts could audit my models. Aggul (2026) made me realize that an unverified explanation can give an analyst false confidence: if a model gives high SHAP weight to a feature that does not actually shift its decision boundary, the dashboard looks transparent while acting like a black box.",
    "Based on this source, I score or evaluate explanation methods on three things: agreement across different explainers, stability across training seeds, and sensitivity when key features change (Aggul, 2026). I do not think high detection accuracy alone should define how trustworthy an AI cybersecurity model is. Instead, I verified my UNSW-NB15 split by row count and distribution rather than trusting filenames, and I found that the public files were indeed swapped. I saved correctly labeled copies before training, ensuring no leakage. For my feature-perturbation test, I will compare the confidence drop from masking each model's top-five SHAP features against masking five random features, while checking whether Random Forest and XGBoost agree on the same core traffic drivers. Inside the Streamlit interface, I will show the global SHAP feature ranking next to each individual flow's force plot and report per-class attack recall alongside macro-F1 so rare UNSW-NB15 categories like Worms and Shellcode do not hide behind majority-class scores (Moustafa & Slay, 2015).",
    "Comparing this to my proposal schedule, the November 4–10 environment/repository/download phase and November 11–17 preprocessing phase are complete. The November 18–24 model-comparison phase has produced real baseline metrics, and the November 25–December 1 SHAP phase is partially complete because plots exist but reliability tests do not. I built train_baseline.py, which samples 40,000 training and 20,000 testing rows, one-hot encodes proto, service, and state, imputes numeric medians, and standardizes 191 features. I then trained Logistic Regression, Random Forest, and XGBoost using Lundberg and Lee's (2017) SHAP framework on 200 flows. XGBoost was the strongest binary model by F1 (0.891) with a ROC AUC of 0.981 and recall of 0.986, but its false-positive rate was 0.280, which misses the proposal target of 5% or lower. The Random Forest nine-category model reached 0.761 accuracy but only 0.466 macro-F1, with Worms recall at 0.091 and Analysis recall at 0.047. These gaps are the reason the remaining work focuses on threshold tuning, class weighting, and per-class reporting rather than aggregate accuracy (Alam et al., 2024; Alamro et al., 2025).",
    "Because the current OW guidelines require completion by December 17, I updated the remaining timeline: December 1–3, threshold tuning and feature-perturbation faithfulness tests; December 4–7, finish the Streamlit metrics table, confusion matrices, SHAP charts, and flow lookup; December 8–11, multi-seed stability checks and rare-category recall improvement; December 12–14, integration, README, and screenshots; December 15–17, final testing, fixes, and release. No surveys or human-subject data are involved, so no ethics forms are needed. The main remaining tasks are to reduce the false-positive rate without destroying recall, validate SHAP explanations with the three checks from Aggul (2026), improve nine-class macro-F1, complete the dashboard, and package the project for one-command setup.",
    "Overall, this article strengthens my interest in explainable AI for intrusion detection because it proves that detection accuracy and explanation reliability are separate problems. At the same time, relying on Transformer-based experiments and donor-based feature replacements shows promise, but not for use in classical machine learning pipelines without changes. A key takeaway is that explainability methods need their own validation before security analysts can rely on them. High performance on UNSW-NB15 or NSL-KDD does not guarantee that explanations are trustworthy or auditable, and that gap matters when analysts act on those explanations every day.",
]

ARTIFACT_INTRO = (
    "The following artifacts come from the baseline I set up and ran in the "
    "ow-nids-baseline repository. Every number below is saved in outputs/*.csv; "
    "screenshots can be captured by running streamlit run app.py. The "
    "Kami-annotated recent source is Aggul (2026), which directly shapes the "
    "validation pipeline. [Insert your Kami annotated Aggul (2026) link here "
    "before submission.]"
)

CONFUSION_TABLE = [
    ["", "Predicted normal", "Predicted attack"],
    ["Actual normal", "6,474", "2,514"],
    ["Actual attack", "153", "10,859"],
]

FLOW_TABLE = [
    ["Rank", "Feature", "Feature value (scaled)", "SHAP value"],
    ["1", "sttl", "0.723", "+1.867"],
    ["2", "ct_dst_sport_ltm", "1.534", "+1.858"],
    ["3", "sbytes", "-0.049", "+1.344"],
    ["4", "service_dns", "1.656", "+0.996"],
    ["5", "ct_srv_dst", "2.425", "-0.643"],
]

WIREFRAME = """Dashboard wireframe (app.py):
  [Header] Explainable NIDS — Baseline Dashboard
  Section 1  Split verification table
  Section 2  Binary model metrics table + F1 / ROC-AUC bar chart
  Section 3  Attack-category metrics + per-class recall table
  Section 4  Global SHAP feature bar chart
  Section 5  Per-flow lookup with top-five SHAP features"""

CODE_SNIPPET = """Row-count inference in scripts/verify_split.py:
  EXPECTED = {\"training\": 175_341, \"testing\": 82_332}
  role = next((r for r, count in EXPECTED.items() if count == n), \"UNKNOWN\")"""

# (before journal, italic journal/volume, after)
REFERENCES = [
    (
        "Aggul, B. (2026). Reliability diagnostics for post-hoc explanations in network intrusion detection: A SHAP–LIME agreement study. ",
        "Frontiers in Big Data, 9",
        ", 1934235. https://doi.org/10.3389/fdata.2026.1934235",
    ),
    (
        "Alam, M. T., Bhusal, D., Nguyen, L., & Rastogi, N. (2024). CTIBench: A benchmark for evaluating LLMs in cyber threat intelligence. ",
        "Advances in Neural Information Processing Systems 37 (NeurIPS 2024)",
        ", 50805–50825. https://arxiv.org/abs/2406.07599",
    ),
    (
        "Alamro, H., Alahmari, S., Nemri, N., Aljebreen, M., Alhashmi, A. A., Alamro, S., Alqazzaz, A., & Al Duhayyim, M. (2025). Enhanced intrusion detection in cybersecurity through dimensionality reduction and explainable artificial intelligence. ",
        "Scientific Reports, 15",
        ", Article 33848. https://doi.org/10.1038/s41598-025-06761-9",
    ),
    (
        "Lundberg, S. M., & Lee, S.-I. (2017). A unified approach to interpreting model predictions. ",
        "Advances in Neural Information Processing Systems 30",
        ", 4765–4774.",
    ),
    (
        "Moustafa, N., & Slay, J. (2015). UNSW-NB15: A comprehensive data set for network intrusion detection systems. ",
        "2015 Military Communications and Information Systems Conference (MilCIS)",
        ", 1–6. https://doi.org/10.1109/MilCIS.2015.7348942",
    ),
    (
        "Moustafa, N., & Slay, J. (2016). The evaluation of network anomaly detection systems: Statistical analysis of the UNSW-NB15 data set and the comparison with the KDD99 data set. ",
        "Information Security Journal: A Global Perspective, 25(1–3)",
        ", 18–31. https://doi.org/10.1080/19393555.2015.1125974",
    ),
]


def md_table(rows):
    out = ["| " + " | ".join(rows[0]) + " |", "|" + "|".join(["---"] * len(rows[0])) + "|"]
    out += ["| " + " | ".join(r) + " |" for r in rows[1:]]
    return "\n".join(out)


def build_docx(path):
    doc = Document()
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(11)
    for line in HEADER:
        p = doc.add_paragraph(line)
        p.paragraph_format.space_after = Pt(0)
    doc.add_paragraph()
    doc.add_heading("Assessment:", level=1)
    for para in PARAS:
        doc.add_paragraph(para)
    doc.add_heading("Supporting Artifacts / Evidence of Progress:", level=1)
    doc.add_paragraph(ARTIFACT_INTRO)
    for title, rows in [
        ("Table 1 — UNSW-NB15 split verification", SPLIT_TABLE),
        ("Table 2 — Binary model comparison", MODEL_TABLE),
        ("Table 3 — XGBoost confusion matrix (20,000-row test subsample)", CONFUSION_TABLE),
        ("Table 4 — Attack-category baseline", MULTI_TABLE),
        ("Table 5 — Initial global SHAP ranking", SHAP_TABLE),
        ("Table 6 — Example per-flow explanation (flow 2, predicted attack)", FLOW_TABLE),
        ("Table 7 — Updated timeline", TIMELINE_TABLE),
    ]:
        doc.add_paragraph(title)
        add_table(doc, rows)
    doc.add_paragraph(WIREFRAME)
    doc.add_paragraph(CODE_SNIPPET)
    doc.add_heading("References:", level=1)
    for before, italic, after in REFERENCES:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Pt(36)
        p.paragraph_format.first_line_indent = Pt(-36)
        p.add_run(before)
        p.add_run(italic).italic = True
        p.add_run(after)
    doc.save(path)


def build_md(path):
    lines = ["\n".join(HEADER), "", "## Assessment:", ""] + PARAS
    lines += ["", "## Supporting Artifacts / Evidence of Progress:", "", ARTIFACT_INTRO, ""]
    for title, rows in [
        ("Table 1 — UNSW-NB15 split verification", SPLIT_TABLE),
        ("Table 2 — Binary model comparison", MODEL_TABLE),
        ("Table 3 — XGBoost confusion matrix", CONFUSION_TABLE),
        ("Table 4 — Attack-category baseline", MULTI_TABLE),
        ("Table 5 — Initial global SHAP ranking", SHAP_TABLE),
        ("Table 6 — Example per-flow explanation", FLOW_TABLE),
        ("Table 7 — Updated timeline", TIMELINE_TABLE),
    ]:
        lines += ["", f"**{title}**", "", md_table(rows)]
    lines += ["", WIREFRAME, "", CODE_SNIPPET, "", "## References:", ""]
    lines += [before + "*" + italic + "*" + after for before, italic, after in REFERENCES]
    path.write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    build_docx(DEST / "Perumalla - Assessment #8 - HYBRID.docx")
    build_md(DEST / "Perumalla - Assessment #8 - HYBRID.md")
    print("Wrote hybrid assessment to", DEST)
