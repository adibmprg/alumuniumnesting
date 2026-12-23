import json, glob, sys, math, numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker
from matplotlib.patches import PathPatch, Rectangle, FancyBboxPatch, Patch
from matplotlib.path import Path
from matplotlib.lines import Line2D
from shapely.geometry import Polygon, box, LineString
from shapely import affinity
from shapely.strtree import STRtree
plt.rcParams.update({'font.family': 'Liberation Sans', 'font.size': 9, 'axes.titlesize': 9.5, 'axes.labelsize': 9, 'xtick.labelsize': 9, 'ytick.labelsize': 9, 'legend.fontsize': 9,
  'axes.linewidth': .6, 'xtick.major.width': .6, 'ytick.major.width': .6, 'xtick.major.size': 2.5, 'ytick.major.size': 2.5, 'axes.edgecolor': '#444', 'xtick.color': '#444', 'ytick.color': '#444', 'text.color': '#191919', 'axes.labelcolor': '#191919',
  'axes.spines.top': False, 'axes.spines.right': False, 'legend.frameon': False, 'savefig.dpi': 400, 'pdf.fonttype': 42, 'hatch.linewidth': .4, 'mathtext.fontset': 'custom', 'mathtext.rm': 'Liberation Sans', 'mathtext.it': 'Liberation Sans:italic'})
GR, LB, DB, OR, INK, SEC = '#c3c8cf', '#8fc0f5', '#1757ac', '#f08a4e', '#191919', '#3d3d3d'
MC = {'BB': GR, 'S2': LB, 'S10': DB}; ML = {'BB': 'Rectangle-based', 'S2': 'Outline-based, 2 s', 'S10': 'Outline-based'}
BK = dict(edgecolor=INK, linewidth=.6)
FW = 6.693
D = json.load(open('data/orders.json')); K = [k+str(b) for b in (1, 2, 3) for k in 'CTSM']; B2 = ['C2', 'T2', 'S2', 'M2']; NM = {k: D[k]['name'] for k in D}; PN = dict(C='Chair', T='Table', S='Bookshelf', M='Mixed')
def save(f, n): f.savefig(f'figs/{n}.png', facecolor='white'); f.savefig(f'figs/{n}.pdf', facecolor='white'); plt.close(f); print(n)
def tag(ax, s, x=0, y=1.03): ax.text(x, y, s, transform=ax.transAxes, ha='left', va='bottom', fontsize=9.5)
def ygrid(ax): ax.grid(axis='y', color='#e4e6ea', lw=.5); ax.set_axisbelow(True)
from shapely.geometry.polygon import orient
def draw(ax, g, fc='#dbe7f6', ec=DB, lw=.5, **kw):
    v, c = [], []; g = orient(g)
    for r in [g.exterior]+list(g.interiors):
        q = list(r.coords); v += q; c += [Path.MOVETO]+[Path.LINETO]*(len(q)-2)+[Path.CLOSEPOLY]
    ax.add_patch(PathPatch(Path(v, c), fc=fc, ec=ec, lw=lw, **kw))
def clean(ax): ax.set_xticks([]); ax.set_yticks([]); [s.set_visible(False) for s in ax.spines.values()]
def mv(g, x, y): return affinity.translate(g, x, y)
def mir(g): h = affinity.scale(g, -1, 1, origin=(0, 0)); return mv(h, -h.bounds[0], 0)

