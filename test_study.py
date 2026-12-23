import hashlib
import itertools
import json
import unittest
from pathlib import Path

from study import FEATURES, at_budget, evaluate, partitions, read_customers
from timing import leakage_demo

ROOT = Path(__file__).resolve().parent
CSV = (ROOT / "customers.csv").read_text(encoding="utf-8-sig")
DATA = json.loads(
    (ROOT / "data.js").read_text(encoding="utf-8").split(" = ", 1)[1].strip()[:-1]
)


class TestStudy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = read_customers(CSV)
        cls.subsets = partitions(cls.rows)

    def test_source(self):
        self.assertEqual(hashlib.sha256(CSV.encode()).hexdigest(), DATA["source"])
        self.assertEqual(len(self.rows), 3150)
        self.assertEqual(sum(r["Churn"] for r in self.rows), 495)

    def test_no_identical_profiles_straddle_splits(self):
        self.assertFalse(
            set(FEATURES) & {"Churn", "Status", "Age", "Age Group", "Customer Value"}
        )
        seen = set()
        for ids in self.subsets.values():
            keys = {tuple(self.rows[i][k] for k in FEATURES) for i in ids}
            self.assertFalse(keys & seen)
            seen |= keys
        self.assertEqual(len(seen), 2785)
        self.assertEqual(sum(map(len, self.subsets.values())), 3150)

    def test_label_independent_split(self):
        flipped = [dict(r, Churn=1 - r["Churn"]) for r in self.rows]
        for name, ix in partitions(flipped).items():
            self.assertListEqual(ix.tolist(), self.subsets[name].tolist())

    def test_curves(self):
        for model in DATA["models"].values():
            curve = model["hits"]
            self.assertEqual((len(curve), curve[0], curve[-1]), (628, 0, 96))
            self.assertTrue(all(b - a in (0, 1) for a, b in itertools.pairwise(curve)))
            with self.assertRaises(ValueError):
                at_budget(model, 627, 96, 0)

    def test_replay(self):
        actual = evaluate(self.rows)
        self.assertEqual(actual["chosen"], DATA["chosen"])
        for name, report in actual["models"].items():
            self.assertEqual(report["hits"][63], DATA["models"][name]["hits"][63])
            self.assertAlmostEqual(report["ap"], DATA["models"][name]["ap"], places=4)

    def test_transcript_leak(self):
        experiment = leakage_demo()
        self.assertGreater(experiment["includes_outcome"], experiment["first_three"])
