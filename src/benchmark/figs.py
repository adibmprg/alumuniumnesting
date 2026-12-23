import json, math, numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon as MPoly, Rectangle, FancyArrowPatch
import core
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8, 'axes.edgecolor': '#666666', 'axes.labelcolor': '#191919',
    'xtick.color': '#666666', 'ytick.color': '#666666', 'text.color': '#191919', 'axes.spines.top': False, 'axes.spines.right': False,
    'axes.grid': True, 'grid.color': '#e6e6e6', 'grid.linewidth': 0.5, 'axes.axisbelow': True, 'figure.dpi': 100, 'savefig.dpi': 300})
C = {'BB-manual': '#257de0', 'sparrow-2s': '#f47230', 'sparrow-15s': '#00b894'}
LBL = {'BB-manual': 'Bounding-box (manual-like)', 'sparrow-2s': 'Sparrow, 2 s', 'sparrow-15s': 'Sparrow, 15 s'}
df = pd.read_csv('results/runs_enriched.csv'); plc = json.load(open('results/placements.json'))
INST = list(core.CAT); NAME = {k: f"{k.upper()} ({core.CAT[k]['src']})" for k in INST}
def save(fig, name): fig.savefig(f'figs/{name}.png', bbox_inches='tight', facecolor='white'); plt.close(fig); print('saved', name)

# F1 lean framework -------------------------------------------------------
def f1():
    fig, ax = plt.subplots(figsize=(7.6, 4.2)); ax.axis('off'); ax.set_xlim(0, 100); ax.set_ylim(0, 50)
    steps = [('Define', 'Material waste\nin sheet nesting\n(skeleton,\nremnant)'), ('Measure', 'Baseline layout:\nutilisation,\nscrap kg,\nsheets, cost'),
             ('Analyse', 'Kerf spacing,\nrotation,\ncommon-line\npotential'), ('Improve', 'Sparrow layouts,\nremnant reuse,\nscrap valuation'), ('Control', 'Standard work\nchecklist,\nremnant register,\nKPI')]
    cols = ['#257de0', '#f47230', '#00b894', '#6a4ce2', '#008a17']
    for i, ((t, d), c) in enumerate(zip(steps, cols)):
        x = 2+i*19.6
        ax.add_patch(FancyBboxPatch((x, 28), 17, 18, boxstyle='round,pad=0.4,rounding_size=1.5', fc='white', ec=c, lw=1.6))
        ax.text(x+8.5, 42.2, t, ha='center', va='center', fontsize=9, fontweight='bold', color='#191919')
        ax.add_patch(Rectangle((x+0.5, 40.0), 16, 0.5, fc=c, ec='none'))
        ax.text(x+8.5, 34, d, ha='center', va='center', fontsize=6.3, color='#191919', linespacing=1.25)
        if i < 4: ax.add_patch(FancyArrowPatch((x+17.6, 37), (x+19.2, 37), arrowstyle='-|>', mutation_scale=8, color='#666666'))
    ax.text(50, 22.5, 'Eight wastes mapped to nesting decisions', ha='center', fontsize=8.5, fontweight='bold')
    rows = [('Defects /\nover-processing', 'Skeleton\nscrap', 'scrap kg,\nutilisation'), ('Inventory', 'Remnant\nstock', 'usable\nremnant kg'),
            ('Waiting', 'Sheet\nloads', 'sheets\nper order'), ('Motion', 'Head travel,\npierces', 'travel mm,\npierce count'),
            ('Over-production', 'Rounding to\nwhole sheets', 'unused tail\nof last sheet')]
    for j, (a, b, c_) in enumerate(rows):
        x = 2+j*19.6
        ax.add_patch(Rectangle((x, 2.5), 17, 17.5, fc='#f5f5f5', ec='#cccccc', lw=0.6))
        ax.text(x+8.5, 17.2, a, ha='center', va='center', fontsize=6.4, fontweight='bold'); ax.text(x+8.5, 11.8, '= ' + b, ha='center', va='center', fontsize=6.2)
        ax.text(x+8.5, 6, c_, ha='center', va='center', fontsize=5.8, color='#666666')
    ax.text(50, -0.8, 'Transport and unused talent: not applicable to the nesting decision', ha='center', fontsize=6.5, color='#666666')
    save(fig, 'F01_lean_framework')

