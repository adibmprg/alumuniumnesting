import core, pandas as pd, run_products as rp
from shapely.geometry import Polygon
o = []
for k in core.CAT:
    I = core.load(k); d = []
    for it in I['items']:
        b = Polygon(it['pts']).bounds; d += [(b[2]-b[0], b[3]-b[1], 0)]*it['demand']
    d = [(w, h, n) for n, (w, h, _) in enumerate(d)]; A = core.total_area(I); sc = rp.pack_rects(d, I['W'], 60000, 1.0, 1); o.append(dict(inst=k, method='BB-maxrects', util=A/(I['W']*sc[0]))); print(o[-1])
pd.DataFrame(o).to_csv('results/benchmark_bb_maxrects.csv', index=False)
