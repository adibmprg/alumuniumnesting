"""Aggregate results -> tables (CSV) and summary.json. Economic/emission parameters are declared assumptions."""
import pandas as pd, numpy as np, json, math, core
P0, R0, NU0, RMIN0 = 4.5, 0.60, 0.85, 250.0      # USD/kg sheet, scrap resale ratio, usable-remnant credit ratio, min remnant length mm
EF_P, EF_S = 15.1, 0.52                           # kg CO2e/kg: primary (IAI 2022 global avg), recycled (IAI gate-to-gate)
df = pd.read_csv('results/runs.csv')
df = df[(df.valid == True) | (df.minsep >= df.sp - 0.01)].copy()   # separation tolerance 0.01 mm
def econ(row, P=P0, r=R0, nu=NU0, rmin=RMIN0, ef=EF_P):
    n = row.sheets; Ls = core.CAT[row.inst]['Ls']
    rem_len = n*Ls - row.L; usable = rem_len >= rmin
    m_sheet = row.m_sheet; M = n*m_sheet
    m_rem = row.m_rem
    rev = r*P*row.m_skel + (nu*P*m_rem if usable else r*P*m_rem)
    net = P*M - rev
    waste = row.m_skel + (0 if usable else m_rem)           # mass lost as scrap (recycled outside the shop)
    stock = m_rem if usable else 0.0                        # remnant stock created
    return dict(M=M, net=net, cost_piece=net/row.n, waste_kg=waste, stock_kg=stock, rem_usable=usable,
                co2_waste=ef*waste, co2_total=ef*M, va_ratio=row.m_part/M)
E = pd.DataFrame([econ(r) for r in df.itertuples()], index=df.index)
df = pd.concat([df, E], axis=1)
df.to_csv('results/runs_enriched.csv', index=False)
M = {'BB-manual': 'BB-manual', 'sparrow-2s': 'Sparrow 2 s', 'sparrow-15s': 'Sparrow 15 s'}
# ---- Table 1 instances
rows = []
for k in core.CAT:
    i = core.load(k)
    rows.append(dict(Instance=k, Source=core.CAT[k]['src'], Types=len(i['items']), Pieces=core.n_pieces(i),
        Sheet=f"{int(i['W'])}x{int(core.CAT[k]['Ls'])}", Scale=round(i['scale'], 4),
        Area_m2=round(core.total_area(i)/1e6, 3), Lc_m=round(sum(core.perim(x['pts'])*x['demand'] for x in i['items'])/1000, 1),
        Mass_kg=round(core.total_area(i)*core.T_MM*core.RHO, 2), Lmin_mm=round(core.total_area(i)/i['W'])))
pd.DataFrame(rows).to_csv('results/T1_instances.csv', index=False)
# ---- Table 2 main results @ sp=1
d1 = df[(df.sp == 1.0) & (df.rot == '90')]
g = d1.groupby(['inst', 'method']).agg(util=('util_strip', 'mean'), util_sd=('util_strip', 'std'), L=('L', 'mean'),
    sheets=('sheets', 'mean'), waste_kg=('waste_kg', 'mean'), net=('net', 'mean'), cost_piece=('cost_piece', 'mean'),
    co2_waste=('co2_waste', 'mean'), va=('va_ratio', 'mean'), stock=('stock_kg', 'mean'), travel=('travel', 'mean')).reset_index()
g.to_csv('results/T2_main_sp1.csv', index=False)
# ---- savings vs BB per instance (sp=1)
bb = g[g.method == 'BB-manual'].set_index('inst')
sv = []
for m in ['sparrow-2s', 'sparrow-15s']:
    x = g[g.method == m].set_index('inst')
    for k in x.index:
        sv.append(dict(method=m, inst=k, d_util_pp=100*(x.loc[k, 'util']-bb.loc[k, 'util']),
            d_waste_pct=100*(x.loc[k, 'waste_kg']/bb.loc[k, 'waste_kg']-1), d_cost_pct=100*(x.loc[k, 'net']/bb.loc[k, 'net']-1),
            d_co2_pct=100*(x.loc[k, 'co2_waste']/bb.loc[k, 'co2_waste']-1), d_L_pct=100*(x.loc[k, 'L']/bb.loc[k, 'L']-1)))