R = [json.loads(l) for q in sorted(glob.glob('results/orders_[01].jsonl')) for l in open(q)]
def rec(k, m, sp=1.0, seed=None, rot='90'):
    c = [r for r in R if (r['inst'], r['method'], r['sp'], r['rot']) == (k, m, sp, rot) and (seed is None or r['seed'] == seed)]
    c.sort(key=lambda r: (len(r['used']), sum(r['used']))); return c[len(c)//2] if seed is None else c[0]          # median run
def shapes(k, pl):
    P = {p['id']: p for p in D[k]['parts']}; o = []
    for i, r, x, y in pl: o.append(affinity.translate(affinity.rotate(Polygon(P[i]['exterior'], P[i]['holes']), r, origin=(0, 0)), x+5, y+5))
    return o
def sheet(ax, k, pl, used, base=False):
    ax.add_patch(Rectangle((0, 0), 2440, 1220, fc='#eceef1', ec='none'))
    if 2440-used >= 250: ax.add_patch(Rectangle((used, 0), 2440-used, 1220, fc='white', ec='#6b727c', hatch='////', lw=0))
    for g in shapes(k, pl): draw(ax, g, fc='#cfd3d9' if base else '#a9cbf2', ec='#4a4f57' if base else '#0f4a96', lw=.3)
    ax.add_patch(Rectangle((0, 0), 2440, 1220, fc='none', ec='#333', lw=.7)); ax.set_xlim(-12, 2452); ax.set_ylim(-12, 1232); ax.set_aspect('equal'); clean(ax)
LEG = [Patch(fc='#a9cbf2', ec='#0f4a96', lw=.5, label='Part (outline-based)'), Patch(fc='#cfd3d9', ec='#4a4f57', lw=.5, label='Part (rectangle-based)'), Patch(fc='#eceef1', ec='#6b727c', lw=.6, label='Skeleton scrap'), Patch(fc='white', ec='#6b727c', hatch='/////', lw=.4, label='Reusable remnant')]
df = pd.read_csv('results/ord_runs.csv') if len(sys.argv) < 2 else None
def ut(r): q = df[(df.inst == r['inst']) & (df.method == r['method']) & (df.sp == r['sp']) & (df.seed == r['seed']) & (df.rot.astype(str) == r['rot'])]; return q.util.iloc[0]

def frame():
    f = plt.figure(figsize=(FW, 4.1)); ax = f.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 160); ax.set_ylim(0, 95); clean(ax)
    st = [('Define', 'Material waste\nas object of\nimprovement'), ('Measure', 'Rectangle-based\nand published\nlayouts'), ('Analyse', 'Waste split, batch,\nspacing, rotation'), ('Improve', 'Outline-based and\nmixed nesting'), ('Control', 'Standard work and\nvisual indicators')]
    w = 27; gap = 5
    for i, (t, d) in enumerate(st):
        x = 2.5+i*(w+gap); ax.add_patch(Rectangle((x, 84), w, 8, fc=DB, ec='none')); ax.text(x+w/2, 88, t, color='white', ha='center', va='center', weight='bold', fontsize=9.5)
        ax.add_patch(Rectangle((x, 66), w, 18, fc='#f3f6fa', ec='#5f7694', lw=.6)); ax.text(x+w/2, 75, d, ha='center', va='center', fontsize=9, linespacing=1.3)
        if i < 4: ax.annotate('', (x+w+gap-.4, 79), (x+w+.4, 79), arrowprops=dict(arrowstyle='-|>', color='#444', lw=.8, shrinkA=0, shrinkB=0, mutation_scale=8))
    X = (2.5, 43, 95, 113)
    for x, t in zip(X, ('Lean waste', 'Counterpart in nesting', 'Type', 'Indicator')): ax.text(x, 58, t, weight='bold')
    ax.plot([2.5, 157.5], [56]*2, color='#444', lw=.8)
    rows = [('Over-processing, defects', 'Skeleton and internal cut-outs', 'Obvious', 'Scrap mass, utilisation'), ('Inventory', 'End remnant kept in stock', 'Buffer', 'Reusable remnant mass'), ('Over-production', 'Rounding up to whole sheets', 'Buffer', 'Sheets bought per order'), ('Waiting', 'Sheet loading and handling', 'Obvious', 'Sheets loaded per order'), ('Motion', 'Rapid moves of the head', 'Obvious', 'Rapid-travel length')]
    for i, r in enumerate(rows):
        y = 50.5-i*8.6
        for x, t in zip(X, r): ax.text(x, y, t, va='center', fontsize=9, color=('#a33d0a' if t == 'Buffer' else INK))
        ax.plot([2.5, 157.5], [y-4.3]*2, color='#dde1e7', lw=.5)
    ax.text(2.5, 6, 'Transport and unused talent are not changed by the placement decision.', fontsize=9, color=SEC); save(f, 'Fig01_framework')
