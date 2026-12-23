"""Extract part outlines from the OpenDesk cutting files (DXF). Through cuts only; pockets are ignored."""
import ezdxf, glob, json, re, numpy as np
from ezdxf import path
from shapely.geometry import Polygon
from shapely import affinity
SRC = {'C': ('Chair', 'Slim Chair v3.0.0', 'REG_SCH*', 18), 'T': ('Table', 'Hot Desk v1.1.1', 'UTI_HTD*', 18), 'S': ('Bookshelf', 'Fin Bookshelf v3.1.1', 'FIN_FBK*', 12)}
def closed(e):
    p = [(q.x, q.y) for q in path.make_path(e).flattening(.1)]; return Polygon(p).buffer(0) if len(p) > 3 else None
def key(g):
    h = [g.length, g.area]+sorted([g.minimum_rotated_rectangle.length]); return h
out = {}; lay = {}
if __name__ == '__main__':
    for k, (n, src, pat, th) in SRC.items():
        P = []; sheets = []
        for f in sorted(glob.glob('data/opendesk/'+pat)):
            O, H = [], []
            for e in ezdxf.readfile(f).modelspace():
                l = e.dxf.layer.replace('_000', '.000')
                if e.dxftype() not in ('LWPOLYLINE', 'POLYLINE', 'CIRCLE'): continue
                if 'CUT-OUTSIDE' in l: t = O
                elif 'CUT-INSIDE' in l: t = H
                elif 'HOLE' in l and re.search(r'DIAM_(\d+)', l) and int(re.search(r'DIAM_(\d+)', l).group(1)) >= th: t = H
                else: continue
                g = closed(e)
                if g is not None and g.area > 5: t.append(g)
            print(k, f[14:34], 'outside', len(O), 'inside', len(H), 'x split', sorted(round(g.bounds[0]) for g in O)[::6])
            O = [g for g in O if g.bounds[0] < 2200]; H = [g for g in H if g.bounds[0] < 2200]                 # the file repeats the sheet (annotated copy)
            O = [g for g in O if not any(o is not g and o.contains(g.representative_point()) and o.area > g.area and o.buffer(1).contains(g) and False for o in O)]
            pp = []
            for o in O:
                hs = [h for h in H if o.contains(h.representative_point())]; pp.append(Polygon(o.exterior, [h.exterior for h in hs]))
            P += pp; sheets.append(pp)
        types = []
        for g in P:
            for t in types:
                if abs(t['g'].area-g.area) < 2 and abs(t['g'].length-g.length) < 2 and len(t['g'].interiors) == len(g.interiors): t['n'] += 1; break
            else: types.append(dict(g=g, n=1))
        for t in types:
            g = t['g'].simplify(.1); b = g.bounds; g = affinity.translate(g, -b[0], -b[1]); t['p'] = g; print('   n', t['n'], [round(x) for x in g.bounds[2:]], 'A', round(g.area), 'v', len(g.exterior.coords), 'holes', len(g.interiors), 'convexity %.2f rect %.2f' % (g.area/g.convex_hull.area, Polygon(g.exterior).area/g.minimum_rotated_rectangle.area))
        out[k] = dict(name=n, source=src, parts=[dict(demand=t['n'], exterior=[list(q) for q in t['p'].exterior.coords[:-1]], holes=[[list(q) for q in r.coords[:-1]] for r in t['p'].interiors]) for t in types])
        lay[k] = [[dict(exterior=[list(q) for q in g.exterior.coords[:-1]], holes=[[list(q) for q in r.coords[:-1]] for r in g.interiors]) for g in s] for s in sheets]
    json.dump(out, open('data/opendesk_parts.json', 'w')); json.dump(lay, open('data/opendesk_layouts.json', 'w'))
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    f, ax = plt.subplots(4, 1, figsize=(16, 22)); A = [(k, i, s) for k in lay for i, s in enumerate(lay[k])]
    for a, (k, i, s) in zip(ax, A):
        for g in s:
            q = np.array(g['exterior']+[g['exterior'][0]]); a.plot(q[:, 1], q[:, 0], lw=.8)
            for h in g['holes']: q = np.array(h+[h[0]]); a.plot(q[:, 1], q[:, 0], 'r', lw=.6)
        a.set_aspect('equal'); a.set_title(f'{k} {i} {len(s)}')
    f.savefig('/tmp/ex.png', dpi=60, bbox_inches='tight')