# F2 instance gallery -----------------------------------------------------
def f2():
    fig, axs = plt.subplots(2, 3, figsize=(7.2, 4.6))
    for ax, k in zip(axs.ravel(), INST):
        inst = core.load(k); n = len(inst['items'])
        sel = sorted(inst['items'], key=lambda i: -core.piece_area(i['pts']))[:12]
        x0 = 0; ymax = 0
        for it in sel:
            p = core.Polygon(it['pts']); b = p.bounds; w = b[2]-b[0]; h = b[3]-b[1]
            xs = [x-b[0]+x0 for x, y in it['pts']]; ys = [y-b[1] for x, y in it['pts']]
            ax.add_patch(MPoly(list(zip(xs, ys)), fc='#cfe1f7', ec='#257de0', lw=0.5)); x0 += w*1.05; ymax = max(ymax, h)
        ax.set_xlim(0, x0); ax.set_ylim(0, ymax*1.05); ax.set_aspect('equal'); ax.set_xticks([]); ax.set_yticks([]); ax.grid(False)
        for s in ax.spines.values(): s.set_visible(False)
        ax.set_title(f"{k.upper()}: {n} types, {core.n_pieces(inst)} pcs, sheet {int(inst['W'])}x{int(inst['Ls'])} mm", fontsize=7)
    save(fig, 'F02_instances')

def draw_layout(ax, key, method, sp, seed, k):
    inst = core.load(k); rec = plc[f'{method}|{k}|{sp}|{seed}|90']; sh = core.shapes_from_placements(inst, rec['pl']); L = rec['L']; W = inst['W']; Ls = inst['Ls']
    ns = math.ceil(L/Ls)
    for g in sh: ax.add_patch(MPoly(list(g.exterior.coords), fc='#cfe1f7' if method == 'BB-manual' else ('#fde0d2' if method == 'sparrow-2s' else '#c9f0e6'), ec=C[method], lw=0.4))
    for s in range(1, ns): ax.axvline(s*Ls, color='#666666', ls='--', lw=0.7)
    ax.add_patch(Rectangle((L, 0), ns*Ls-L, W, fc='none', ec='#ec4647', hatch='////', lw=0.5))
    ax.set_xlim(-20, ns*Ls+20); ax.set_ylim(-20, W+20); ax.set_aspect('equal'); ax.set_yticks([]); ax.grid(False)
    for s in ax.spines.values(): s.set_visible(False)
    r = df[(df.method == method) & (df.inst == k) & (df.sp == sp) & (df.seed == seed) & (df.rot == '90')].iloc[0]
    ax.set_title(f"{LBL[method]}: L = {L:.0f} mm, utilisation {100*r.util_strip:.1f}%, {int(r.sheets)} sheet(s)", fontsize=7, loc='left')

def f3(k, name):
    fig, axs = plt.subplots(3, 1, figsize=(7.2, 6.8)); fig.subplots_adjust(hspace=0.45)
    for ax, (m, sd) in zip(axs, [('BB-manual', 0), ('sparrow-2s', 1), ('sparrow-15s', 1)]): draw_layout(ax, None if False else k, m, 1.0, sd, k) if False else draw_layout(ax, k, m, 1.0, sd, k)
    save(fig, name)