PNM = {'C': ['Leg frame', 'Backrest frame', 'Side frame', 'Rail', 'Seat'], 'T': ['Leg profile', 'Bracket', 'Beam', 'Tray end', 'Lid', 'Tray panel', 'Tray side', 'Tray base', 'Table top'], 'S': ['Side panel A', 'Side panel B', 'Side panel C', 'Divider', 'Foot A', 'Foot B', 'Shelf', 'Back panel']}
def catalogue():
    n = 5; rows = []
    for k in 'CTS':
        P = [p for p in D[k+'0']['parts']]; mult = 1
        lab = list(range(len(P)))
        for i in range(0, len(P), n): rows.append((k if i == 0 else '', k, list(zip(lab, P))[i:i+n]))
    H = 1.42*len(rows); f = plt.figure(figsize=(FW, H)); rh = 1/len(rows); L0 = .115; cw = (1-L0)/n
    for r, (hd, k, cells) in enumerate(rows):
        y0 = 1-(r+1)*rh
        if hd:
            f.text(.008, y0+rh*.6, PN[k], weight='bold', fontsize=10, color=DB)
            if r: f.add_artist(Line2D([.008, .992], [y0+rh]*2, color='#d5dae1', lw=.6))
        for c, (i, p) in enumerate(cells):
            g = Polygon(p['exterior'], p['holes']); b = g.bounds
            if b[3] > 1.3*b[2]: g = affinity.rotate(g, 90, origin=(0, 0)); g = mv(g, -g.bounds[0], -g.bounds[1]); b = g.bounds
            ax = f.add_axes([L0+c*cw+.012, y0+rh*.32, cw-.024, rh*.6]); draw(ax, g, lw=.6); ax.set_aspect('equal'); ax.set_xlim(-.02*b[2], 1.02*b[2]); ax.set_ylim(-.02*b[3], 1.02*b[3]); clean(ax)
            q = p['demand']/(2 if k == 'C' else 1); f.text(L0+(c+.5)*cw, y0+rh*.15, f'{k.lower()}{i+1}: {b[2]:.0f} × {b[3]:.0f} mm\n{q:.0f} per product', ha='center', va='center', fontsize=9, color=SEC, linespacing=1.3)
    save(f, 'Fig02_parts')
