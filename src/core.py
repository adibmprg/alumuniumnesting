"""Core: instance loading, layout generators, validation and metrics for aluminium sheet nesting."""
import json, math, time, csv, os, sys
import numpy as np
from shapely.geometry import Polygon, LineString
from shapely import affinity
from shapely.strtree import STRtree
import spyrrow

# ---- instance catalogue: (name, sheet width W [mm], sheet length Ls [mm]) ; scale s = W / strip_height
CAT = {
 'g1': dict(src='gardeyn1', W=1250, Ls=2500),
 'g3': dict(src='gardeyn3', W=1250, Ls=2500),
 'g4': dict(src='gardeyn4', W=1500, Ls=3000),
 'g5': dict(src='gardeyn5', W=1250, Ls=2500),
 'g6': dict(src='gardeyn6', W=1250, Ls=2500),
 'g7': dict(src='gardeyn7', W=1524, Ls=3048),
}
T_MM = 2.0          # sheet thickness [mm]
RHO = 2.70e-6       # density of aluminium [kg/mm3] (2.70 g/cm3)

def load(key, cont=False):
    c = CAT[key]
    d = json.load(open(f"data/{c['src']}{'_c' if cont else ''}.json"))
    s = c['W'] / d['strip_height']
    items = []
    for it in d['items']:
        pts = [(x*s, y*s) for x, y in it['shape']['data']]
        ao = it.get('allowed_orientations')
        items.append(dict(id=str(it['id']), pts=pts, demand=it['demand'], ao=ao))
    return dict(key=key, W=float(c['W']), Ls=float(c['Ls']), scale=s, items=items, cont=cont)

def piece_area(pts): return Polygon(pts).area
def total_area(inst): return sum(piece_area(i['pts'])*i['demand'] for i in inst['items'])
def n_pieces(inst): return sum(i['demand'] for i in inst['items'])
def perim(pts): return Polygon(pts).length

# ---------------- generators ----------------
def run_sparrow(inst, sp, T, seed, workers=2):
    items = [spyrrow.Item(i['id'], i['pts'], i['demand'], i['ao']) for i in inst['items']]
    si = spyrrow.StripPackingInstance(inst['key'], inst['W'], items)
    cfg = spyrrow.StripPackingConfig(total_computation_time=int(T), min_items_separation=float(sp), seed=int(seed), num_workers=workers)
    t0 = time.time(); sol = si.solve(cfg); dt = time.time()-t0
    pl = [(p.id, p.rotation, p.translation[0], p.translation[1]) for p in sol.placed_items]
    return pl, sol.width, dt

def shapes_from_placements(inst, pl):
    base = {i['id']: Polygon(i['pts']) for i in inst['items']}
    out = []
    for pid, rot, tx, ty in pl:
        g = affinity.rotate(base[pid], rot, origin=(0, 0))
        g = affinity.translate(g, tx, ty)
        out.append(g)
    return out

def _bbcol(inst, sp, orient, sortkey):
    W = inst['W']; pcs = []
    for i in inst['items']:
        g = Polygon(i['pts'])
        for k in range(i['demand']):
            cands = []
            for rot in (0, 90):
                r = affinity.rotate(g, rot, origin=(0, 0)); b = r.bounds
                w, h = b[2]-b[0], b[3]-b[1]
                if h <= W: cands.append((w, h, rot, b))
            if orient == 'minx': w, h, rot, b = min(cands, key=lambda c: (c[0], c[1]))
            else: w, h, rot, b = min(cands, key=lambda c: (c[1], c[0]))
            pcs.append(dict(id=i['id'], w=w, h=h, rot=rot, b=b))
    pcs.sort(key=(lambda p: (-p['w'], -p['h'])) if sortkey == 'w' else (lambda p: (-p['h'], -p['w'])))
    cols = []; pl = []; x_next = 0.0
    for p in pcs:
        placed = False
        for c in cols:
            if p['w'] <= c['w'] and c['used'] + p['h'] + (sp if c['used'] > 0 else 0) <= W:
                y0 = c['used'] + (sp if c['used'] > 0 else 0)
                pl.append((p['id'], p['rot'], c['x']-p['b'][0], y0-p['b'][1]))
                c['used'] = y0 + p['h']; placed = True; break
        if not placed:
            c = dict(x=x_next, w=p['w'], used=p['h']); cols.append(c)
            pl.append((p['id'], p['rot'], x_next-p['b'][0], 0-p['b'][1])); x_next += p['w'] + sp
    return pl, max(c['x']+c['w'] for c in cols)

