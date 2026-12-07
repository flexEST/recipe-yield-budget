"""Plan kitchen ingredient purchases without rounding intermediate quantities."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import re
import sys

UNITS = {"mg": ("mass", ".001"), "g": ("mass", "1"), "kg": ("mass", "1000"),
         "ml": ("volume", "1"), "l": ("volume", "1000"), "each": ("count", "1")}


def exact(x, label, minimum=0):
    if not isinstance(x, (str, int)) or isinstance(x, bool) or not re.fullmatch(
        r"[0-9]{1,18}(?:\.[0-9]{1,12})?", str(x)
    ):
        raise ValueError(f"{label}: use a nonnegative integer or decimal string")
    n = Fraction(x)
    if n < minimum:
        raise ValueError(f"{label}: minimum is {minimum}")
    return n


def positive(x, label):
    n = exact(x, label)
    if not n:
        raise ValueError(f"{label}: must be positive")
    return n


def unique_json(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise ValueError(f"duplicate key: {k}")
        result[k] = v
    return result


def plan(doc):
    market = doc["market"]
    if not isinstance(market, dict):
        raise ValueError("market must be an object")
    totals = {}
    jobs = doc["recipes"]
    if not isinstance(jobs, list) or not jobs:
        raise ValueError("recipes must be a nonempty array")
    for job in jobs:
        scale = positive(job["portions"], "portions") / positive(job["base_portions"], "base portions")
        for item in job["ingredients"]:
            name = item["name"]
            if name not in market:
                raise ValueError(f"no pack for {name}")
            dim, sf = UNITS[item["unit"]]
            target_dim, tf = UNITS[market[name]["unit"]]
            if dim != target_dim:
                raise ValueError(f"incompatible units for {name}")
            amount = positive(item["quantity"], name) * scale * Fraction(sf) / Fraction(tf)
            totals[name] = totals.get(name, Fraction(0)) + amount
    output = []
    cost = 0
    for name, need in sorted(totals.items()):
        item = market[name]
        pack = positive(item["pack"], f"{name} pack")
        usable = positive(item["yield_percent"], f"{name} yield") / 100
        if usable > 1:
            raise ValueError(f"{name}: yield_percent exceeds 100")
        price = exact(item["pack_cost_minor"], f"{name} pack cost")
        if price.denominator != 1:
            raise ValueError(f"{name}: pack_cost_minor must be an integer")
        stock = exact(item.get("stock_raw", 0), f"{name} stock")
        required_raw = need / usable
        to_buy = max(Fraction(0), required_raw - stock)
        ratio = to_buy / pack
        packs = -(-ratio.numerator // ratio.denominator)
        purchase = packs * pack
        raw_left = stock + purchase - required_raw
        line_cost = packs * int(price)
        cost += line_cost
        output.append({"ingredient": name, "unit": item["unit"], "packs": packs,
                       "cost_minor": line_cost, "usable_needed": str(need),
                       "raw_needed": str(required_raw), "raw_to_purchase": str(purchase),
                       "raw_waste_from_prep": str(required_raw - need),
                       "raw_left_unprepped": str(raw_left),
                       "potential_usable_left": str(raw_left * usable)})
    return {"cost_minor": cost, "ingredients": output}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    args = parser.parse_args()
    try:
        with args.plan.open(encoding="utf-8") as f:
            doc = json.load(f, object_pairs_hook=unique_json)
        print(json.dumps(plan(doc), ensure_ascii=False, indent=2))
    except (ValueError, TypeError, KeyError, OSError, OverflowError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
