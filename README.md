# Lean nesting of aluminium household products

Companion repository of *"Lean material-waste reduction in aluminium sheet laser cutting: shape-aware nesting of household products common in Indonesia"* (S. Asmal, A. Mapparaga, F. N. Jannah; Hasanuddin University). Nesting only: no energy, cutting-time or strength data.

## Data
- `data/household_products.json` – six orders (P1 fence/pagar, P2 table/meja, P3 chair/kursi, P4 house number/nomor rumah, P5 wall shelf/rak dinding, P6 mixed), drawn by the authors in `src/products.py`. They are typical in form but are not drawings from a shop.
- `data/gardeyn*.json` – public instances (ESICUP/datasets, CC0-1.0), used as a check.

## Method
1220 × 2440 mm sheets, 2 mm, 5 mm edge margin; no part crosses a sheet. Bounding-box packer (rectpack, best of 84 variants) against the sparrow heuristic (spyrrow 0.10.0; 2 s and 10 s per solve). 132 layouts, all validated.

## Main results (1 mm spacing)
| | Bounding box | Sparrow 2 s | Sparrow 10 s |
|---|---|---|---|
| Mean utilisation | 59.2 % | 72.6 % | 74.7 % |
| Mean net material cost saving | – | 9.3 % | 10.1 % |

Scrap mass −22 to −58 %. A whole sheet is saved only in P3 and P6; in the other orders the gain is a longer remnant and is zero if remnants are sold as scrap.

## Reproduce (from the repository root)
```bash
pip install -r requirements.txt
python src/products.py                                   # part outlines
python src/run_products.py 0 & python src/run_products.py 1; wait   # about 30 min, resumable
python src/analysis_products.py
mkdir -p figs manuscript && python src/figs_products.py && python src/build_v2.py
```
`src/bench_bb.py` and `src/benchmark/` hold the public-instance check (`results/runs.csv`, `results/T*.csv`). Solver results depend on processor speed because the budget is wall-clock time.

## Assumptions
Sheet price 4.5 USD/kg, scrap resale ratio 0.60, remnant credit 0.85, minimum remnant 250 mm; ranges in `src/analysis_products.py`. See `docs/ASSUMPTIONS.md`.

Code: MIT. Digit outlines derive from DejaVu Sans Bold.
