"""Fixed-sheet nesting of the OpenDesk furniture orders. usage: run_orders.py <proc 0|1>
Every layout is a set of physically separate 1220 x 2440 mm sheets with a 5 mm edge margin (no part crosses a sheet)."""
import json, sys, os, time, random
import spyrrow
from shapely.geometry import Polygon
from shapely import affinity
import core
D = json.load(open('data/orders.json')); Wn = 1220-10.0; Ln = 2440-10.0
def parts(k): return {p['id']: p for p in D[k]['parts']}
def solve(k, need, sp, T, seed, free):
    P = parts(k); its = [spyrrow.Item(i, [tuple(q) for q in P[i]['exterior']], n, None if free else [0., 90., 180., 270.]) for i, n in need.items() if n > 0]
    s = spyrrow.StripPackingInstance(k, Wn, its).solve(spyrrow.StripPackingConfig(total_computation_time=int(T), min_items_separation=float(sp), seed=int(seed), num_workers=1))
    return [(p.id, p.rotation, p.translation[0], p.translation[1]) for p in s.placed_items], s.width
def geom(P, pl, holes=False):
    out = []
    for i, r, x, y in pl:
        g = Polygon(P[i]['exterior'], P[i]['holes'] if holes else None); out.append(affinity.translate(affinity.rotate(g, r, origin=(0, 0)), x, y))
    return out
def minus(need, pl):
    n = dict(need)
    for q in pl: n[q[0]] -= 1
    return n
def nest_sparrow(k, sp, T, seed, free=False):
    P = parts(k); ar = {i: Polygon(p['exterior']).area for i, p in P.items()}; need = {i: p['demand'] for i, p in P.items()}; sheets = []; ns = 0; rng = random.Random(seed)
    while sum(need.values()):
        pl, L = solve(k, need, sp, T, seed+10*len(sheets), free); ns += 1
        if L <= Ln: sheets.append((pl, L)); break
        u = sum(ar[i]*n for i, n in need.items())/(Wn*L)
        G = geom(P, pl); keep = [q for q, g in zip(pl, G) if g.bounds[2] <= Ln]; kL = max(g.bounds[2] for g in G if g.bounds[2] <= Ln)
        for f in (1.0, 0.975):                                   # refill: top the sheet up with left-over parts and re-nest it
            rest = minus(need, keep); a = sum(ar[q[0]] for q in keep); cand = [i for i, n in rest.items() for _ in range(n)]; rng.shuffle(cand); cand.sort(key=lambda i: -ar[i]); tr = {}
            for q in keep: tr[q[0]] = tr.get(q[0], 0)+1
            add = 0
            for i in cand:
                if a+ar[i] <= f*u*Wn*Ln: a += ar[i]; tr[i] = tr.get(i, 0)+1; add += 1
            if not add: break
            p2, L2 = solve(k, tr, sp, T, seed+100+10*len(sheets), free); ns += 1
            if L2 <= Ln: keep, kL = p2, L2; break
        sheets.append((keep, kL)); need = minus(need, keep)
    return sheets, ns
def pack_rects(dims, W, L, sp, nmax):
    """MaxRects / skyline packing of bounding boxes (rectpack); best of 7 heuristics x 4 sort rules x free/fixed orientation. x = strip direction."""
    import rectpack as rp
    best = None; EPS = 1e-6
    algos = [rp.MaxRectsBl, rp.MaxRectsBssf, rp.MaxRectsBaf, rp.MaxRectsBlsf, rp.SkylineBl, rp.SkylineBlWm, rp.SkylineMwf]
    for pre in ('none', 'tall', 'flat'):
        Q = [(h, w, n) if (pre == 'tall' and w > h and w <= W) or (pre == 'flat' and h > w) else (w, h, n) for w, h, n in dims]
        for al in algos:
            for so in (rp.SORT_AREA, rp.SORT_LSIDE, rp.SORT_SSIDE, rp.SORT_DIFF):
                p = rp.newPacker(mode=rp.PackingMode.Offline, bin_algo=rp.PackingBin.BFF, pack_algo=al, sort_algo=so, rotation=pre == 'none' or any(h > W for w, h, _ in Q))
                for w, h, n in Q: p.add_rect(h+sp, w+sp, n)                # packer x = across sheet, packer y = along sheet
                for _ in range(nmax): p.add_bin(W+sp+EPS, L+sp+EPS)
                p.pack(); r = p.rect_list()
                if len(r) < len(dims): continue
                used = {}
                for b, x, y, w, h, n in r: used[b] = max(used.get(b, 0), y+h-sp)
                sc = sum(sorted(used.values())[1:])*0+(len(used)-1)*L+min(used.values())
                if best is None or sc < best[0]: best = (sc, r, used)
    return best
