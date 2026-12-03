"""Generate the revised Assessment #8 as .docx and .md."""

from pathlib import Path

from docx import Document
from docx.shared import Pt

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT.parent

HEADER = [
    "Assessment #8",
    "Name: Rohan Perumalla",
    "ISM I",
    "Date: November 30, 2026",
    "Subject: Original Work Assessment #1",
]

ASSESSMENT = """This assessment documents the progress of my Original Work (OW) prototype rather than repeating a traditional literature review. The OW target remains an explainable, machine-learning-based network intrusion detection system (NIDS) with an interactive Streamlit dashboard for Tier 1 and Tier 2 SOC analysts. My proposal set a December 18 release, but the current OW guidelines require completion by December 17, so I have compressed the final buffer by one day and now treat December 17 as the hard deadline.

Since the previous assessment, I have moved from planning into building. First, I created a Python repository with a requirements.txt file and a virtual environment, then downloaded the UNSW-NB15 CSV files (Moustafa & Slay, 2015, 2016). Before training anything, I wrote verify_split.py to identify the real train/test partitions by row count instead of filename. This was a direct response to Aggul (2026), who warns that public UNSW-NB15 repositories sometimes swap the training and testing files. The verification confirmed that the file named testing-set.csv actually contained 175,341 rows (training) and the file named training-set.csv contained 82,332 rows (testing). I saved correctly labeled copies to data/processed/ and recorded the label distributions: 56,000 normal and 119,341 attack rows in training, and 37,000 normal and 45,332 attack rows in testing. This is my first concrete build artifact.

Next, I built train_baseline.py, which takes a stratified 40,000-row training subsample and a stratified 20,000-row testing subsample, drops the id and attack_cat fields for the binary task, one-hot encodes proto, service, and state, imputes numeric medians, and standardizes the data into 191 encoded features. I then trained Logistic Regression, Random Forest, and XGBoost and saved the results to outputs/model_metrics.csv. XGBoost was the strongest binary model by F1 (0.891), with a ROC AUC of 0.981 and recall of 0.986, but its false-positive rate was 0.280. That misses the proposal target of 5% or lower and shows that high recall is not the same as analyst-useful performance. The Random Forest attack-category model reached 0.761 accuracy but only 0.466 macro-F1, with Worms recall at 0.091 and Analysis recall at 0.047. These numbers are useful because they expose exactly the failure mode Alam et al. (2024) describe: a single aggregate score hides weak performance on the cases that matter most.

I also generated an initial SHAP layer using Lundberg and Lee's (2017) method on 200 test flows. The global ranking puts sttl, sbytes, ct_dst_sport_ltm, ct_state_ttl, and smean at the top, and five per-flow explanations are saved in outputs/example_explanations.csv. Aggul (2026) changed how I interpret this step: I no longer treat a SHAP plot as automatic proof that an analyst can audit the model. The explanation layer still needs the agreement, seed-stability, and feature-perturbation checks Aggul (2026) recommends before I can claim the dashboard is trustworthy.

Comparing this progress to my proposal schedule, the November 4–10 environment/repository/download phase and the November 11–17 preprocessing phase are complete, and I have already begun the November 18–24 model-comparison phase. The November 25–December 1 SHAP phase is partially complete because plots exist but reliability tests do not. The December 2–8 dashboard and December 9–15 integration phases remain open. Because the guidelines require completion by December 17, I updated the remaining timeline as follows: December 1–3, add threshold tuning/class weighting and run feature-perturbation faithfulness tests; December 4–7, finish the Streamlit metrics table, confusion matrices, SHAP charts, and flow lookup; December 8–11, run multi-seed stability checks and improve rare-category recall; December 12–14, integrate everything, write the README, and capture screenshots; December 15–17, final testing, fixes, and release. No surveys or human-subject data are involved, so no ethics forms are needed.

The main remaining tasks are (1) reduce the false-positive rate without destroying recall, (2) validate SHAP explanations with the three checks from Aggul (2026), (3) improve macro-F1 for the rare UNSW-NB15 attack categories, (4) complete the dashboard, and (5) package the project for one-command setup. Alamro et al. (2025) support my focus on explanations for analysts, while Alam et al. (2024) justify evaluating accuracy, cost, and stability as separate dimensions. My next assessment will document the final December 17 release with updated metrics and screenshots."""

