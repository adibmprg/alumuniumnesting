"""Mass balance, cost, emissions and sensitivity for the household-product orders (fixed sheets)."""
import json, glob, math, numpy as np, pandas as pd
from shapely.geometry import Polygon
D = json.load(open('data/household_products.json')); K = list(D); W, LS = 1220., 2440.; MM = 2.0*2.70e-6; TOL = 250.
P0, R0, NU0 = 4.5, .60, .85; EFP, EFS = 15.1, .52; SPS = [.2, 1., 2., 3., 5.]
G = {}
for k in K:
    o = [(Polygon(p['exterior']), Polygon(p['exterior'], p['holes']), p['demand'], len(p['holes'])) for p in D[k]['parts']]
    G[k] = dict(out=sum(a.area*d for a, b, d, h in o), net=sum(b.area*d for a, b, d, h in o), Lc=sum(b.length*d for a, b, d, h in o), n=sum(d for *_, d, h in o), pierce=sum(d*(1+h) for a, b, d, h in o), types=len(o))
R = [json.loads(l) for f in sorted(glob.glob('results/products_[01].jsonl')) for l in open(f)]
def bal(k, used, rmin=TOL):
    g = G[k]; t = [LS-u for u in used]; good = sum(x for x in t if x >= rmin); cons = len(used)*LS-good
    return dict(sheets=len(used), consumed=cons, util=100*g['out']/(W*cons), M=len(used)*W*LS*MM, part=g['net']*MM, cut=(g['out']-g['net'])*MM, skel=(W*cons-g['out'])*MM, rem=W*good*MM)
def cost(b, p=P0, r=R0, nu=NU0): return p*b['M']-r*p*(b['cut']+b['skel'])-nu*p*b['rem']
rows = []
for r in R:
    b = bal(r['inst'], r['used']); s = b['skel']+b['cut']
    rows.append(dict(inst=r['inst'], method=r['method'], sp=r['sp'], seed=r['seed'], rot=r['rot'], valid=r['valid'], minsep=r['minsep'], solves=r['solves'], time_s=r['time_s'], **b, scrap=s, cost=cost(b), va=100*b['part']/(b['part']+s), clp=100*r['cl_len']/G[r['inst']]['Lc'], travel=r['travel']/1000, sheet_eq=b['consumed']/LS))
df = pd.DataFrame(rows).sort_values(['inst', 'method', 'rot', 'sp', 'seed']); df.to_csv('results/products_runs.csv', index=False)
print('runs', len(df), 'valid', df.valid.sum())
t1 = pd.DataFrame([dict(id=k, name=D[k]['name'], name_id=D[k]['name_id'], types=G[k]['types'], pieces=G[k]['n'], out_m2=G[k]['out']/1e6, net_kg=G[k]['net']*MM, cut_kg=(G[k]['out']-G[k]['net'])*MM, Lc_m=G[k]['Lc']/1000, pierce=G[k]['pierce']) for k in K]); t1.to_csv('results/products_T1.csv', index=False)
m = df[(df.sp == 1) & (df.rot == '90')].groupby(['inst', 'method']).mean(numeric_only=True); sd = df[(df.sp == 1) & (df.rot == '90')].groupby(['inst', 'method']).util.std()
m['util_sd'] = sd; m.to_csv('results/products_T2.csv')
def red(c, a='S10'): return pd.Series({k: 100*(1-m.loc[(k, a), c]/m.loc[(k, 'BB'), c]) for k in K})
S = dict(runs=len(df), valid=int(df.valid.sum()), util={a: float(m.xs(a, level=1).util.mean()) for a in ('BB', 'S2', 'S10')}, va={a: float(m.xs(a, level=1).va.mean()) for a in ('BB', 'S2', 'S10')}, sd_max=float(sd.max()), sd_mean=float(sd.dropna().mean()))
for a in ('S2', 'S10'):
    for c in ('scrap', 'cost', 'consumed'): S[f'{c}_{a}'] = red(c, a).to_dict()
# sensitivity (paired: baseline and heuristic at the same spacing)
U = {(k, a, sp): [r['used'] for r in R if r['inst'] == k and r['method'] == a and r['sp'] == sp and r['rot'] == '90'] for k in K for a in ('BB', 'S2', 'S10') for sp in SPS}
B = {}
def nets(k, a, sp, p, r, nu, rm):
    v = []
    for i, u in enumerate(U[(k, a, sp)]):
        q = (k, a, sp, i, sum(1 for x in u if LS-x >= rm)); B.setdefault(q, bal(k, u, rm)); v.append(cost(B[q], p, r, nu))
    return np.mean(v)
def sav(a='S10', sp=1., p=P0, r=R0, nu=NU0, rm=TOL): return float(np.mean([100*(1-nets(k, a, sp, p, r, nu, rm)/nets(k, 'BB', sp, p, r, nu, rm)) for k in K]))
S['base'] = sav(); S['tor'] = {'Scrap resale ratio, r (0.3–0.8)': [sav(r=.3), sav(r=.8)], 'Remnant credit, ν (0.5–1.0)': [sav(nu=.5), sav(nu=1.)], 'Minimum usable remnant (100–600 mm)': [sav(rm=100), sav(rm=600)], 'Search budget per solve (2–10 s)': [sav('S2'), sav()], 'Minimum spacing (0.2–5 mm)': [min(sav(sp=s) for s in SPS), max(sav(sp=s) for s in SPS)]}
S['by_sp'] = {s: sav(sp=s) for s in SPS}
g = np.random.default_rng(42); N = 5000; mc = np.array([sav(sp=float(g.choice(SPS)), p=g.uniform(3.5, 6), r=g.uniform(.3, .8), nu=g.uniform(.5, 1), rm=g.uniform(100, 600)) for _ in range(N)])
np.save('results/products_mc.npy', mc); S['mc'] = dict(mean=mc.mean(), med=np.median(mc), p5=np.percentile(mc, 5), p95=np.percentile(mc, 95), min=mc.min(), pos=float((mc > 0).mean()))
json.dump(S, open('results/products_summary.json', 'w'), indent=1, default=float); 
if __name__ == '__main__':
    pd.set_option('display.width', 220, 'display.max_columns', 30); print(t1.round(2)); print(m[['sheets', 'consumed', 'util', 'util_sd', 'part', 'cut', 'skel', 'rem', 'scrap', 'cost', 'va', 'clp', 'travel']].round(2)); print(json.dumps(S, indent=0, default=float))
    print(df[(df.method == 'S10') & (df.rot == '90')].groupby(['inst', 'sp'])[['util', 'consumed', 'clp']].mean().round(2)); print(df[(df.method == 'S10') & (df.sp == 1)].groupby(['inst', 'rot']).util.agg(['mean', 'std']).round(2))
