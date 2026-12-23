# Lean nesting of aluminium sheet — simulation on public benchmark instances

Companion repository of the manuscript *"Lean material-waste reduction in aluminium sheet laser cutting: kerf-aware nesting, remnant reuse and scrap valuation on public benchmark instances"* (Asmal\*, Mapparaga, Jannah; Hasanuddin University). The study is **nesting only**: no energy or cutting-time measurement or model.

## What it does
Six public irregular-packing instances (ESICUP `gardeyn1/3/4/5/6/7`, CC0-1.0) are scaled to aluminium sheet widths (1250 / 1500 / 1524 mm, 2 mm thick, 2.70 g/cm³) and nested with
1. **BB-manual** – bounding-box first-fit planner (best of 4 variants), proxy for manual practice;
2. **sparrow 2 s** and 3. **sparrow 15 s** – open-source heuristic via `spyrrow` 0.10.0;

at spacings 0.2 / 1 / 2 / 3 / 5 mm, 90° or free rotation, 2 seeds (162 runs, all validated for containment, overlap and minimum separation). Material accounting, scrap valuation, remnant rule, emissions (IAI factors), common-line upper bound, travel proxy, one-at-a-time sensitivity and a 5000-draw Monte Carlo follow.

## Headline results (spacing 1 mm, 90°)
| | BB-manual | Sparrow 2 s | Sparrow 15 s |
|---|---|---|---|
| Mean strip utilisation | 54.0 % | 76.5 % | 79.4 % |
| Value-added ratio (part/purchased mass) | 39.3 % | – | 57.2 % |

Skeleton scrap −62 … −80 %; net material cost −6.1 … −34.4 % (mean 19.0 %; Monte Carlo P5–P95 12.9–25.0 %). Details: `results/summary.json`, `results/T*.csv`, manuscript.

## Layout
```
src/          core.py (geometry, solvers, metrics)  run_experiments.py  analysis.py  figs.py  build_manuscript.py
data/         instance JSON files (ESICUP/datasets, CC0-1.0, jagua-rs format)
results/      runs.csv, runs_enriched.csv, placements.json, T1–T5 tables, summary.json, mc_saving.npy
figs/         F01–F12 (300 dpi PNG)
manuscript/   manuscript (.docx, .pdf) and cover letter; reformat to the target journal template before submission
docs/         JOURNAL_SHORTLIST.md, ASSUMPTIONS.md
```

## Reproduce
```bash
pip install -r requirements.txt
python src/run_experiments.py   # resumable, ~1–2 h on 2 cores
python src/analysis.py && python src/figs.py && python src/build_manuscript.py
```
Run from the repository root. `build_manuscript.py` reads only `results/` and `figs/`; the manuscript numbers are therefore generated, not typed.

## Declared assumptions (see `docs/ASSUMPTIONS.md`)
Instance units are not stated by the source and are treated as mm after scaling; prices, scrap-resale ratio, remnant credit and minimum spacing are assumptions explored by sensitivity analysis; the strip→sheet conversion lets parts cross sheet boundaries (cut-to-length cost check reported); the common-line value is an upper bound; the baseline is a bounding-box planner, not an observed operator. Public geometry is not job-shop data.

## Licence and credits
Code: MIT. Instances: ESICUP/datasets, CC0-1.0. Solver: sparrow (Gardeyn, Vanden Berghe, Wauters, arXiv:2509.13329), `spyrrow` MIT.
