import json, glob, sys, math, numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import PathPatch, Rectangle, FancyBboxPatch, Patch
from matplotlib.path import Path
from matplotlib.lines import Line2D
from shapely.geometry import Polygon, box, LineString
from shapely import affinity
from shapely.strtree import STRtree
import products as pr
plt.rcParams.update({'font.family': 'Liberation Sans', 'font.size': 8, 'axes.titlesize': 8.5, 'axes.labelsize': 8, 'xtick.labelsize': 7.5, 'ytick.labelsize': 7.5, 'legend.fontsize': 7.5,
  'axes.linewidth': .6, 'xtick.major.width': .6, 'ytick.major.width': .6, 'xtick.major.size': 2.5, 'ytick.major.size': 2.5, 'axes.edgecolor': '#444', 'xtick.color': '#444', 'ytick.color': '#444', 'text.color': '#191919', 'axes.labelcolor': '#191919',
  'axes.spines.top': False, 'axes.spines.right': False, 'legend.frameon': False, 'savefig.dpi': 400, 'pdf.fonttype': 42, 'hatch.linewidth': .4, 'mathtext.fontset': 'custom', 'mathtext.rm': 'Liberation Sans', 'mathtext.it': 'Liberation Sans:italic'})
GR, LB, DB, OR, INK, SEC = '#9aa1ab', '#84b9f3', '#1757ac', '#f47230', '#191919', '#666666'
MC = {'BB': GR, 'S2': LB, 'S10': DB}; ML = {'BB': 'Bounding box', 'S2': 'Sparrow, 2 s', 'S10': 'Sparrow, 10 s'}
FW = 6.3
D = json.load(open('data/household_products.json')); K = list(D); NM = {k: D[k]['name'] for k in K}
def save(f, n): f.savefig(f'figs/{n}.png', facecolor='white'); f.savefig(f'figs/{n}.pdf', facecolor='white'); plt.close(f); print(n)
def tag(ax, s, x=0, y=1.03): ax.text(x, y, s, transform=ax.transAxes, ha='left', va='bottom', fontsize=8.5)
def ygrid(ax): ax.grid(axis='y', color='#e4e6ea', lw=.5); ax.set_axisbelow(True)
def draw(ax, g, fc='#dbe7f6', ec=DB, lw=.5, **kw):
    v, c = [], []
    for r in [g.exterior]+list(g.interiors):
        q = list(r.coords); v += q; c += [Path.MOVETO]+[Path.LINETO]*(len(q)-2)+[Path.CLOSEPOLY]
    ax.add_patch(PathPatch(Path(v, c), fc=fc, ec=ec, lw=lw, **kw))
def clean(ax): ax.set_xticks([]); ax.set_yticks([]); [s.set_visible(False) for s in ax.spines.values()]
def mv(g, x, y): return affinity.translate(g, x, y)
def mir(g): h = affinity.scale(g, -1, 1, origin=(0, 0)); return mv(h, -h.bounds[0], 0)

