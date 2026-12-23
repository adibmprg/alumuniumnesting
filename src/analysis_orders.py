"""Mass balance, cost, emissions and sensitivity for the furniture orders (fixed sheets)."""
import json, glob, math, numpy as np, pandas as pd
from shapely.geometry import Polygon
D = json.load(open('data/orders.json')); K = list(D); W, LS = 1220., 2440.; MM = 2.0*2.70e-6; TOL = 250.
P0, R0, NU0 = 4.5, .60, .85; EFP, EFS = 15.1, .52; SPS = [.2, 1., 2., 3., 5.]
G = {}
for k in K:
    o = [(Polygon(p['exterior']), Polygon(p['exterior'], p['holes']), p['demand'], len(p['holes'])) for p in D[k]['parts']]
    G[k] = dict(out=sum(a.area*d for a, b, d, h in o), net=sum(b.area*d for a, b, d, h in o), Lc=sum(b.length*d for a, b, d, h in o), n=sum(d for *_, d, h in o), pierce=sum(d*(1+h) for a, b, d, h in o), types=len(o))
R = [json.loads(l) for f in sorted(glob.glob('results/orders_[01].jsonl')) for l in open(f)]
def bal(k, used, rmin=TOL):
    g = G[k]; t = [LS-u for u in used]; good = sum(x for x in t if x >= rmin); cons = len(used)*LS-good
    return dict(sheets=len(used), consumed=cons, util=100*g['out']/(W*cons), M=len(used)*W*LS*MM, part=g['net']*MM, cut=(g['out']-g['net'])*MM, skel=(W*cons-g['out'])*MM, rem=W*good*MM)
def cost(b, p=P0, r=R0, nu=NU0): return p*b['M']-r*p*(b['cut']+b['skel'])-nu*p*b['rem']
rows = []
for r in R:
    b = bal(r['inst'], r['used']); s = b['skel']+b['cut']
    rows.append(dict(inst=r['inst'], method=r['method'], sp=r['sp'], seed=r['seed'], rot=r['rot'], valid=r['valid'], minsep=r['minsep'], solves=r['solves'], time_s=r['time_s'], **b, scrap=s, cost=cost(b), va=100*b['part']/(b['part']+s), clp=100*r['cl_len']/G[r['inst']]['Lc'], travel=r['travel']/1000, sheet_eq=b['consumed']/LS))
df = pd.DataFrame(rows).sort_values(['inst', 'method', 'rot', 'sp', 'seed']); df.to_csv('results/ord_runs.csv', index=False)
print('runs', len(df), 'valid', df.valid.sum())
K12 = [k+str(b) for b in (1, 2, 3) for k in 'CTSM']; B2 = ['C2', 'T2', 'S2', 'M2']
t1 = pd.DataFrame([dict(id=k, name=D[k]['name'], batch=D[k]['batch'], types=G[k]['types'], pieces=G[k]['n'], out_m2=G[k]['out']/1e6, net_kg=G[k]['net']*MM, cut_kg=(G[k]['out']-G[k]['net'])*MM, Lc_m=G[k]['Lc']/1000, rect=G[k]['out']/sum(p['demand']*(lambda q: (max(x for x, y in q)-min(x for x, y in q))*(max(y for x, y in q)-min(y for x, y in q)))(p['exterior']) for p in D[k]['parts'])) for k in K12]); t1.to_csv('results/ord_T1.csv', index=False)
K = K12
m = df[(df.sp == 1) & (df.rot == '90')].groupby(['inst', 'method']).mean(numeric_only=True); sd = df[(df.sp == 1) & (df.rot == '90')].groupby(['inst', 'method']).util.std()
m['util_sd'] = sd; m.to_csv('results/ord_T2.csv')
def red(c, a='S10'): return pd.Series({k: 100*(1-m.loc[(k, a), c]/m.loc[(k, 'BB'), c]) for k in K})
S = dict(runs=len(df), valid=int(df.valid.sum()), va={a: float(m.xs(a, level=1).va.mean()) for a in ('BB', 'S10')}, sd_max=float(sd.max()), sd_mean=float(sd.dropna().mean()))
for a in ('S10',):
    for c in ('scrap', 'cost', 'consumed'): S[f'{c}_{a}'] = red(c, a).to_dict()