def base_angle(g):
    """rotation (deg) that aligns the minimum-area enclosing rectangle with the sheet axes"""
    import math
    c = list(g.minimum_rotated_rectangle.exterior.coords); a = math.degrees(math.atan2(c[1][1]-c[0][1], c[1][0]-c[0][0])) % 90
    r = affinity.rotate(g, -a, origin=(0, 0)).bounds; b = g.bounds
    return -a if (r[2]-r[0])*(r[3]-r[1]) < .999*(b[2]-b[0])*(b[3]-b[1]) else 0.0
def nest_bb(k, sp):
    P = parts(k); dims = []; info = []; A0 = {i: base_angle(Polygon(p['exterior'])) for i, p in P.items()}
    for i, p in P.items():
        b = affinity.rotate(Polygon(p['exterior']), A0[i], origin=(0, 0)).bounds
        for _ in range(p['demand']): dims.append((b[2]-b[0], b[3]-b[1], len(info))); info.append(i)
    _, rects, used = pack_rects(dims, Wn, Ln, sp, 24); sh = {b: [] for b in used}
    for b, x, y, w, h, n in rects:
        i = info[n]; g = Polygon(P[i]['exterior']); rot = A0[i] if abs((h-sp)-dims[n][0]) < 1e-6 else A0[i]+90
        bb = affinity.rotate(g, rot, origin=(0, 0)).bounds; sh[b].append((i, rot, float(y)-bb[0], float(x)-bb[1]))
    return [(sh[b], used[b]) for b in sorted(sh, key=lambda b: -used[b])]
def record(k, m, sp, seed, rot, sheets, ns, dt):
    P = parts(k); n = {i: 0 for i in P}; ok = True; ms = 1e9; cl = tr = 0.
    for pl, L in sheets:
        G = geom(P, pl); v = core.validate(G, Wn, Ln, sp, tol=0.01); ok &= v['ok']; ms = min(ms, v['minsep']); cl += core.common_line(G, sp)[0]; tr += core.travel_len(G) if len(G) > 2 else 0
        for q in pl: n[q[0]] += 1
    ok &= all(n[i] == p['demand'] for i, p in P.items())
    return dict(inst=k, method=m, sp=sp, seed=seed, rot=rot, valid=bool(ok), minsep=ms, solves=ns, time_s=dt, cl_len=cl, travel=tr, used=[L+5 for _, L in sheets], sheets=[pl for pl, _ in sheets])
if __name__ == '__main__':
    me = int(sys.argv[1]); F = f'results/orders_{me}.jsonl'; done = set()
    if os.path.exists(F): done = {tuple(json.loads(l)[c] for c in ('inst', 'method', 'sp', 'seed', 'rot')) for l in open(F)}
    PUB = json.load(open('results/published.json')); B2 = ['C2', 'T2', 'S2', 'M2']; ALL = [k+str(b) for b in (1, 2, 3) for k in 'CTSM']; J = []
    for k in ALL: J.append((k, 'BB', 1., 0, '90'))
    for k in B2: J += [(k, 'BB', s, 0, '90') for s in (.2, 2., 3., 5.)]
    for k in 'CTS': J.append((k+'0', 'BB', PUB[k]['spacing'], 0, '90')); J += [(k+'0', 'S10', PUB[k]['spacing'], sd, '90') for sd in (1, 2, 3)]
    for sd in (1, 2, 3):
        J += [(k, 'S10', 1., sd, '90') for k in ALL]+[(k, 'S2', 1., sd, '90') for k in B2]+[(k, 'S10', 1., sd, 'free') for k in B2]
        if sd < 3: J += [(k, 'S10', s, sd, '90') for s in (.2, 2., 3., 5.) for k in B2]
    print(len(J), 'jobs')
    for n, j in enumerate(J):
        if n % 2 != me or j in done: continue
        k, m, sp, sd, rot = j; t = time.time()
        if m == 'BB': sh, ns = nest_bb(k, sp), 0
        else: sh, ns = nest_sparrow(k, sp, 10 if m == 'S10' else 2, sd, rot == 'free')
        r = record(k, m, sp, sd, rot, sh, ns, time.time()-t); open(F, 'a').write(json.dumps(r)+'\n'); print(j, r['valid'], round(r['minsep'], 3), ns, [round(x) for x in r['used']], round(time.time()-t), flush=True)