def frame():
    f = plt.figure(figsize=(FW, 3.35)); ax = f.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 160); ax.set_ylim(0, 85); clean(ax)
    st = [('Define', 'Material waste in\naluminium nesting'), ('Measure', 'Bounding-box layout:\nscrap, sheets, cost'), ('Analyse', 'Spacing, rotation,\nsearch budget,\nshared edges'), ('Improve', 'Shape-aware nesting,\nremnant reuse'), ('Control', 'Standard work and\nweekly indicators')]
    w = 27; gap = 5
    for i, (t, d) in enumerate(st):
        x = 2.5+i*(w+gap); ax.add_patch(Rectangle((x, 74), w, 8, fc=DB, ec='none')); ax.text(x+w/2, 78, t, color='white', ha='center', va='center', weight='bold', fontsize=8.5)
        ax.add_patch(Rectangle((x, 56), w, 18, fc='#f3f6fa', ec='#c9d3e0', lw=.6)); ax.text(x+w/2, 65, d, ha='center', va='center', fontsize=7.3, linespacing=1.3)
        if i < 4: ax.annotate('', (x+w+gap-.4, 69), (x+w+.4, 69), arrowprops=dict(arrowstyle='-|>', color='#444', lw=.8, shrinkA=0, shrinkB=0, mutation_scale=8))
    ax.text(2.5, 48.5, 'Lean waste', weight='bold'); ax.text(50, 48.5, 'Counterpart in nesting', weight='bold'); ax.text(107, 48.5, 'Indicator', weight='bold'); ax.plot([2.5, 157.5], [46.5]*2, color='#444', lw=.8)
    rows = [('Defects, over-processing', 'Skeleton and internal cut-outs', 'Scrap mass, layout utilisation'), ('Inventory', 'End remnants kept in stock', 'Reusable remnant mass'), ('Waiting', 'Sheet loading and handling', 'Sheets per order'), ('Motion', 'Rapid moves of the cutting head', 'Rapid-travel length'), ('Over-production', 'Rounding up to whole sheets', 'Unused length of the last sheet')]
    for i, r in enumerate(rows):
        y = 41.5-i*8.3
        for x, t in zip((2.5, 50, 107), r): ax.text(x, y, t, va='center', fontsize=7.8)
        ax.plot([2.5, 157.5], [y-4.15]*2, color='#dde1e7', lw=.5)
    save(f, 'Fig01_framework')

def prods():
    f, axs = plt.subplots(1, 5, figsize=(FW, 1.72), gridspec_kw=dict(width_ratios=[1.35, 1, 1, .9, 1.05])); f.subplots_adjust(.01, .13, .99, 1, wspace=.08)
    a = axs[0]; pk = pr.picket()
    for i in range(7): draw(a, mv(pk, 10+i*233, 0), lw=.4)
    for y in (90, 780): draw(a, mv(pr.fence_rail(), 0, y), fc='#b9cfec', lw=.4)
    for i in range(6):
        cx = 10+i*233+40+116.5
        for g, y in ((pr.c_scroll(), 590), (pr.s_scroll(), 305), (pr.diamond(), 125+15)): b = g.bounds; draw(a, mv(g, cx-b[2]/2, y-(12 if y == 140 else 0)), fc='#f9d3bf', ec='#b84a14', lw=.4)
    a = axs[1]; L = pr.table_leg()
    draw(a, box(0, 420, 600, 432), fc='#b9cfec'); draw(a, mv(L, 40, 0)); draw(a, mv(mir(L), 600-190, 0)); draw(a, mv(pr.cross_brace(), 20, 340), fc='#f9d3bf', ec='#b84a14')
    draw(a, mv(affinity.scale(pr.round_top(), 1, .42, origin=(0, 0)), 0, 520)); a.plot([0, 0], [432, 640], color=SEC, lw=.4, ls=':'); a.plot([600, 600], [432, 640], color=SEC, lw=.4, ls=':')
    a = axs[2]; draw(a, pr.chair_side()); draw(a, box(20, 455, 425, 465), fc='#b9cfec'); draw(a, mv(affinity.scale(pr.armrest(), 1.0, 1, origin=(0, 0)), 20, 600), fc='#f9d3bf', ec='#b84a14')
    x0 = 540; draw(a, box(x0, 0, x0+35, 860)); draw(a, box(x0+385, 0, x0+420, 860)); b = pr.backrest(); draw(a, mv(b, x0+210-b.bounds[2]/2, 560), fc='#f9d3bf', ec='#b84a14'); draw(a, box(x0-5, 455, x0+425, 465), fc='#b9cfec'); draw(a, mv(pr.stretcher(), x0+20, 150), fc='#b9cfec')
    a = axs[3]; h = pr.house_plate(); draw(a, affinity.scale(h, 1.5, 1.5, origin=(0, 0))); c = h.bounds[2]*.75
    d1, d2 = pr.glyph('2', 200), pr.glyph('7', 200); s = d1.bounds[2]+d2.bounds[2]+18; draw(a, mv(d1, c-s/2, 28), fc='#f9d3bf', ec='#b84a14'); draw(a, mv(d2, c-s/2+d1.bounds[2]+18, 28), fc='#f9d3bf', ec='#b84a14')
    a = axs[4]; br = pr.shelf_bracket(); kh = pr.key_holder(); jh = pr.j_hook()
    draw(a, box(0, 610, 800, 622), fc='#b9cfec'); draw(a, mv(br, 0, 380)); draw(a, mv(mir(br), 800-br.bounds[2], 380)); draw(a, mv(kh, 250, 400), fc='#f9d3bf', ec='#b84a14')
    for i in range(5): draw(a, mv(jh, 40+i*158, 60), fc='#f9d3bf', ec='#b84a14')
    for a, t, l in zip(axs, 'abcde', ['Fence panel', 'Table', 'Chair', 'House number', 'Wall shelf, hooks']):
        a.set_aspect('equal'); a.autoscale_view(); a.margins(.03); clean(a); a.set_anchor('S'); f.text((a.get_position().x0+a.get_position().x1)/2, .05, f'({t}) {l}', ha='center', va='center', fontsize=8)
    save(f, 'Fig02_products')

