"""Check that every number claimed in the README still matches outputs/."""

import csv
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
README = (ROOT / "README.md").read_text(encoding="utf-8")

EXPECTED = [
    "final_eval.json",
    "shap_reliability.json",
    "final_threshold_sweep.csv",
    "final_multiclass_recall.csv",
    "final_multiclass_metrics.csv",
    "split_verification.csv",
    "example_explanations.csv",
    "shap_top_features.csv",
    "model_metrics.csv",
    "dashboard_full.png",
]


def load_csv(name):
    with (OUT / name).open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


class TestFiles(unittest.TestCase):
    def test_artifacts_exist(self):
        for name in EXPECTED:
            path = OUT / name
            self.assertTrue(path.is_file(), name)
            self.assertGreater(path.stat().st_size, 0, name)

    def test_scripts_compile(self):
        for path in list((ROOT / "scripts").glob("*.py")) + [ROOT / "app.py"]:
            compile(path.read_text(encoding="utf-8"), str(path), "exec")


class TestREADMEAgainstOutputs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.final = json.loads((OUT / "final_eval.json").read_text())
        cls.shap = json.loads((OUT / "shap_reliability.json").read_text())

    def test_binary_operating_point(self):
        b = self.final["binary_full"]
        for text in [
            f"{b['threshold']:.2f}",
            f"{b['f1']:.4f}",
            f"{b['precision']:.4f}",
            f"{b['recall']:.4f}",
            f"{b['fpr'] * 100:.2f}%",
        ]:
            self.assertIn(text, README)

    def test_nine_class(self):
        m = self.final["nine_class"]
        self.assertIn(f"{m['macro_f1']:.4f}", README)
        metrics = load_csv("final_multiclass_metrics.csv")[0]
        self.assertIn(f"{float(metrics['accuracy']):.4f}", README)
        # The recall table lists the eight categories with non-trivial recall.
        block = README.split("Nine-class attack-category model", 1)[1].split("Robustness:", 1)[0]
        found = {
            name: float(value)
            for name, value in re.findall(r"\|\s*([A-Za-z]+)\s*\|\s*(\d\.\d{3})\s*(?=\|)", block)
        }
        self.assertEqual(len(found), 8)
        for name, value in found.items():
            self.assertIn(name, m["per_class_recall"])
            self.assertEqual(f"{m['per_class_recall'][name]['recall']:.3f}", f"{value:.3f}")

    def test_robustness(self):
        r = self.final["robustness"]
        self.assertIn(f"{r['perturbed_f1']:.4f}", README)
        self.assertIn(f"{r['drop_pp']:.2f} percentage point", README)
        self.assertEqual(r["passes_10pp"], True)

    def test_shap_faithfulness(self):
        f = self.shap["faithfulness"]
        self.assertEqual(f["flows"], 300)
        for text in [
            f"{f['mean_delta_topk']:.3f}",
            f"{f['mean_delta_random']:.3f}",
            f"{f['ratio_topk_to_random']:.0f}x",
            f"{f['share_flows_topk_beats_random'] * 100:.1f}%",
        ]:
            self.assertIn(text, README)

    def test_shap_stability(self):
        s = self.shap["stability"]
        self.assertIn(f"{s['mean_spearman']:.3f}", README)
        self.assertIn(f"{s['min_spearman']:.3f}", README)
        self.assertIn(f"{s['mean_top10_overlap']:.0f} of 10", README)
        acc = [s["baseline_full_test_accuracy"]] + [r["full_test_accuracy"] for r in s["runs"]]
        self.assertIn(f"{min(acc):.4f} to {max(acc):.4f}", README)


class TestArtifacts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.final = json.loads((OUT / "final_eval.json").read_text())
        cls.shap = json.loads((OUT / "shap_reliability.json").read_text())

    def test_sweep_operating_point(self):
        rows = load_csv("final_threshold_sweep.csv")
        thresholds = [float(r["threshold"]) for r in rows]
        self.assertEqual(thresholds, sorted(thresholds))
        self.assertEqual(len(set(thresholds)), len(thresholds))
        b = self.final["binary_full"]
        hit = [r for r in rows if abs(float(r["threshold"]) - b["threshold"]) < 1e-9]
        self.assertEqual(len(hit), 1)
        for key in ("f1", "fpr", "precision", "recall"):
            self.assertAlmostEqual(float(hit[0][key]), b[key], places=9)

    def test_sweep_bounds(self):
        for row in load_csv("final_threshold_sweep.csv"):
            for key in ("fpr", "f1", "precision", "recall"):
                value = float(row[key])
                self.assertGreaterEqual(value, 0.0)
                self.assertLessEqual(value, 1.0)
            p, r = float(row["precision"]), float(row["recall"])
            if p + r > 0:
                self.assertAlmostEqual(float(row["f1"]), 2 * p * r / (p + r), places=6)

    def test_split_verification(self):
        rows = {r["downloaded_as"]: r for r in load_csv("split_verification.csv")}
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows["UNSW_NB15_testing-set.csv"]["rows"], "175341")
        self.assertEqual(rows["UNSW_NB15_testing-set.csv"]["inferred_role"], "training")
        self.assertEqual(rows["UNSW_NB15_training-set.csv"]["rows"], "82332")
        self.assertEqual(rows["UNSW_NB15_training-set.csv"]["inferred_role"], "testing")

    def test_example_explanations(self):
        rows = load_csv("example_explanations.csv")
        flows = sorted({r["flow"] for r in rows})
        self.assertEqual(len(flows), 5)
        for flow in flows:
            mine = [r for r in rows if r["flow"] == flow]
            self.assertEqual([r["rank"] for r in mine], ["1", "2", "3", "4", "5"])
            shap = [abs(float(r["shap_value"])) for r in mine]
            self.assertEqual(shap, sorted(shap, reverse=True))

    def test_shap_by_flow_matches_summary(self):
        rows = load_csv("shap_reliability_by_flow.csv")
        self.assertEqual(len(rows), 300)
        d = self.shap["faithfulness"]
        topk = sum(float(r["delta_topk"]) for r in rows) / len(rows)
        self.assertAlmostEqual(topk, d["mean_delta_topk"], places=6)
        share = sum(r["topk_beats_random"] == "True" for r in rows) / len(rows)
        self.assertAlmostEqual(share, d["share_flows_topk_beats_random"], places=6)


if __name__ == "__main__":
    unittest.main()
