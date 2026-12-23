"""Fixed-sheet nesting of the household-product orders. usage: run_products.py <proc 0|1>
Every layout is a set of physically separate 1220 x 2440 mm sheets with a 5 mm edge margin (no part crosses a sheet)."""
import json, sys, os, time, random
import spyrrow
from shapely.geometry import Polygon
from shapely import affinity
import core
D = json.load(open('data/household_products.json')); Wn = 1220-10.0; Ln = 2440-10.0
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
def nest_bb(k, sp):
    P = parts(k); dims = []; info = []
    for i, p in P.items():
        b = Polygon(p['exterior']).bounds
        for _ in range(p['demand']): dims.append((b[2]-b[0], b[3]-b[1], len(info))); info.append(i)
    _, rects, used = pack_rects(dims, Wn, Ln, sp, 6); sh = {b: [] for b in used}
    for b, x, y, w, h, n in rects:
        i = info[n]; g = Polygon(P[i]['exterior']); bb = g.bounds; rot = 0 if abs((h-sp)-(bb[2]-bb[0])) < 1e-6 else 90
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
    me = int(sys.argv[1]); F = f'results/products_{me}.jsonl'; done = set()
    if os.path.exists(F): done = {tuple(json.loads(l)[c] for c in ('inst', 'method', 'sp', 'seed', 'rot')) for l in open(F)}
    J = []
    for k in D:
        for sp in (0.2, 1., 2., 3., 5.): J.append((k, 'BB', sp, 0, '90'))
    for sd in (1, 2, 3):
        for m in ('S10', 'S2'):
            for k in D: J.append((k, m, 1., sd, '90'))
        for k in D: J.append((k, 'S10', 1., sd, 'free'))
        if sd < 3:
            for sp in (0.2, 5., 2., 3.):
                for k in D: J.append((k, 'S10', sp, sd, '90'))
    for n, j in enumerate(J):
        if n % 2 != me or j in done: continue
        k, m, sp, sd, rot = j; t = time.time()
        if m == 'BB': sh, ns = nest_bb(k, sp), 0
        else: sh, ns = nest_sparrow(k, sp, 10 if m == 'S10' else 2, sd, rot == 'free')
        r = record(k, m, sp, sd, rot, sh, ns, time.time()-t); open(F, 'a').write(json.dumps(r)+'\n'); print(j, r['valid'], round(r['minsep'], 3), ns, [round(x) for x in r['used']], round(time.time()-t), flush=True)
