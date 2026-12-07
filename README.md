# Recipe Yield Budget

Plan whole-pack purchases across a batch of scaled recipes. Combine ingredient demand
before rounding; account for trim/cooking yield and raw stock, and keep prep loss
separate from unprepped leftovers. No dependencies or network.

```sh
python3 budget.py examples/lunch.json
python3 -m unittest discover -s tests
```

For the synthetic lunch order, 1.84 kg usable carrots require 2.3 kg raw. After
0.25 kg raw stock, buy two 1.5 kg packs. The plan shows 0.46 kg prep loss,
0.95 kg raw carrots left unprepped, and 0.76 kg potentially usable from those leftovers.
One yogurt pack puts the purchase total at 880 minor currency units.

## Format

- Each recipe gives `base_portions`, scaled `portions`, and `ingredients` of
  `name`, `quantity`, and `unit`; ingredient names match the market keys exactly.
- Each used market item specifies its purchasing `unit`, `pack` size,
  `yield_percent` (over zero and at most 100), and integer `pack_cost_minor`.
  Optional `stock_raw` defaults to zero. All prices must use the same currency.
- Use integers or quoted decimals, not JSON decimal numbers. Mass units
  `mg/g/kg` and volume units `ml/l` convert within their dimensions; `each`
  is count only. No guessed densities or substitutions.
- Quantities in the JSON report are exact strings (e.g. `"23/10"` means 2.3).
  One fixed pack size and a single yield estimate per ingredient are assumed.
  Potentials are not extra prep waste until used. The planner cannot infer realistic
  yield or actual inventory and does not modify input files.

Exit `0` on success, `2` on invalid input. MIT licensed.