def catalogue():
    f = plt.figure(figsize=(FW, 6.7)); rows = ['P1', 'P2', 'P3', 'P4', 'P5']; n = 6; L0 = .105; cw = (1-L0)/n; rh = 1/5
    for r, k in enumerate(rows):
        y0 = 1-(r+1)*rh; f.text(.008, y0+rh*.56, k, weight='bold', fontsize=9, color=DB); f.text(.008, y0+rh*.52, NM[k].replace(' ', '\n'), fontsize=8, va='top', linespacing=1.15)
        if r: f.add_artist(Line2D([.008, .992], [y0+rh]*2, color='#d5dae1', lw=.6))
        P = D[k]['parts']; cells = [(p['name'], [p]) for p in P] if k != 'P4' else [('Plate', [P[0]]), ('House plate', [P[1]]), ('Digits 0–4', P[2:7]), None, ('Digits 5–9', P[7:12]), None]
        for c, cell in enumerate(cells):
            if cell is None: continue
            wide = 2 if cell[0].startswith('Digits') else 1
            ax = f.add_axes([L0+c*cw+.012, y0+rh*.32, cw*wide-.024, rh*.60]); x = 0
            for p in cell[1]:
                g = Polygon(p['exterior'], p['holes'])
                if g.bounds[3] > 1.6*g.bounds[2] and len(cell[1]) == 1 and g.bounds[3] < 500: pass
                draw(ax, mv(g, x, 0), lw=.6); x += g.bounds[2]+25; h = g.bounds[3]; w = g.bounds[2]
            ax.set_aspect('equal'); W_ = x-25; ax.set_xlim(-.02*W_, 1.02*W_); ax.set_ylim(-.02*h, 1.02*h); clean(ax)
            size = f'{w:.0f} × {h:.0f} mm' if len(cell[1]) == 1 else 'height 200 mm'; q = f"{cell[1][0]['demand']} pcs" + (' each' if len(cell[1]) > 1 else '')
            xc = L0+(c+wide/2)*cw; f.text(xc, y0+rh*.23, cell[0], ha='center', va='center', fontsize=8); f.text(xc, y0+rh*.105, f'{size}\n{q}', ha='center', va='center', fontsize=7, color=SEC, linespacing=1.25)
    save(f, 'Fig03_parts')