ARTIFACT_INTRO = """The following artifacts come from the baseline I set up and ran in the ow-nids-baseline repository. Every number below is saved in outputs/*.csv; screenshots can be captured by running streamlit run app.py. The Kami-annotated recent source is Aggul (2026), which directly shapes the validation pipeline. [Insert your Kami annotated Aggul (2026) link here before submission.]"""

SPLIT_TABLE = [
    ["Downloaded file", "Rows", "Inferred role", "Label 0", "Label 1"],
    ["UNSW_NB15_testing-set.csv", "175,341", "training", "56,000", "119,341"],
    ["UNSW_NB15_training-set.csv", "82,332", "testing", "37,000", "45,332"],
]

MODEL_TABLE = [
    ["Model", "Train (s)", "Accuracy", "Precision", "Recall", "F1", "FPR", "ROC AUC"],
    ["Logistic Regression", "0.371", "0.808", "0.752", "0.973", "0.848", "0.394", "0.956"],
    ["Random Forest", "0.413", "0.865", "0.809", "0.987", "0.889", "0.286", "0.979"],
    ["XGBoost", "0.321", "0.867", "0.812", "0.986", "0.891", "0.280", "0.981"],
]

MULTI_TABLE = [
    ["Metric", "Value", "Target from proposal", "Status"],
    ["Attack-category accuracy", "0.761", "—", "Baseline recorded"],
    ["Attack-category macro-F1", "0.466", "0.80", "Below target"],
    ["Worms recall", "0.091", "—", "Rare-class weakness"],
    ["Analysis recall", "0.047", "—", "Rare-class weakness"],
]

SHAP_TABLE = [
    ["Rank", "Feature", "Mean |SHAP|"],
    ["1", "sttl", "3.194"],
    ["2", "sbytes", "0.682"],
    ["3", "ct_dst_sport_ltm", "0.516"],
    ["4", "ct_state_ttl", "0.399"],
    ["5", "smean", "0.353"],
]