def run_bbcol(inst, sp):
    """Manual-like baseline: bounding boxes (0/90 deg), first-fit columns along the strip.
    The planner tries 4 variants (orientation rule x sort rule) and keeps the shortest (as an operator would)."""
    best = None
    for o in ('minx', 'miny'):
        for k in ('w', 'h'):
            r = _bbcol(inst, sp, o, k)
            if best is None or r[1] < best[1]: best = r
    return best

# ---------------- validation & metrics ----------------
def validate(shapes, W, L, sp, tol=1e-3):
    """containment in [0,L]x[0,W] and pairwise separation >= sp (tolerance tol)."""
    ok_in = all(g.bounds[0] >= -tol and g.bounds[1] >= -tol and g.bounds[2] <= L+tol and g.bounds[3] <= W+tol for g in shapes)
    tree = STRtree(shapes); minsep = 1e9; overlaps = 0
    for i, g in enumerate(shapes):
        for j in tree.query(g.buffer(sp+1.0)):
            if j <= i: continue
            d = g.distance(shapes[j])
            if shapes[j].intersection(g).area > 1e-6: overlaps += 1
            minsep = min(minsep, d)
    return dict(inside=bool(ok_in), overlaps=int(overlaps), minsep=float(minsep), ok=bool(ok_in and overlaps == 0 and minsep >= sp-tol))

def common_line(shapes, sp, eps=0.3):
    """Upper-bound potential of common-line cutting: boundary length within sp+eps of a neighbour
    (counted once per shared edge = half of the summed near-boundary length)."""
    tree = STRtree(shapes); tot = 0.0; npair = 0
    for i, g in enumerate(shapes):
        bi = g.exterior
        for j in tree.query(g.buffer(sp+eps+0.5)):
            if j <= i: continue
            h = shapes[j]
            if g.distance(h) > sp+eps: continue
            a = bi.intersection(h.buffer(sp+eps)).length
            b = h.exterior.intersection(g.buffer(sp+eps)).length
            seg = 0.5*(a+b)
            if seg > 0.5: tot += seg; npair += 1
    return tot, npair

def travel_len(shapes):
    """Rapid-travel proxy: NN + 2-opt tour length between piece pierce points (bottom-left vertex), mm."""
    P = np.array([[g.exterior.coords[0][0], g.exterior.coords[0][1]] for g in shapes])
    n = len(P); D = np.sqrt(((P[:, None, :]-P[None, :, :])**2).sum(-1))
    tour = [int(np.argmin(P[:, 0]))]; left = set(range(n))-{tour[0]}
    while left:
        j = min(left, key=lambda k: D[tour[-1], k]); tour.append(j); left.remove(j)
    improved = True; it = 0
    while improved and it < 30:
        improved = False; it += 1
        for a in range(1, n-1):
            for b in range(a+1, n):
                d_old = D[tour[a-1], tour[a]] + (D[tour[b], tour[(b+1) % n]] if b+1 < n else 0)
                d_new = D[tour[a-1], tour[b]] + (D[tour[a], tour[(b+1) % n]] if b+1 < n else 0)
                if d_new < d_old-1e-9:
                    tour[a:b+1] = tour[a:b+1][::-1]; improved = True
    return float(sum(D[tour[k], tour[k+1]] for k in range(n-1)))

def metrics(inst, shapes, L, sp, R_MIN=250.0):
    W, Ls = inst['W'], inst['Ls']
    A = sum(g.area for g in shapes)
    nsh = math.ceil(L/Ls - 1e-9)
    rem_len = nsh*Ls - L
    rem_ok = rem_len >= R_MIN
    m = lambda area: area*T_MM*RHO   # kg
    skel = W*L - A
    out = dict(
        n=len(shapes), A=A, L=L, util_strip=A/(W*L), sheets=nsh, sheet_equiv=L/Ls,
        util_sheet=A/(nsh*W*Ls), rem_len=rem_len, rem_usable=bool(rem_ok),
        m_part=m(A), m_skel=m(skel), m_rem=m(rem_len*W), m_sheet=m(W*Ls),
        Lc=sum(g.length for g in shapes), pierce=len(shapes), travel=travel_len(shapes))
    return out
