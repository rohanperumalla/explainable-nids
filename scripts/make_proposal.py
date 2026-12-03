"""Generate a revised Original Work Proposal (.docx and .md)."""

from pathlib import Path

from docx import Document
from docx.shared import Pt

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT.parent

COVER = [
    "Original Work Proposal (Revised)",
    "An Explainable Machine Learning-Based Network Intrusion Detection System with an Interactive Analyst Dashboard",
    "",
    "Rohan Perumalla",
    "Independent Study Mentorship, Liberty High School",
    "ISM I",
    "Ms. Courtney Benson",
    "30 November 2026",
]

NOTE = (
    "Revision note: This draft updates the 4 November 2026 proposal to reflect the "
    "validated baseline completed on 30 November 2026 and the December 17 completion "
    "deadline in the current Original Work guidelines. It is a working revision and "
    "does not replace a previously submitted version unless the teacher requests it."
)

S1_PARAS = [
    "Tier 1 and Tier 2 Security Operations Center (SOC) analysts are the first to interact with a network alert. The tools they use increasingly rely on machine learning (ML) to flag malicious traffic, but most models act as black boxes that produce alerts without explaining why (Alamro et al., 2025). To triage an alert, the analyst must open raw logs and reconstruct the story manually, which contributes to alert fatigue and slows response. An analyst can only trust an alert if they can audit a reason behind it. The research gap is that accuracy, explainability, computational cost, and robustness are usually evaluated in separate papers; there is no tested prototype that measures all four on the same traffic (Alam et al., 2024; Alamro et al., 2025).",
    "Since the original proposal, I have moved from planning to a working baseline. I created a Python repository, downloaded UNSW-NB15 (Moustafa & Slay, 2015, 2016), and verified the official split by row count rather than filename because public repositories sometimes swap the training and testing files (Aggul, 2026). I then built a reproducible pipeline that samples 40,000 training and 20,000 testing rows, encodes 191 features, and trains Logistic Regression, Random Forest, and XGBoost. Initial SHAP explanations were generated with Lundberg and Lee's (2017) method on 200 flows. This evidence changes the proposal from a purely hypothetical design into an evidence-backed build with known gaps to close.",
    "My professional interviews reinforce this direction. Dr. Eman Hammad of Texas A&M University–Commerce (RELLIS Campus) emphasized on October 22, 2026, that the integrity and auditability of intelligence matter, and that guardrails should bound black-box actions even when they cannot be fully opened (E. Hammad, personal communication, October 22, 2026). Dr. Izzat Alsmadi of Texas A&M University–San Antonio noted on October 23, 2026, that an ideal detector catches malicious activity without misclassifying legitimate traffic, and that defenders must catch every weakness while an attacker needs only one (I. Alsmadi, personal communication, October 23, 2026). Together, these insights support an integrated prototype that measures both detection quality and explanation reliability.",
    "The revised aim is unchanged in substance but sharper in execution: build an explainable NIDS prototype that evaluates detection performance, explanation validity, computational cost, and stability together on UNSW-NB15, and release it by December 17, 2026.",
]

S2_PARAS = [
    "The final product is a fully functional Python-based NIDS prototype with an interactive Streamlit dashboard. It is organized in the repository ow-nids-baseline with scripts/, data/raw/, data/processed/, outputs/, app.py, requirements.txt, and README.md. Five working parts are planned; the table below records what is already implemented and what remains.",
    "Hardware and software needs are modest: a personal computer with internet access and about 10 GB of free storage (the current baseline uses a 728 MB working copy including the environment). Development uses Python 3.12+, Visual Studio Code, Jupyter Notebook, Git/GitHub, and the libraries scikit-learn, NumPy, pandas, Plotly/Matplotlib, SHAP, and Streamlit in requirements.txt. On macOS, XGBoost requires libomp, which is documented in the README. Data sources are UNSW-NB15, SHAP, and MITRE ATT&CK / NIST publications for background context.",
    "Scope cuts remain intentional. Live network monitoring is excluded because it requires enterprise permissions and adds real risk. Automatic blocking / intrusion prevention is excluded because prevention requires actual network integration. Streaming inference and deep CNN-BiGRU architectures are excluded because training time would threaten the six-week window. These cuts keep the product focused on offline, auditable detection and evaluation.",
]