# pooled (M) against separate (C+T+S) nesting of the same parts
rows = []
for b in (1, 2, 3):
    for a in ('BB', 'S10'):
        sep = m.loc[[(k+str(b), a) for k in 'CTS']].sum(); po = m.loc[(f'M{b}', a)]
        rows.append(dict(batch=b, method=a, **{f'{c}_{t}': q[c] for t, q in (('sep', sep), ('pool', po)) for c in ('sheets', 'consumed', 'scrap', 'rem', 'cost')}))
pool = pd.DataFrame(rows); pool.to_csv('results/ord_pool.csv', index=False)
# published designer layouts at their own spacing
PUB = json.load(open('results/published.json')); rows = []
for k in 'CTS':
    q = df[df.inst == k+'0'].groupby('method').consumed.mean(); ext = [e[0]+5 for e in PUB[k]['extent']]; b = bal(k+'0', ext)
    rows.append(dict(product=k, spacing=PUB[k]['spacing'], pub=b['consumed'], pub_util=b['util'], sheets=len(ext), BB=q['BB'], S10=q['S10'], S10_util=df[(df.inst == k+'0') & (df.method == 'S10')].util.mean(), BB_util=df[(df.inst == k+'0') & (df.method == 'BB')].util.mean()))
pub = pd.DataFrame(rows); pub.to_csv('results/ord_published.csv', index=False)
U = {(r['inst'], r['method']): [q['used'] for q in R if q['inst'] == r['inst'] and q['method'] == r['method'] and q['sp'] == 1 and q['rot'] == '90'] for r in R}
B = {}
def nets(k, a, p, r, nu, rm):
    v = []
    for i, u in enumerate(U[(k, a)]):
        q = (k, a, i, sum(1 for x in u if LS-x >= rm)); B.setdefault(q, bal(k, u, rm)); v.append(cost(B[q], p, r, nu))
    return np.mean(v)
def savk(k, a='S10', p=P0, r=R0, nu=NU0, rm=TOL): return 100*(1-nets(k, a, p, r, nu, rm)/nets(k, 'BB', p, r, nu, rm))
def sav(**q): return float(np.mean([savk(k, **q) for k in K12]))
S['base'] = sav(); S['nor'] = {k: savk(k, nu=R0) for k in K12}
S['tor'] = {'Scrap resale ratio, r (0.3–0.8)': [sav(r=.3), sav(r=.8)], 'Remnant credit, ν (0.5–1.0)': [sav(nu=.5), sav(nu=1.)], 'Minimum usable remnant (100–600 mm)': [sav(rm=100), sav(rm=600)]}
g = np.random.default_rng(42); mc = np.array([sav(p=g.uniform(3.5, 6), r=g.uniform(.3, .8), nu=g.uniform(.5, 1), rm=g.uniform(100, 600)) for _ in range(5000)]); np.save('results/ord_mc.npy', mc)
S['mc'] = dict(mean=mc.mean(), med=np.median(mc), p5=np.percentile(mc, 5), p95=np.percentile(mc, 95), min=mc.min(), pos=float((mc > 0).mean()))
S['util'] = {a: float(np.mean([m.loc[(k, a), 'util'] for k in K12])) for a in ('BB', 'S10')}; S['util2'] = {a: float(np.mean([m.loc[(k, a), 'util'] for k in B2])) for a in ('BB', 'S2', 'S10')}
json.dump(S, open('results/ord_summary.json', 'w'), indent=1, default=float)
if __name__ == '__main__':
    pd.set_option('display.width', 220, 'display.max_columns', 40); print(t1.round(2)); print(m.loc[K12][['sheets', 'consumed', 'util', 'util_sd', 'part', 'cut', 'skel', 'rem', 'scrap', 'cost', 'travel']].round(2)); print(pool.round(1).T); print(pub.round(2)); print({k: S[k] for k in S if k not in ('va',)})
    print(df[(df.rot == '90') & df.inst.isin(B2)].groupby(['method', 'inst', 'sp']).consumed.mean().unstack().round(0)); print(df[(df.method == 'S10') & (df.sp == 1) & df.inst.isin(B2)].groupby(['inst', 'rot']).util.agg(['mean', 'std']).round(2))