R = [json.loads(l) for q in sorted(glob.glob('results/products_[01].jsonl')) for l in open(q)]
def rec(k, m, sp=1.0, seed=None, rot='90'):
    c = [r for r in R if (r['inst'], r['method'], r['sp'], r['rot']) == (k, m, sp, rot) and (seed is None or r['seed'] == seed)]
    c.sort(key=lambda r: (len(r['used']), sum(r['used']))); return c[len(c)//2] if seed is None else c[0]          # median run
def shapes(k, pl):
    P = {p['id']: p for p in D[k]['parts']}; o = []
    for i, r, x, y in pl: o.append(affinity.translate(affinity.rotate(Polygon(P[i]['exterior'], P[i]['holes']), r, origin=(0, 0)), x+5, y+5))
    return o
def sheet(ax, k, pl, used, base=False):
    ax.add_patch(Rectangle((0, 0), 2440, 1220, fc='#eceef1', ec='none'))
    if 2440-used >= 250: ax.add_patch(Rectangle((used, 0), 2440-used, 1220, fc='white', ec='#9aa1ab', hatch='////', lw=0))
    for g in shapes(k, pl): draw(ax, g, fc='#cfd3d9' if base else '#a9cbf2', ec='#4a4f57' if base else '#0f4a96', lw=.3)
    ax.add_patch(Rectangle((0, 0), 2440, 1220, fc='none', ec='#333', lw=.7)); ax.set_xlim(-12, 2452); ax.set_ylim(-12, 1232); ax.set_aspect('equal'); clean(ax)
LEG = [Patch(fc='#a9cbf2', ec='#0f4a96', lw=.5, label='Part (Sparrow)'), Patch(fc='#cfd3d9', ec='#4a4f57', lw=.5, label='Part (bounding box)'), Patch(fc='#eceef1', ec='#aaa', lw=.4, label='Skeleton scrap'), Patch(fc='white', ec='#9aa1ab', hatch='/////', lw=.4, label='Reusable remnant')]
df = pd.read_csv('results/products_runs.csv') if len(sys.argv) < 2 else None
def ut(r): q = df[(df.inst == r['inst']) & (df.method == r['method']) & (df.sp == r['sp']) & (df.seed == r['seed']) & (df.rot.astype(str) == r['rot'])]; return q.util.iloc[0]
def compare(k, name):
    a, b = rec(k, 'BB'), rec(k, 'S10'); n = max(len(a['used']), len(b['used'])); wid = FW/2-.12; h = wid/2; H = n*(h+.2)+.62
    f = plt.figure(figsize=(FW, H))
    for col, (r, bs, t) in enumerate(((a, True, '(a) Bounding box'), (b, False, '(b) Sparrow, 10 s'))):
        x0 = col*(FW/2+.06); f.text((x0+.03)/FW, 1-.14/H, f"{t}: {len(r['used'])} sheets, utilisation {ut(r):.1f}%", fontsize=8.5, va='center')
        for i, (pl, u) in enumerate(zip(r['sheets'], r['used'])):
            top = .3+i*(h+.2); ax = f.add_axes([(x0)/FW, 1-(top+h)/H, wid/FW, h/H]); sheet(ax, k, pl, u, bs); f.text((x0+.03)/FW, 1-(top+h+.085)/H, f'Sheet {i+1}: used length {min(u, 2440):.0f} mm', fontsize=7, color=SEC, va='center')
    f.legend(handles=LEG, loc='lower center', ncol=4, handlelength=1.6, columnspacing=1.8, bbox_to_anchor=(.5, 0)); save(f, name)
def gallery():
    ks = ['P1', 'P2', 'P4', 'P5', 'P6']; wid = 2.72; h = wid/2; lab = .62; H = 5*(h+.14)+.4; f = plt.figure(figsize=(FW, H))
    for i, k in enumerate(ks):
        r = rec(k, 'S10'); top = .04+i*(h+.14); f.text(0.005, 1-(top+h/2-.1)/H, k, weight='bold', color=DB, fontsize=9, va='center'); f.text(.005, 1-(top+h/2+.0)/H, NM[k].replace(' ', '\n'), va='top', fontsize=7.8, linespacing=1.15)
        for j, (pl, u) in enumerate(zip(r['sheets'][:2], r['used'])): ax = f.add_axes([(lab+j*(wid+.12))/FW+.012, 1-(top+h)/H, wid/FW, h/H]); sheet(ax, k, pl, u)
    f.legend(handles=[LEG[0]]+LEG[2:], loc='lower center', ncol=3, bbox_to_anchor=(.53, 0)); save(f, 'Fig05_layouts_all')

def util():
    d = df[(df.sp == 1) & (df.rot.astype(str) == '90')]; f, axs = plt.subplots(1, 2, figsize=(FW, 2.9), gridspec_kw=dict(width_ratios=[1.75, 1])); f.subplots_adjust(.075, .22, .99, .81, wspace=.27); w = .26; ax = axs[0]
    for i, m in enumerate(MC):
        g = d[d.method == m].groupby('inst').util; mu = g.mean().reindex(K); x = np.arange(6)+(i-1)*w; ax.bar(x, mu, w-.025, color=MC[m], label=ML[m])
        if m != 'BB': ax.errorbar(x, mu, yerr=g.std().reindex(K), fmt='none', ecolor=INK, elinewidth=.7, capsize=1.8, capthick=.7)
        if m != 'S2': [ax.text(a, b+(e if e == e else 0)+1.3, f'{b:.0f}', ha='center', va='bottom', fontsize=7) for a, b, e in zip(x, mu, g.std().reindex(K))]
    ax.set_xticks(range(6)); ax.set_xticklabels([f"{k}\n{NM[k].replace(' ', chr(10))}" for k in K], fontsize=7.2, linespacing=1.15); ax.set_ylim(0, 100); ax.set_ylabel('Layout utilisation (%)'); ygrid(ax); tag(ax, '(a) Utilisation')
    ax = axs[1]
    for i, m in enumerate(MC): v = d[d.method == m].groupby('inst').sheet_eq.mean().reindex(K); ax.scatter(v, np.arange(6), s=30, color=MC[m], zorder=3, edgecolor='white', lw=.6)
    lo, hi = [d[d.method == m].groupby('inst').sheet_eq.mean().reindex(K) for m in ('S10', 'BB')]; ax.hlines(np.arange(6), lo, hi, color='#cfd5dd', lw=1.6, zorder=1); ax.set_yticks(range(6)); ax.set_yticklabels(K); ax.invert_yaxis(); ax.set_xlabel('Sheets consumed per order'); ax.set_xlim(0, 3); ax.grid(axis='x', color='#e4e6ea', lw=.5); ax.set_axisbelow(True); tag(ax, '(b) Material consumed')
    f.legend(handles=[Patch(fc=MC[m], label=ML[m]) for m in MC], loc='upper center', ncol=3, bbox_to_anchor=(.5, 1.0)); save(f, 'Fig06_utilisation')
def mass():
    d = df[(df.sp == 1) & (df.rot.astype(str) == '90')].groupby(['inst', 'method']).mean(numeric_only=True); f, ax = plt.subplots(figsize=(FW, 3.7)); f.subplots_adjust(.2, .11, .98, .9); y = 0; yt, yl = [], []
    CC = [('part', 'Parts', DB, 'white'), ('cut', 'Internal cut-outs', LB, INK), ('skel', 'Skeleton', OR, 'white'), ('rem', 'Reusable remnant', '#dfe3e8', INK)]
    for k in K:
        c0 = y
        for m in ('BB', 'S10'):
            r = d.loc[(k, m)]; l = 0
            for c, lab, col, tc in CC:
                ax.barh(y, r[c], .82, left=l, color=col, edgecolor='white', lw=.8)
                if r[c] > 2.1: ax.text(l+r[c]/2, y, f'{r[c]:.1f}', ha='center', va='center', color=tc, fontsize=7)
                l += r[c]
            yt.append(y); yl.append('Bounding box' if m == 'BB' else 'Sparrow, 10 s'); y += 1
        ax.text(-.235, c0+.5, f'{k}', transform=ax.get_yaxis_transform(), weight='bold', color=DB, va='center', fontsize=8.5); y += .55
    ax.set_yticks(yt); ax.set_yticklabels(yl); ax.tick_params(axis='y', length=0); ax.invert_yaxis(); ax.set_xlabel('Purchased aluminium per order (kg)'); ax.grid(axis='x', color='#e4e6ea', lw=.5); ax.set_axisbelow(True); ax.spines['left'].set_visible(False)
    f.legend(handles=[Patch(fc=c[2], label=c[1]) for c in CC], loc='upper center', ncol=4, bbox_to_anchor=(.57, 1.0)); save(f, 'Fig07_mass_balance')
def cost():
    S = json.load(open('results/products_summary.json')); f, axs = plt.subplots(1, 2, figsize=(FW, 2.55), sharey=True); f.subplots_adjust(.17, .17, .985, .82, wspace=.1)
    for ax, c, t in zip(axs, ('scrap', 'cost'), ('(a) Scrap mass', '(b) Net material cost')):
        for i, (m, o) in enumerate((('S2', -.19), ('S10', .19))):
            v = [S[f'{c}_{m}'][k] for k in K]; ax.barh(np.arange(6)+o, v, .35, color=MC[m]); [ax.text(b+(.8 if c == 'scrap' else .5), a+o, f'{b:.1f}', va='center', fontsize=7) for a, b in enumerate(v)]
        ax.set_xlabel('Reduction relative to bounding box (%)'); ax.grid(axis='x', color='#e4e6ea', lw=.5); ax.set_axisbelow(True); tag(ax, t); ax.set_xlim(0, ax.get_xlim()[1]*1.08)
    axs[0].set_yticks(range(6)); axs[0].set_yticklabels([f'{k}  {NM[k]}' for k in K]); axs[0].invert_yaxis(); axs[0].tick_params(axis='y', length=0); axs[1].tick_params(axis='y', length=0)
    f.legend(handles=[Patch(fc=MC[m], label=ML[m]) for m in ('S2', 'S10')], loc='upper center', ncol=2, bbox_to_anchor=(.57, 1.0)); save(f, 'Fig08_savings')
def spacing():
    d = df[(df.method == 'S10') & (df.rot.astype(str) == '90')].groupby(['inst', 'sp']).consumed.mean().unstack(); e = df[(df.method == 'BB')].groupby(['inst', 'sp']).consumed.mean().unstack(); f, axs = plt.subplots(2, 3, figsize=(FW, 3.5), sharex=True); f.subplots_adjust(.085, .115, .99, .855, hspace=.42, wspace=.25)
    for ax, k in zip(axs.ravel(), K):
        for q, c in ((e, GR), (d, DB)): ax.plot(q.columns, q.loc[k]/1000, '-o', color=c, lw=1.4, ms=3.8, mec='white', mew=.5)
        ygrid(ax); ax.set_title(f'{k} {NM[k]}', loc='left'); ax.set_xticks([.2, 1, 2, 3, 5]); ax.set_xticklabels(['0.2', '1', '2', '3', '5']); ax.set_ylim(0, max(e.loc[k])/1000*1.12)
    f.supylabel('Consumed sheet length (m)', fontsize=8, x=.005); f.supxlabel('Minimum spacing between parts (mm)', fontsize=8, y=.005)
    f.legend(handles=[Line2D([], [], color=GR, marker='o', ms=4, label=ML['BB']), Line2D([], [], color=DB, marker='o', ms=4, label=ML['S10'])], loc='upper center', ncol=2, bbox_to_anchor=(.53, 1.0)); save(f, 'Fig09_spacing')
def common():
    f = plt.figure(figsize=(FW, 2.45)); ax = f.add_axes([.075, .185, .3, .68]); v = df[(df.method == 'S10') & (df.rot.astype(str) == '90') & (df.sp == .2)].groupby('inst').clp.mean().reindex(K); ax.bar(range(6), v, .62, color=DB); [ax.text(i, a+.4, f'{a:.1f}', ha='center', fontsize=7) for i, a in enumerate(v)]
    ax.set_xticks(range(6)); ax.set_xticklabels(K); ax.set_ylabel('Shareable cut length (%)'); ygrid(ax); tag(ax, '(a) Upper bound at 0.2 mm'); ax.set_ylim(0, max(v)*1.15)
    k = v.idxmax(); r = rec(k, 'S10', .2, 1); sh = shapes(k, r['sheets'][0]); a2 = f.add_axes([.41, .1, .585, .765]); a2.add_patch(Rectangle((0, 0), 2440, 1220, fc='#eceef1', ec='none')); t = STRtree(sh)
    for g in sh: draw(a2, g, fc='white', ec='#7d848e', lw=.3)
    for i, g in enumerate(sh):
        for j in t.query(g.buffer(1)):
            if j <= i: continue
            s = g.exterior.intersection(sh[j].buffer(.5))
            for q in getattr(s, 'geoms', [s]):
                if q.geom_type == 'LineString' and q.length > 3: a2.plot(*q.xy, color=OR, lw=1.5, solid_capstyle='butt')
    a2.add_patch(Rectangle((0, 0), 2440, 1220, fc='none', ec='#333', lw=.7)); a2.set_xlim(-10, 2450); a2.set_ylim(-10, 1230); a2.set_aspect('equal'); a2.set_anchor('N'); clean(a2); tag(a2, f'(b) {k} {NM[k]}, sheet 1: shareable edges in orange'); save(f, 'Fig10_common_line'); return k
def sens():
    S = json.load(open('results/products_summary.json')); mc = np.load('results/products_mc.npy'); f = plt.figure(figsize=(FW, 2.5)); ax = f.add_axes([.295, .175, .32, .7]); T = sorted(S['tor'].items(), key=lambda q: abs(q[1][1]-q[1][0]))
    lo_, hi_ = min(min(v) for _, v in T), max(max(v) for _, v in T); sp = hi_-lo_
    for i, (n, v) in enumerate(T):
        a, b = min(v), max(v); ax.barh(i, max(b-a, sp*.004), left=a, height=.5, color=DB); ax.text(b+sp*.03, i, f'{a:.1f}–{b:.1f}', va='center', fontsize=7)
    ax.axvline(S['base'], color=OR, lw=1); ax.set_yticks(range(len(T))); ax.set_yticklabels([n.replace(' (', '\n(') for n, _ in T], fontsize=7.2); ax.tick_params(axis='y', length=0); ax.set_xlim(lo_-sp*.06, hi_+sp*.42); ax.set_xlabel('Mean cost saving (%)'); tag(ax, f"(a) One-at-a-time (base {S['base']:.1f}%)")
    a2 = f.add_axes([.69, .175, .3, .7]); a2.hist(mc, bins=36, color=LB, edgecolor='white', lw=.4); ygrid(a2); y = a2.get_ylim()[1]
    a2.set_ylim(0, y*1.16)
    for q, ls in ((5, '--'), (50, '-'), (95, '--')): p = np.percentile(mc, q); a2.plot([p]*2, [0, y], color=INK, lw=.9, ls=ls); a2.text(p, y*1.02, f'P{q}\n' if 0 else f'{p:.1f}', ha='center', va='bottom', fontsize=7)
    a2.set_xlabel('Mean cost saving (%)'); a2.set_ylabel('Draws'); tag(a2, '(b) Monte Carlo, 5000 draws'); save(f, 'Fig11_sensitivity')
def bench():
    d = pd.read_csv('results/T2_main_sp1.csv'); bb = pd.read_csv('results/benchmark_bb_maxrects.csv').set_index('inst').util; q = d.method == 'BB-manual'; d.loc[q, 'util'] = d[q].inst.map(bb); I = list(dict.fromkeys(d.inst)); f, ax = plt.subplots(figsize=(FW, 2.35)); f.subplots_adjust(.08, .15, .99, .84); w = .26
    for i, (m, c, l) in enumerate((('BB-manual', GR, 'Bounding box'), ('sparrow-2s', LB, 'Sparrow, 2 s'), ('sparrow-15s', DB, 'Sparrow, 15 s'))):
        v = d[d.method == m].set_index('inst').util.reindex(I)*100; x = np.arange(6)+(i-1)*w; ax.bar(x, v, w-.025, color=c, label=l)
        if i != 1: [ax.text(a, b+1.5, f'{b:.0f}', ha='center', fontsize=7) for a, b in zip(x, v)]
    ax.set_xticks(range(6)); ax.set_xticklabels([q.replace('g', 'gardeyn') for q in I]); ax.set_ylim(0, 100); ax.set_ylabel('Strip utilisation (%)'); ygrid(ax); f.legend(loc='upper center', ncol=3, bbox_to_anchor=(.53, 1.0)); save(f, 'Fig12_benchmark')
def flow():
    f = plt.figure(figsize=(FW, 2.75)); ax = f.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 160); ax.set_ylim(0, 70); clean(ax)
    def bx(x, y, w, h, t, b='', fc='#f3f6fa', ec='#9fb4cf'):
        ax.add_patch(Rectangle((x, y), w, h, fc=fc, ec=ec, lw=.8)); ax.text(x+w/2, y+h-4, t, ha='center', va='center', weight='bold', fontsize=8); ax.text(x+w/2, y+(h-7)/2, b, ha='center', va='center', fontsize=7.2, linespacing=1.3)
    def ar(p): ax.plot(*zip(*p[:-1], p[-1]), color='#444', lw=.9, solid_joinstyle='miter'); ax.annotate('', p[-1], p[-2], arrowprops=dict(arrowstyle='-|>', color='#444', lw=.9, shrinkA=0, shrinkB=0, mutation_scale=9))
    S = [('1  Order', 'Part list, thickness,\nalloy, quantity'), ('2  Remnant', 'Search register for a\nfitting remnant'), ('3  Nest', 'Nest true outlines;\nspacing = kerf\nplus margin'), ('4  Compare', 'Two layouts: sheets\nand scrap mass'), ('5  Cut', 'Cut parts, weigh\nskeleton scrap')]
    for i, (t, b) in enumerate(S):
        x = 2.5+i*32; bx(x, 45, 27, 21, t, b)
        if i < 4: ar([(x+27, 55.5), (x+32, 55.5)])
    bx(98.5, 16, 59, 18, '6  End remnant ≥ 250 mm?', 'Yes: label, store and register\nNo: sell as scrap', '#fff4ee', OR); ar([(144, 45), (144, 34)]); ar([(98.5, 25), (48, 25), (48, 45)]); ax.text(73, 27.2, 'Remnant returns to stock', ha='center', fontsize=7.2, color=SEC)
    ax.plot([2.5, 157.5], [10.5]*2, color='#d5dae1', lw=.6); ax.text(2.5, 5, 'Weekly indicators:', weight='bold', va='center', fontsize=7.8); ax.text(34, 5, 'scrap share of consumed mass (%)   |   remnant reuse rate (%)   |   sheets per order', va='center', fontsize=7.8); save(f, 'Fig13_standard_work')
if __name__ == '__main__':
    frame(); prods(); catalogue(); flow(); bench()
    if len(sys.argv) < 2: compare('P3', 'Fig04_layouts_chair'); gallery(); util(); mass(); cost(); spacing(); common(); sens()