def published():
    LAY = json.load(open('data/opendesk_layouts.json')); T = pd.read_csv('results/ord_published.csv').set_index('product'); rows = [('C', 0), ('T', 0), ('S', 0), ('S', 1)]; wid = FW/2-.42; h = wid/2; H = 4*(h+.27)+.62; f = plt.figure(figsize=(FW, H))
    f.text(.055, 1-.13/H, '(a) Published layout', fontsize=9.5, va='center'); f.text(.055+(wid+.36)/FW, 1-.13/H, '(b) Outline-based, same spacing', fontsize=9.5, va='center')
    for r, (k, i) in enumerate(rows):
        top = .3+r*(h+.27); y = 1-(top+h)/H; rc = rec(k+'0', 'S10', T.loc[k, 'spacing'])
        if i == 0: f.text(.012, y+h/H/2, PN[k], rotation=90, va='center', ha='center', weight='bold', color=DB, fontsize=9.5)
        G = [Polygon(g['exterior'], g['holes']) for g in LAY[k][i]]; G = [affinity.rotate(g, -90, origin=(0, 0)) for g in G]; x0 = min(g.bounds[0] for g in G); y0 = min(g.bounds[1] for g in G); G = [mv(g, 5-x0, 5-y0) for g in G]; u = max(g.bounds[2] for g in G); G2 = G
        ax = f.add_axes([.055, y, wid/FW, h/H]); sheetg(ax, G2, u, True); f.text(.055, y-.11/H, f'Sheet {i+1}: used length {u:.0f} mm', fontsize=9, color=SEC, va='center')
        if i < len(rc['used']): ax = f.add_axes([.055+(wid+.36)/FW, y, wid/FW, h/H]); sheet(ax, k+'0', rc['sheets'][i], rc['used'][i]); f.text(.055+(wid+.36)/FW, y-.11/H, f"Sheet {i+1}: used length {rc['used'][i]:.0f} mm", fontsize=9, color=SEC, va='center')
    H2 = [Patch(fc='#cfd3d9', ec='#4a4f57', lw=.5, label='Part (published)'), LEG[0], LEG[2], LEG[3]]; f.legend(handles=H2, loc='lower center', ncol=4, handlelength=1.6, columnspacing=1.8, bbox_to_anchor=(.5, 0)); save(f, 'Fig03_published')
def sheetg(ax, G, used, base):
    ax.add_patch(Rectangle((0, 0), 2440, 1220, fc='#eceef1', ec='none'))
    if 2440-used >= 250: ax.add_patch(Rectangle((used, 0), 2440-used, 1220, fc='white', ec='#6b727c', hatch='////', lw=0))
    for g in G: draw(ax, g, fc='#cfd3d9', ec='#4a4f57', lw=.35)
    ax.add_patch(Rectangle((0, 0), 2440, 1220, fc='none', ec='#333', lw=.7)); ax.set_xlim(-12, 2452); ax.set_ylim(-12, 1232); ax.set_aspect('equal'); clean(ax)
def compare(k, name):
    a, b = rec(k, 'BB'), rec(k, 'S10'); n = max(len(a['used']), len(b['used'])); wid = FW/2-.12; h = wid/2; H = n*(h+.27)+.62
    f = plt.figure(figsize=(FW, H))
    for col, (r, bs, t) in enumerate(((a, True, '(a) Rectangle-based'), (b, False, '(b) Outline-based'))):
        x0 = col*(FW/2+.06); f.text((x0+.03)/FW, 1-.14/H, f"{t}: {len(r['used'])} sheets, util. {ut(r):.1f}%", fontsize=9.5, va='center')
        for i, (pl, u) in enumerate(zip(r['sheets'], r['used'])):
            top = .3+i*(h+.27); ax = f.add_axes([(x0)/FW, 1-(top+h)/H, wid/FW, h/H]); sheet(ax, k, pl, u, bs); f.text((x0+.03)/FW, 1-(top+h+.11)/H, f'Sheet {i+1}: used length {min(u, 2440):.0f} mm', fontsize=9, color=SEC, va='center')
    f.legend(handles=LEG, loc='lower center', ncol=4, handlelength=1.4, columnspacing=1.1, handletextpad=.5, bbox_to_anchor=(.5, 0)); save(f, name)

def pooled():
    r = rec('M1', 'S10'); n = len(r['used']); wid = FW/2-.12; h = wid/2; nr = (n+1)//2; H = nr*(h+.27)+.36; f = plt.figure(figsize=(FW, H))
    for i, (pl, u) in enumerate(zip(r['sheets'], r['used'])):
        c, q = i%2, i//2; top = .04+q*(h+.27); x = c*(FW/2+.06)+.02; ax = f.add_axes([x/FW, 1-(top+h)/H, wid/FW, h/H]); sheet(ax, 'M1', pl, u); f.text(x/FW, 1-(top+h+.12)/H, f'Sheet {i+1}: used length {u:.0f} mm', fontsize=9, color=SEC, va='center')
    f.legend(handles=[LEG[0]]+LEG[2:], loc='lower center', ncol=3, bbox_to_anchor=(.5, 0)); save(f, 'Fig05_pooled')