def f4():
    d = df[(df.sp == 1.0) & (df.rot == '90')]; fig, ax = plt.subplots(figsize=(7.2, 3.0)); w = 0.26
    for i, m in enumerate(C):
        g = d[d.method == m].groupby('inst').util_strip; mu = g.mean().reindex(INST)*100; sd = g.std().reindex(INST).fillna(0)*100
        ax.bar(np.arange(len(INST))+(i-1)*w, mu, w-0.02, yerr=sd, color=C[m], label=LBL[m], capsize=2, error_kw=dict(lw=0.7, ecolor='#444444'))
    ax.set_xticks(range(len(INST))); ax.set_xticklabels([k.upper() for k in INST]); ax.set_ylabel('Strip utilisation (%)'); ax.set_ylim(0, 100); ax.legend(frameon=False, ncol=3, loc='upper center', bbox_to_anchor=(0.5, 1.14)); ax.grid(axis='x', visible=False)
    save(fig, 'F04_utilisation')

def f5():
    t = pd.read_csv('results/T3_spacing.csv'); fig, axs = plt.subplots(1, 2, figsize=(7.2, 3.0))
    cols = ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#6a4ce2']
    for c, k in zip(cols, INST):
        x = t[t.inst == k]; axs[0].plot(x.sp, 100*x.util, '-o', ms=3, lw=1.2, color=c, label=k.upper()); axs[1].plot(x.sp, x.dL_vs5_pct, '-o', ms=3, lw=1.2, color=c)
    axs[0].set_xlabel('Minimum spacing (mm)'); axs[0].set_ylabel('Strip utilisation (%)'); axs[1].set_xlabel('Minimum spacing (mm)'); axs[1].set_ylabel('Length change vs 5 mm spacing (%)')
    axs[0].legend(frameon=False, ncol=3, fontsize=6.5, loc='lower left'); axs[0].set_title('(a)', loc='left', fontsize=8); axs[1].set_title('(b)', loc='left', fontsize=8)
    save(fig, 'F05_spacing')

def f6():
    t = pd.read_csv('results/T3_spacing.csv'); fig, axs = plt.subplots(1, 2, figsize=(7.2, 3.0), gridspec_kw=dict(width_ratios=[1, 1.15]))
    spv = sorted(t.sp.unique())
    for i, v in enumerate(spv):
        y = t[t.sp == v].cl_pct.values; axs[0].scatter(np.full(len(y), i)+np.linspace(-0.12, 0.12, len(y)), y, s=14, color='#00b894', edgecolor='white', lw=0.5, zorder=3)
        axs[0].plot([i-0.25, i+0.25], [np.median(y)]*2, color='#191919', lw=1.2, zorder=4)
    axs[0].set_xticks(range(len(spv))); axs[0].set_xticklabels([f'{v:g}' for v in spv]); axs[0].set_xlabel('Minimum spacing (mm)'); axs[0].set_ylabel('Shareable cut length (% of total)'); axs[0].set_title('(a) upper bound, 6 instances (line = median)', loc='left', fontsize=8); axs[0].grid(axis='x', visible=False)
    k = 'g6'; inst = core.load(k); rec = plc[f'sparrow-15s|{k}|0.2|1|90']; sh = core.shapes_from_placements(inst, rec['pl']); ax = axs[1]
    from shapely.strtree import STRtree
    tree = STRtree(sh)
    for g_ in sh: ax.add_patch(MPoly(list(g_.exterior.coords), fc='#c9f0e6', ec='#666666', lw=0.3))
    for i, g_ in enumerate(sh):
        for j in tree.query(g_.buffer(1.0)):
            if j <= i: continue
            s = g_.exterior.intersection(sh[j].buffer(0.5))
            for geom in getattr(s, 'geoms', [s]):
                if geom.length > 3 and hasattr(geom, 'coords'):
                    xs, ys = zip(*geom.coords); ax.plot(xs, ys, color='#ec4647', lw=1.0)
    xs0 = 0; ax.set_xlim(0, 1500); ax.set_ylim(0, inst['W']); ax.set_aspect('equal'); ax.set_xticks([]); ax.set_yticks([]); ax.grid(False)
    for s in ax.spines.values(): s.set_visible(False)
    ax.set_title('(b) G6, 0.2 mm spacing: shared edges (red), first 1500 mm', loc='left', fontsize=8)
    save(fig, 'F06_common_line')