S2_TABLE = [
    ["Component", "Status", "Evidence / remaining work"],
    ["1. Data pipeline", "Complete", "verify_split.py; 175,341/82,332 row verification; 40k/20k stratified subsample; 191 encoded features"],
    ["2. Classifiers", "Baseline complete", "LR, RF, XGBoost binary; RF nine-class; threshold tuning and class weighting remain"],
    ["3. SHAP layer", "Initial complete", "200-flow XGBoost explanations; agreement/stability/perturbation tests remain"],
    ["4. Evaluation module", "Baseline complete", "Precision, recall, F1, FPR, ROC AUC, confusion matrices, timing, macro-F1, per-class recall"],
    ["5. Dashboard", "Skeleton exists", "app.py has five sections; final charts, flow lookup, and screenshots remain"],
]

S3_PARAS = [
    "The development method remains iterative prototyping. The original November 4–10 environment/repository/download phase and November 11–17 preprocessing phase are complete. The November 18–24 model-comparison phase has produced real baseline metrics, and the November 25–December 1 SHAP phase is partially complete because plots exist but reliability tests do not. The remaining timeline has been compressed to meet the December 17 deadline stated in the current OW guidelines.",
    "There will be no public surveys or human-subject data collection. I contacted professionals through the ISM program for two interviews, both completed in October; no forms are required for those conversations. Evaluation will use the offline UNSW-NB15 test split only.",
]

S3_TABLE = [
    ["Date", "Task", "Status"],
    ["Nov 4–10", "Environment, repo, UNSW-NB15 download", "Complete"],
    ["Nov 11–17", "Preprocess and verify split", "Complete"],
    ["Nov 18–24", "Train and compare LR / RF / XGBoost", "Baseline complete Nov 30"],
    ["Nov 25–Dec 1", "SHAP generation", "Partial: plots done, tests pending"],
    ["Dec 1–3", "Threshold tuning, class weighting, feature-perturbation faithfulness", "Remaining"],
    ["Dec 4–7", "Finish Streamlit dashboard and flow lookup", "Remaining"],
    ["Dec 8–11", "Multi-seed stability checks and rare-category recall improvement", "Remaining"],
    ["Dec 12–14", "Integration, README, one-command setup, screenshots", "Remaining"],
    ["Dec 15–17", "Final testing, fixes, release", "Remaining: hard deadline"],
]

S3_RISKS = [
    "Risk 1 — Full-dataset training exceeds the 30-minute target. The baseline already used a stratified 40,000/20,000 subsample and trained the best model in about 0.32 seconds, so the subsample remains the Plan B and is now the proven default.",
    "Risk 2 — SHAP is slow or unreliable on large samples. Explanations are limited to the best model and 200 flows. Following Aggul (2026), I will add three checks: agreement across explainers, stability across training seeds, and confidence drop when top-ranked features are perturbed versus random features.",
    "Risk 3 — False-positive rate and rare-class recall miss targets. The baseline FPR is 0.280 and nine-class macro-F1 is 0.466, so remaining work includes threshold tuning, class weighting, and per-class recall reporting rather than relying on aggregate scores (Alam et al., 2024).",
    "Risk 4 — A follow-up professional does not respond. The project does not depend on further responses because the two completed interviews and the published sources already establish the real-world need.",
]