TIMELINE_TABLE = [
    ["Date", "Task", "Status / evidence"],
    ["Nov 4–10", "Environment, repo, UNSW-NB15 download", "Complete: .venv, requirements.txt, raw CSVs"],
    ["Nov 11–17", "Preprocess and verify split", "Complete: split_verification.csv, processed CSVs"],
    ["Nov 18–24", "Train and compare LR / RF / XGBoost", "Started: model_metrics.csv (real metrics above)"],
    ["Nov 25–Dec 1", "SHAP + reliability tests", "Partial: SHAP plots done; faithfulness tests pending"],
    ["Dec 1–3", "Threshold tuning + feature perturbation", "Remaining"],
    ["Dec 4–7", "Finish Streamlit dashboard", "Remaining: app.py skeleton exists"],
    ["Dec 8–11", "Multi-seed stability + rare-class recall", "Remaining"],
    ["Dec 12–14", "Integrate, README, screenshots", "Remaining"],
    ["Dec 15–17", "Final testing and release", "Remaining: hard deadline"],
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

REFERENCES = [
    "Aggul, B. (2026). Reliability diagnostics for post-hoc explanations in network intrusion detection: A SHAP–LIME agreement study. Frontiers in Big Data, 9, 1934235. https://doi.org/10.3389/fdata.2026.1934235",
    "Alam, M. T., Bhusal, D., Nguyen, L., & Rastogi, N. (2024). CTIBench: A benchmark for evaluating LLMs in cyber threat intelligence. Advances in Neural Information Processing Systems 37 (NeurIPS 2024), 50805–50825. https://arxiv.org/abs/2406.07599",
    "Alamro, H., Alahmari, S., Nemri, N., Aljebreen, M., Alhashmi, A. A., Alamro, S., Alqazzaz, A., & Al Duhayyim, M. (2025). Enhanced intrusion detection in cybersecurity through dimensionality reduction and explainable artificial intelligence. Scientific Reports, 15, Article 33848. https://doi.org/10.1038/s41598-025-06761-9",
    "Lundberg, S. M., & Lee, S.-I. (2017). A unified approach to interpreting model predictions. Advances in Neural Information Processing Systems 30, 4765–4774.",
    "Moustafa, N., & Slay, J. (2015). UNSW-NB15: A comprehensive data set for network intrusion detection systems. 2015 Military Communications and Information Systems Conference (MilCIS), 1–6. https://doi.org/10.1109/MilCIS.2015.7348942",
    "Moustafa, N., & Slay, J. (2016). The evaluation of network anomaly detection systems: Statistical analysis of the UNSW-NB15 data set and the comparison with the KDD99 data set. Information Security Journal: A Global Perspective, 25(1–3), 18–31. https://doi.org/10.1080/19393555.2015.1125974",
]


def add_table(doc, rows):
    table = doc.add_table(rows=len(rows), cols=len(rows[0]))
    table.style = "Table Grid"
    for i, row in enumerate(rows):
        for j, value in enumerate(row):
            cell = table.cell(i, j)
            cell.text = value
            for paragraph in cell.paragraphs:
                for run in paragraph.runs:
                    run.font.size = Pt(9)
                    if i == 0:
                        run.bold = True


def build_docx(path):
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)

    for line in HEADER:
        p = doc.add_paragraph(line)
        p.paragraph_format.space_after = Pt(0)

    doc.add_paragraph()
    doc.add_heading("Assessment:", level=1)
    for para in ASSESSMENT.split("\n\n"):
        doc.add_paragraph(para)

    doc.add_heading("Supporting Artifacts / Evidence of Progress:", level=1)
    doc.add_paragraph(ARTIFACT_INTRO)
    doc.add_paragraph("Table 1 — UNSW-NB15 split verification")
    add_table(doc, SPLIT_TABLE)
    doc.add_paragraph("Table 2 — Binary model comparison on the 20,000-row test subsample")
    add_table(doc, MODEL_TABLE)
    doc.add_paragraph("Table 3 — Attack-category baseline and proposal targets")
    add_table(doc, MULTI_TABLE)
    doc.add_paragraph("Table 4 — Initial global SHAP ranking (XGBoost, 200 flows)")
    add_table(doc, SHAP_TABLE)
    doc.add_paragraph("Table 5 — Updated timeline to December 17")
    add_table(doc, TIMELINE_TABLE)
    doc.add_paragraph(WIREFRAME)
    doc.add_paragraph(CODE_SNIPPET)

    doc.add_heading("References:", level=1)
    for ref in REFERENCES:
        p = doc.add_paragraph(ref)
        p.paragraph_format.left_indent = Pt(0)
    doc.save(path)


def build_md(path):
    lines = ["\n".join(HEADER), "", "## Assessment:", ""]
    lines += ASSESSMENT.split("\n\n")
    lines += ["", "## Supporting Artifacts / Evidence of Progress:", "", ARTIFACT_INTRO, ""]

    def md_table(rows):
        out = ["| " + " | ".join(rows[0]) + " |", "|" + "|".join(["---"] * len(rows[0])) + "|"]
        out += ["| " + " | ".join(r) + " |" for r in rows[1:]]
        return "\n".join(out)

    for title, rows in [
        ("Table 1 — UNSW-NB15 split verification", SPLIT_TABLE),
        ("Table 2 — Binary model comparison", MODEL_TABLE),
        ("Table 3 — Attack-category baseline", MULTI_TABLE),
        ("Table 4 — Initial global SHAP ranking", SHAP_TABLE),
        ("Table 5 — Updated timeline", TIMELINE_TABLE),
    ]:
        lines += ["", f"**{title}**", "", md_table(rows)]
    lines += ["", WIREFRAME, "", CODE_SNIPPET, "", "## References:", ""]
    lines += REFERENCES
    path.write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    build_docx(DEST / "Perumalla - Assessment #8 - REVISED.docx")
    build_md(DEST / "Perumalla - Assessment #8 - REVISED.md")
    print("Wrote revised assessment to", DEST)
