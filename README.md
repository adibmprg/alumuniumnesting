# Lean nesting of laser-cut aluminium furniture

Companion repository of *"A lean manufacturing workflow for reducing material waste in the nesting of laser-cut aluminium furniture"* (S. Asmal, A. Mapparaga, F. N. Jannah; Hasanuddin University). Nesting only: no energy, cutting-time or strength data.

## Data source
Part geometry is taken from published cutting files, not drawn for this study: Slim Chair v3.0.0 (J. Pacheco), Hot Desk v1.1.1 (D. Steiner) and Fin Bookshelf v3.1.1, Opendesk, **CC BY 4.0**, obtained from https://github.com/airfoof/Opendesk. Original DXF files and licence notes: `data/opendesk/`. Changes made: through-cut contours extracted, pockets and blind holes ignored, contours simplified by at most 0.1 mm. The designs are meant for 12 and 18 mm boards.

- `data/opendesk_parts.json`, `data/opendesk_layouts.json`: extracted parts and the published layouts
- `data/orders.json`: orders C (chair), T (table), S (bookshelf), M (mixed); the digit is the batch size, 0 = as published

## Method
1220 x 2440 mm sheets, 2 mm, 5 mm edge margin. Rectangle-based packing (rectpack, best of 84 variants, minimum-area rectangles), published layouts, and the sparrow heuristic (spyrrow 0.10.0, 2 s or 10 s per solve). 132 computed layouts, all verified.

## Main results (1 mm spacing, sparrow 10 s against rectangle-based)
| Product | Net material cost | Scrap |
|---|---|---|
| Chair | -22 to -33 % | -63 to -71 % |
| Table | -29 to -30 % | -75 to -80 % |
| Bookshelf | -2.4 to +0.3 % | -18 to +14 % |
| Mixed batch | -9 to -12 % | -56 to -61 % |

## Reproduce (from the repository root)
```bash
pip install -r requirements.txt
python src/extract_opendesk.py                                  # DXF -> parts
python src/run_orders.py 0 & python src/run_orders.py 1; wait   # about 45 min, resumable
python src/analysis_orders.py && python src/figs_pea.py && python src/build_pea.py
```
`build_pea.py` fills the author template of Production Engineering Archives, which is not redistributed here: save it as `template/PEA_template.docx`.

Solver results depend on processor speed because the budget is wall-clock time.

Code: MIT. Part geometry: CC BY 4.0 (see above). Earlier versions of the study are in the git history.