S4_PARAS = [
    "The intended recipients are Tier 1 and Tier 2 SOC analysts in enterprise networks, managed security providers, and similar environments where alerts are triaged first. They will reach the product through a public GitHub repository and run it locally with one command and a Streamlit dashboard.",
    "Success will be measured on the verified UNSW-NB15 test subsample. The table compares the baseline actually produced on November 30 with the original proposal targets. The baseline already exceeds the ROC AUC target and nearly reaches the binary F1 target, but it clearly misses the false-positive-rate and nine-class macro-F1 targets. Those gaps define the remaining work rather than being hidden.",
    "Evaluation standards will also include explanation validity. Following Aggul (2026), SHAP output will be checked for agreement across explainers, stability across training seeds, and sensitivity when top features are perturbed; the dashboard will report these checks next to global and per-flow explanations. Per-class recall will be shown so rare categories such as Worms and Shellcode cannot be concealed by majority-class accuracy (Moustafa & Slay, 2015).",
]

S4_TABLE = [
    ["Measure", "Baseline (Nov 30)", "Target", "Status"],
    ["Binary F1", "0.891", "≥ 0.90", "Near target"],
    ["Binary ROC AUC", "0.981", "≥ 0.95", "Met"],
    ["False-positive rate", "0.280", "≤ 0.05", "Missed — tune threshold / weights"],
    ["Nine-class macro-F1", "0.466", "≥ 0.80", "Missed — improve rare classes"],
    ["Worms recall", "0.091", "Report + improve", "Rare-class weakness"],
    ["Analysis recall", "0.047", "Report + improve", "Rare-class weakness"],
    ["SHAP flows viewable", "200 generated", "≥ 100", "Met; faithfulness checks pending"],
    ["Best-model training time", "0.32 s on subsample", "≤ 30 min", "Met"],
    ["Dashboard load time", "Not yet measured", "≤ 10 s", "Pending"],
    ["GitHub release", "Not yet released", "Dec 17, 2026", "Pending"],
]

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

    for line in COVER:
        p = doc.add_paragraph(line)
        p.paragraph_format.space_after = Pt(0)
    doc.add_paragraph()
    doc.add_paragraph(NOTE)
    doc.add_page_break()

    doc.add_heading("Statement of Purpose & Rationale", level=1)
    for para in S1_PARAS:
        doc.add_paragraph(para)

    doc.add_heading("Product Specifications & Deliverables", level=1)
    for para in S2_PARAS:
        doc.add_paragraph(para)
    add_table(doc, S2_TABLE)

    doc.add_heading("Methodology & Implementation Plan", level=1)
    for para in S3_PARAS:
        doc.add_paragraph(para)
    add_table(doc, S3_TABLE)
    doc.add_paragraph()
    for risk in S3_RISKS:
        doc.add_paragraph(risk)

    doc.add_heading("Anticipated Impact & Evaluation Standards", level=1)
    for para in S4_PARAS:
        doc.add_paragraph(para)
    add_table(doc, S4_TABLE)

    doc.add_heading("References", level=1)
    for ref in REFERENCES:
        doc.add_paragraph(ref)
    doc.save(path)


def build_md(path):
    lines = ["\n".join(COVER), "", NOTE, "", "## Statement of Purpose & Rationale", ""]
    lines += S1_PARAS
    lines += ["", "## Product Specifications & Deliverables", ""] + S2_PARAS

    def md_table(rows):
        out = ["| " + " | ".join(rows[0]) + " |", "|" + "|".join(["---"] * len(rows[0])) + "|"]
        out += ["| " + " | ".join(r) + " |" for r in rows[1:]]
        return "\n".join(out)

    lines += ["", md_table(S2_TABLE)]
    lines += ["", "## Methodology & Implementation Plan", ""] + S3_PARAS
    lines += ["", md_table(S3_TABLE), ""] + S3_RISKS
    lines += ["", "## Anticipated Impact & Evaluation Standards", ""] + S4_PARAS
    lines += ["", md_table(S4_TABLE), "", "## References", ""] + REFERENCES
    path.write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    build_docx(DEST / "Perumalla - Original Work Proposal - REVISED.docx")
    build_md(DEST / "Perumalla - Original Work Proposal - REVISED.md")
    print("Wrote revised proposal to", DEST)