def util():
    d = df[(df.sp == 1) & (df.rot.astype(str) == '90')]; f, axs = plt.subplots(1, 2, figsize=(FW, 3.1)); f.subplots_adjust(.075, .25, .99, .81, wspace=.2)
    for ax, c, t in zip(axs, ('util', 'scrap'), ('(a) Layout utilisation (%)', '(b) Scrap per kit (kg)')):
        for a, k in enumerate('CTSM'):
            for b in (1, 2, 3):
                x = a*3.8+b-1; q = d[d.inst == f'{k}{b}']; dv = b if c == 'scrap' else 1; B_, S_ = q[q.method == 'BB'][c].mean()/dv, q[q.method == 'S10'][c]/dv
                ax.bar(x-.21, B_, .4, color=GR, hatch='////', **BK); ax.bar(x+.21, S_.mean(), .4, color=DB, **BK); ax.errorbar(x+.21, S_.mean(), yerr=S_.std(), fmt='none', ecolor=INK, elinewidth=.9, capsize=1.5, capthick=.7)
        ax.set_xticks([a*3.8+b for a in range(4) for b in (0, 1, 2)]); ax.set_xticklabels(['1', '2', '3']*4); ygrid(ax); tag(ax, t); ax.tick_params(axis='x', length=0)
        for a, k in enumerate('CTSM'): ax.text(a*3.8+1, -.135, PN[k], transform=ax.get_xaxis_transform(), ha='center', va='top', fontsize=9)
    axs[0].set_ylim(0, 100); f.legend(handles=[Patch(fc=GR, ec=INK, lw=.6, hatch='////', label=ML['BB']), Patch(fc=DB, ec=INK, lw=.6, label=ML['S10'])], loc='upper center', ncol=2, bbox_to_anchor=(.5, 1.0)); f.text(.5, .015, 'Batch size (kits) and product', ha='center', fontsize=9); save(f, 'Fig06_utilisation')
def mass():
    d = df[(df.sp == 1) & (df.rot.astype(str) == '90')].groupby(['inst', 'method']).mean(numeric_only=True); f, ax = plt.subplots(figsize=(FW, 3.05)); f.subplots_adjust(.335, .15, .975, .885); y = 0; yt, yl = [], []
    CC = [('part', 'Parts', DB, 'white'), ('cut', 'Internal cut-outs', LB, INK), ('skel', 'Skeleton', OR, INK), ('rem', 'Reusable remnant', '#dfe3e8', INK)]
    for k in B2:
        c0 = y
        for m in ('BB', 'S10'):
            r = d.loc[(k, m)]; tot = r.part+r.cut+r.skel+r['rem']; l = 0
            for c, lab, col, tc in CC:
                v = 100*r[c]/tot; ax.barh(y, v, .82, left=l, color=col, hatch={'skel': '////', 'cut': 'xxxx'}.get(c, ''), **BK)
                if v > 4: ax.text(l+v/2, y, f'{v:.0f}', ha='center', va='center', color=tc, fontsize=9, bbox=(dict(fc=col, ec='none', pad=1) if c == 'skel' else None))
                l += v
            yt.append(y); yl.append(f"{ML[m]} ({tot:.0f} kg)"); y += 1
        ax.text(-.515, c0+.5, PN[k[0]], transform=ax.get_yaxis_transform(), weight='bold', color=DB, va='center', ha='left', fontsize=9); y += .55
    ax.set_yticks(yt); ax.set_yticklabels(yl); ax.tick_params(axis='y', length=0); ax.invert_yaxis(); ax.set_xlim(0, 100); ax.set_xlabel('Share of purchased aluminium (%)'); ax.spines['left'].set_visible(False)
    f.legend(handles=[Patch(fc=c[2], ec=INK, lw=.6, hatch={'skel': '////', 'cut': 'xxxx'}.get(c[0], ''), label=c[1]) for c in CC], loc='upper center', ncol=4, bbox_to_anchor=(.55, 1.0)); save(f, 'Fig07_mass_balance')