pd.DataFrame(sv).to_csv('results/T2b_savings_vs_BB.csv', index=False)
# ---- spacing effect (sparrow-15s, 90 deg)
s15 = df[(df.method == 'sparrow-15s') & (df.rot == '90')]
sp_t = s15.groupby(['inst', 'sp']).agg(util=('util_strip', 'mean'), L=('L', 'mean'), cl=('cl_len', 'mean'), Lc=('Lc', 'mean'), pairs=('cl_pairs', 'mean')).reset_index()
sp_t['cl_pct'] = 100*sp_t.cl/sp_t.Lc
sp_t.to_csv('results/T3_spacing.csv', index=False)
ref = sp_t[sp_t.sp == 5.0].set_index('inst')
sp_t['dL_vs5_pct'] = [100*(r.L/ref.loc[r.inst, 'L']-1) for r in sp_t.itertuples()]
sp_t.to_csv('results/T3_spacing.csv', index=False)
# ---- rotation
rot = df[(df.method == 'sparrow-15s') & (df.sp == 1.0)].groupby(['inst', 'rot']).agg(util=('util_strip', 'mean'), L=('L', 'mean'), waste=('waste_kg', 'mean'), net=('net', 'mean')).reset_index()
rot.to_csv('results/T4_rotation.csv', index=False)
# ---- travel / motion
tr = d1.groupby(['inst', 'method']).agg(travel=('travel', 'mean'), Lc=('Lc', 'mean'), pierce=('pierce', 'mean')).reset_index()
tr.to_csv('results/T5_motion.csv', index=False)
# ---- sensitivity: saving (%) of Sparrow vs bounding-box baseline (BB at 1 mm); per-instance saving then averaged
SPS = [0.2, 1.0, 2.0, 3.0, 5.0]
runs = {}
for k in core.CAT:
    for m, sps in [('BB-manual', [1.0]), ('sparrow-15s', SPS), ('sparrow-2s', SPS)]:
        for sp in sps:
            x = df[(df.inst == k) & (df.sp == sp) & (df.rot == '90') & (df.method == m)]
            runs[(k, m, sp)] = dict(n=x.sheets.values, L=x.L.values, ms=x.m_sheet.values, skel=x.m_skel.values, rem=x.m_rem.values, Ls=core.CAT[k]['Ls'])
def net_vec(d, P, r, nu, rmin):
    rl = d['n']*d['Ls']-d['L']; usable = rl >= rmin
    rev = r*P*d['skel'] + np.where(usable, nu*P*d['rem'], r*P*d['rem'])
    return (P*d['n']*d['ms']-rev).mean()
def saving(P=P0, r=R0, nu=NU0, rmin=RMIN0, sp=1.0, method='sparrow-15s'):
    return float(np.mean([100*(1-net_vec(runs[(k, method, sp)], P, r, nu, rmin)/net_vec(runs[(k, 'BB-manual', 1.0)], P, r, nu, rmin)) for k in core.CAT]))
base = saving()
tor = {'Scrap resale ratio r (0.3 to 0.8)': (saving(r=0.3), saving(r=0.8)),
       'Sparrow spacing (0.2 to 5 mm)': (saving(sp=5.0), saving(sp=0.2)),
       'Remnant credit nu (0.5 to 1.0)': (saving(nu=0.5), saving(nu=1.0)),
       'Search budget (2 s vs 15 s)': (saving(method='sparrow-2s'), base),
       'Min. usable remnant (100 to 600 mm)': (saving(rmin=100), saving(rmin=600))}
rng = np.random.default_rng(42); N = 5000; sav = np.zeros(N)
for t in range(N):
    sav[t] = saving(P=rng.uniform(3.5, 6.0), r=rng.uniform(0.3, 0.8), nu=rng.uniform(0.5, 1.0), rmin=rng.uniform(100, 600), sp=float(rng.choice(SPS)), method=str(rng.choice(['sparrow-2s', 'sparrow-15s'])))
np.save('results/mc_saving.npy', sav)
# emissions saving primary vs secondary (waste-embodied) -> same % because EF scales; absolute differs
summ = dict(base_cost_saving_pct=base, tornado=tor, mc=dict(mean=float(sav.mean()), p5=float(np.percentile(sav, 5)), p95=float(np.percentile(sav, 95)), pos=float((sav > 0).mean())),
            params=dict(P=P0, r=R0, nu=NU0, rmin=RMIN0, EF_primary=EF_P, EF_secondary=EF_S, thickness_mm=core.T_MM, rho=2.70))
# scale-up absolute: mean waste kg and CO2 per order
for m in ['BB-manual', 'sparrow-2s', 'sparrow-15s']:
    x = d1[d1.method == m]; summ[f'mean_{m}'] = dict(util=float(x.util_strip.mean()), waste_kg=float(x.waste_kg.mean()), cost=float(x.net.mean()),
        co2_waste_primary=float(x.co2_waste.mean()), co2_waste_secondary=float(x.waste_kg.mean()*EF_S), va=float(x.va_ratio.mean()), travel=float(x.travel.mean()))
json.dump(summ, open('results/summary.json', 'w'), indent=1, default=float)
print(json.dumps(summ, indent=1, default=float)[:3000])