def f7():
    d = df[(df.sp == 1.0) & (df.rot == '90')].copy(); d['rem_use'] = np.where(d.rem_usable, d.m_rem, 0.0); d['rem_sc'] = np.where(d.rem_usable, 0.0, d.m_rem)
    fig, ax = plt.subplots(figsize=(7.2, 3.2)); labs = []; x = 0; ticks = []
    for k in INST:
        for m in C:
            r = d[(d.inst == k) & (d.method == m)].mean(numeric_only=True); M = r.m_part+r.m_skel+r.m_rem
            b = 0
            for val, col, lab in [(r.m_part, '#257de0', 'Parts'), (r.m_skel, '#ec4647', 'Skeleton scrap'), (r.rem_use, '#f2a600', 'Usable remnant')]:
                ax.bar(x, 100*val/M, 0.8, bottom=b, color=col, edgecolor='white', lw=0.8, label=lab if (k == INST[0] and m == 'BB-manual') else None); b += 100*val/M
            x += 1
        ticks.append(x-2); x += 0.7
    ax.set_xticks(ticks); ax.set_xticklabels([k.upper() for k in INST]); ax.set_ylabel('Share of purchased sheet mass (%)'); ax.legend(frameon=False, ncol=3, loc='upper center', bbox_to_anchor=(0.5, 1.15), fontsize=7); ax.grid(axis='x', visible=False)
    ax.text(0.0, -0.17, 'Bars within each instance: bounding-box, Sparrow 2 s, Sparrow 15 s (left to right).', transform=ax.transAxes, fontsize=6.5, color='#666666')
    save(fig, 'F07_waste_breakdown')

def f8():
    s = pd.read_csv('results/T2b_savings_vs_BB.csv'); fig, axs = plt.subplots(1, 3, figsize=(7.2, 2.9)); w = 0.38
    for ax, col, ttl in zip(axs, ['d_waste_pct', 'd_cost_pct', 'd_L_pct'], ['Scrap mass change (%)', 'Net material cost change (%)', 'Strip length change (%)']):
        for i, m in enumerate(['sparrow-2s', 'sparrow-15s']):
            x = s[s.method == m].set_index('inst').reindex(INST)[col]; ax.bar(np.arange(len(INST))+(i-0.5)*w, x, w-0.02, color=C[m], label=LBL[m])
        ax.set_xticks(range(len(INST))); ax.set_xticklabels([k.upper() for k in INST], fontsize=6.5); ax.set_title(ttl, fontsize=7.5); ax.grid(axis='x', visible=False); ax.axhline(0, color='#666666', lw=0.6)
    axs[0].legend(frameon=False, fontsize=6.5); fig.text(0.5, -0.02, 'Change relative to the bounding-box baseline at 1 mm spacing (negative = better)', ha='center', fontsize=7, color='#666666')
    save(fig, 'F08_savings')

def f9():
    S = json.load(open('results/summary.json')); base = S['base_cost_saving_pct']; fig, ax = plt.subplots(figsize=(7.2, 2.6)); names = list(S['tornado'])
    spans = sorted(names, key=lambda n: abs(S['tornado'][n][1]-S['tornado'][n][0]))
    for i, n in enumerate(spans):
        lo, hi = sorted(S['tornado'][n]); ax.barh(i, max(hi-lo, 0.08), left=lo, color='#257de0', height=0.5)
        ax.text(hi+0.4, i, f'{lo:.1f} to {hi:.1f}', va='center', fontsize=6.8)
    ax.axvline(base, color='#ec4647', lw=1); ax.set_yticks(range(len(spans))); ax.set_yticklabels(spans, fontsize=7); ax.set_xlim(8, 31); ax.set_xlabel('Net material cost saving, Sparrow vs bounding-box (%)'); ax.grid(axis='y', visible=False)
    ax.text(base+0.3, -0.62, f'base case {base:.1f}%', color='#ec4647', fontsize=7, ha='left')
    save(fig, 'F09_tornado')