def poolfig():
    p = pd.read_csv('results/ord_pool.csv'); f, axs = plt.subplots(1, 3, figsize=(FW, 2.6)); f.subplots_adjust(.06, .175, .99, .78, wspace=.26)
    for ax, c, t, dv in zip(axs, ('sheets', 'scrap', 'rem'), ('(a) Sheets bought', '(b) Scrap (kg)', '(c) Reusable remnant (kg)'), (1, 1, 1)):
        q = p[p.method == 'S10'].set_index('batch')
        for i, (h, col) in enumerate((('sep', LB), ('pool', DB))):
            v = q[f'{c}_{h}']; x = np.arange(3)+(i-.5)*.36; ax.bar(x, v, .34, color=col, hatch='....' if h == 'sep' else '', **BK); [ax.text(a, b_, f'{b_:.1f}' if c == 'sheets' and abs(b_-round(b_)) > .05 else f'{b_:.0f}', ha='center', va='bottom', fontsize=9) for a, b_ in zip(x, v)]
        ax.set_xticks(range(3)); ax.set_xticklabels(['1', '2', '3']); ygrid(ax); tag(ax, t); ax.set_ylim(0, ax.get_ylim()[1]*1.06); ax.set_xlabel('Batch size (kits)'); ax.yaxis.set_major_locator(matplotlib.ticker.MaxNLocator(5, integer=True))
    f.legend(handles=[Patch(fc=LB, ec=INK, lw=.6, hatch='....', label='Nested per product'), Patch(fc=DB, ec=INK, lw=.6, label='Nested as a mixed batch')], loc='upper center', ncol=2, bbox_to_anchor=(.5, 1.0)); save(f, 'Fig08_pooling')
LS_ = {'BB': dict(color='#5b626c', ls='--', marker='s', mfc='white', lw=1.4, ms=4.2), 'S10': dict(color=DB, ls='-', marker='o', lw=1.6, ms=4.2)}
def spacing():
    d = df[(df.rot.astype(str) == '90') & df.inst.isin(B2)].groupby(['method', 'inst', 'sp']).consumed.mean().unstack(); f, axs = plt.subplots(1, 4, figsize=(FW, 2.4)); f.subplots_adjust(.075, .2, .99, .78, wspace=.3)
    for ax, k in zip(axs, B2):
        for m in ('BB', 'S10'): ax.plot(d.columns, d.loc[(m, k)]/1000, **LS_[m])
        ygrid(ax); ax.set_title(PN[k[0]], loc='left'); ax.set_xticks([1, 3, 5]); ax.set_ylim(0, d.loc[('BB', k)].max()/1000*1.12)
    axs[0].set_ylabel('Consumed length (m)'); f.supxlabel('Minimum spacing between parts (mm)', fontsize=9, y=.01); f.legend(handles=[Line2D([], [], label=ML[m], **LS_[m]) for m in ('BB', 'S10')], loc='upper center', ncol=2, bbox_to_anchor=(.53, 1.0)); save(f, 'Fig09_spacing')
