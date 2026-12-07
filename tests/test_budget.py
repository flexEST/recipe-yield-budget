from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from budget import plan

BASE = Path(__file__).resolve().parents[1]
DEMO = json.loads((BASE / "examples/lunch.json").read_text())


class BudgetTest(unittest.TestCase):
    def test_aggregate_scaled_recipes(self):
        result = plan(DEMO)
        carrots, yogurt = result["ingredients"]
        self.assertEqual(carrots["usable_needed"], "46/25")
        self.assertEqual(yogurt["usable_needed"], "315")
        self.assertEqual(result["cost_minor"], 880)

    def test_stock_then_whole_packs(self):
        carrots = plan(DEMO)["ingredients"][0]
        self.assertEqual((carrots["packs"], carrots["raw_to_purchase"], carrots["raw_needed"]),
                         (2, "3", "23/10"))

    def test_separate_loss_from_unprepped_leftover(self):
        row = plan(DEMO)["ingredients"][0]
        self.assertEqual((row["raw_waste_from_prep"], row["raw_left_unprepped"],
                          row["potential_usable_left"]), ("23/50", "19/20", "19/25"))

    def test_stock_covers_all_need(self):
        doc = deepcopy(DEMO)
        doc["market"]["carrots"]["stock_raw"] = "2.3"
        row = plan(doc)["ingredients"][0]
        self.assertEqual((row["packs"], row["raw_left_unprepped"]), (0, "0"))

    def test_no_extra_pack_on_exact_boundary(self):
        doc = deepcopy(DEMO)
        doc["market"]["carrots"]["pack"] = "2.05"
        self.assertEqual(plan(doc)["ingredients"][0]["packs"], 1)

    def test_unlike_units_rejected(self):
        doc = deepcopy(DEMO)
        doc["market"]["carrots"]["unit"] = "ml"
        with self.assertRaisesRegex(ValueError, "incompatible"):
            plan(doc)

    def test_disallows_wrong_yield_and_fractional_price(self):
        for key, value in [("yield_percent", "101"), ("yield_percent", 0),
                           ("pack_cost_minor", "3.1"), ("pack", 0)]:
            with self.subTest(key=key, value=value):
                doc = deepcopy(DEMO)
                doc["market"]["carrots"][key] = value
                with self.assertRaises(ValueError):
                    plan(doc)

    def test_rejects_lossy_numeric_input(self):
        doc = deepcopy(DEMO)
        doc["market"]["carrots"]["pack"] = 1.5
        with self.assertRaisesRegex(ValueError, "decimal string"):
            plan(doc)

    def test_cli_demo(self):
        p = subprocess.run([sys.executable, "budget.py", "examples/lunch.json"], cwd=BASE,
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(json.loads(p.stdout), plan(DEMO))

    def test_cli_duplicate_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "duplicate.json"
            file.write_text('{"market":{},"market":{}}', encoding="utf-8")
            p = subprocess.run([sys.executable, "budget.py", str(file)], cwd=BASE,
                               capture_output=True, text=True)
        self.assertEqual((p.returncode, p.stdout), (2, ""))
        self.assertIn("duplicate key", p.stderr)