def f10():
    r = pd.read_csv('results/T4_rotation.csv'); fig, ax = plt.subplots(figsize=(5.6, 2.8)); w = 0.36
    for i, (rt, col) in enumerate([('90', '#00b894'), ('free', '#6a4ce2')]):
        x = r[r.rot == rt].set_index('inst').reindex(INST).util*100; ax.bar(np.arange(len(INST))+(i-0.5)*w, x, w-0.02, color=col, label='90-degree steps' if rt == '90' else 'Free rotation')
    ax.set_xticks(range(len(INST))); ax.set_xticklabels([k.upper() for k in INST]); ax.set_ylabel('Strip utilisation (%)'); ax.set_ylim(0, 100); ax.legend(frameon=False, ncol=2, loc='upper center', bbox_to_anchor=(0.5, 1.14)); ax.grid(axis='x', visible=False)
    save(fig, 'F10_rotation')

def f11():
    s = np.load('results/mc_saving.npy'); fig, ax = plt.subplots(figsize=(5.6, 2.8)); ax.hist(s, bins=40, color='#00b894', edgecolor='white', lw=0.5)
    for q, ls in [(5, ':'), (50, '-'), (95, ':')]: ax.axvline(np.percentile(s, q), color='#191919', ls=ls, lw=0.9)
    ax.set_xlabel('Net material cost saving vs bounding-box (%)'); ax.set_ylabel('Frequency (5000 draws)'); ax.grid(axis='x', visible=False)
    save(fig, 'F11_monte_carlo')

def f12():
    fig, ax = plt.subplots(figsize=(7.6, 3.6)); ax.axis('off'); ax.set_xlim(0, 100); ax.set_ylim(0, 50)
    nodes = ['Receive order\n(parts, qty,\nsheet size)', 'Check remnant\nregister for\nfitting stock', 'Nest with\nspacing =\nkerf + margin', 'Compare two\nlayouts: length\nand scrap kg', 'Cut; weigh\nscrap; log new\nremnant']
    for i, t in enumerate(nodes):
        x = 1+i*19.7
        ax.add_patch(FancyBboxPatch((x, 30), 17, 13, boxstyle='round,pad=0.3,rounding_size=1.2', fc='white', ec='#257de0', lw=1.3)); ax.text(x+8.5, 36.5, t, ha='center', va='center', fontsize=6.4, linespacing=1.3)
        if i < 4: ax.annotate('', xy=(x+19.3, 36.5), xytext=(x+17.5, 36.5), arrowprops=dict(arrowstyle='-|>', color='#666666', lw=1))
    ax.add_patch(FancyBboxPatch((60, 6), 24, 14, boxstyle='round,pad=0.3,rounding_size=1.2', fc='#fff6e0', ec='#f2a600', lw=1.3))
    ax.text(72, 13, 'Leftover long enough?\nyes: label, store, register\nno: sell as scrap', ha='center', va='center', fontsize=6.4, linespacing=1.3)
    ax.annotate('', xy=(76, 20.6), xytext=(88, 29.4), arrowprops=dict(arrowstyle='-|>', color='#666666', lw=1, connectionstyle='arc3,rad=0.2'))
    ax.annotate('', xy=(29, 29.4), xytext=(59.5, 13), arrowprops=dict(arrowstyle='-|>', color='#666666', lw=1, connectionstyle='arc3,rad=-0.2'))
    ax.text(1, 16, 'Weekly KPIs\n- skeleton scrap (% of mass)\n- remnant reuse rate\n- sheets per order', fontsize=6.8, va='center', linespacing=1.4)
    ax.text(33, 17, 'reuse stock first', fontsize=6, color='#666666')
    save(fig, 'F12_standard_work')

if __name__ == '__main__':
    import sys
    for fn in [f1, f2, f4, f5, f6, f7, f8, f9, f10, f11, f12]: fn()
    f3('g5', 'F03a_layouts_g5'); f3('g6', 'F03b_layouts_g6')