def sens():
    S = json.load(open('results/ord_summary.json')); mc = np.load('results/ord_mc.npy'); f = plt.figure(figsize=(FW, 2.5)); ax = f.add_axes([.3, .18, .3, .68]); T = sorted(S['tor'].items(), key=lambda q: abs(q[1][1]-q[1][0]))
    lo_, hi_ = min(min(v) for _, v in T), max(max(v) for _, v in T); sp = hi_-lo_
    for i, (n, v) in enumerate(T):
        a, b = min(v), max(v); ax.barh(i, max(b-a, sp*.004), left=a, height=.5, color=DB, zorder=1); ax.text(b+sp*.03, i, f'{a:.1f}–{b:.1f}', va='center', fontsize=9)
    ax.axvline(S['base'], color='#b84a14', lw=1.4, ls='--'); ax.set_yticks(range(len(T))); ax.set_yticklabels([n.replace(' (', '\n(') for n, _ in T], fontsize=9); ax.tick_params(axis='y', length=0); ax.set_xlim(lo_-sp*.06, hi_+sp*.6); ax.set_xlabel('Mean cost saving (%)'); tag(ax, f"(a) One at a time")
    a2 = f.add_axes([.69, .18, .3, .68]); a2.hist(mc, bins=36, color=LB, edgecolor=INK, lw=.4); ygrid(a2); y = a2.get_ylim()[1]
    a2.set_ylim(0, y*1.16)
    for q, ls in ((5, '--'), (50, '-'), (95, '--')): p = np.percentile(mc, q); a2.plot([p]*2, [0, y], color=INK, lw=.9, ls=ls); a2.text(p, y*1.02, f'P{q}\n' if 0 else f'{p:.1f}', ha='center', va='bottom', fontsize=9)
    a2.set_xlabel('Mean cost saving (%)'); a2.set_ylabel('Draws'); tag(a2, '(b) Monte Carlo'); save(f, 'Fig10_sensitivity')
def flow():
    f = plt.figure(figsize=(FW, 3.1)); ax = f.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 160); ax.set_ylim(0, 70); clean(ax)
    def bx(x, y, w, h, t, b='', fc='#f3f6fa', ec='#5f7694'):
        ax.add_patch(Rectangle((x, y), w, h, fc=fc, ec=ec, lw=.8)); ax.text(x+w/2, y+h-4, t, ha='center', va='center', weight='bold', fontsize=9); ax.text(x+w/2, y+(h-7)/2, b, ha='center', va='center', fontsize=9, linespacing=1.3)
    def ar(p): ax.plot(*zip(*p[:-1], p[-1]), color='#444', lw=.9, solid_joinstyle='miter'); ax.annotate('', p[-1], p[-2], arrowprops=dict(arrowstyle='-|>', color='#444', lw=.9, shrinkA=0, shrinkB=0, mutation_scale=9))
    S = [('1  Order', 'Release a mixed\nbatch of one\nsheet grade'), ('2  Remnant', 'Search register\nfor a fitting\nremnant'), ('3  Nest', 'Nest true outlines;\nspacing = kerf\nplus margin'), ('4  Compare', 'Two layouts by\nsheets, then\nscrap mass'), ('5  Cut', 'Cut parts and\nweigh skeleton\nscrap')]
    for i, (t, b) in enumerate(S):
        x = 2.5+i*32; bx(x, 45, 27, 21, t, b)
        if i < 4: ar([(x+27, 55.5), (x+32, 55.5)])
    bx(98.5, 16, 59, 18, '6  End remnant ≥ 250 mm?', 'Yes: label, register (buffer waste)\nNo: sell as scrap (obvious waste)', '#fff4ee', '#a33d0a'); ar([(144, 45), (144, 34)]); ar([(98.5, 25), (48, 25), (48, 45)]); ax.text(73, 27.2, 'Remnant returns to buffer', ha='center', fontsize=9, color=SEC)
    ax.plot([2.5, 157.5], [10.5]*2, color='#d5dae1', lw=.6); ax.text(2.5, 5, 'Weekly indicators:', weight='bold', va='center', fontsize=9); ax.text(35, 5, 'scrap share of consumed mass (%)  |  remnant reuse rate (%)  |  sheets per order', va='center', fontsize=9); save(f, 'Fig11_standard_work')

if __name__ == '__main__':
    frame(); catalogue(); flow()
    if len(sys.argv) < 2: published(); compare('C2', 'Fig04_chair'); pooled(); util(); mass(); poolfig(); spacing(); sens()
