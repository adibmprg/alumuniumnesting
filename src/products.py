"""Author-designed parametric part sets: laser-cut aluminium household products common in Indonesia.
Dimensions in mm. Flat blanks only; bending, joining and strength are outside the scope."""
import math, json
import numpy as np
from shapely.geometry import Polygon, LineString, Point, box, MultiPolygon
from shapely.ops import unary_union
from shapely import affinity
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties

def norm(g, tol=0.15):
    if isinstance(g, MultiPolygon): g = max(g.geoms, key=lambda p: p.area)
    g = g.simplify(tol); b = g.bounds
    return affinity.translate(g, -b[0], -b[1])
def rrect(w, h, r): return box(r, r, w-r, h-r).buffer(r, quad_segs=6) if r > 0 else box(0, 0, w, h)
def rnd(g, r_out, r_in=None):
    r_in = r_out if r_in is None else r_in
    g = g.buffer(-r_out).buffer(r_out, quad_segs=5) if r_out else g
    return g.buffer(r_in).buffer(-r_in, quad_segs=5) if r_in else g
def hole(x, y, d): return Point(x, y).buffer(d/2, quad_segs=6)
def arc(cx, cy, r, a0, a1, n=26):
    return [(cx+r*math.cos(t), cy+r*math.sin(t)) for t in np.radians(np.linspace(a0, a1, n))]
def slot(x0, y0, x1, y1, w): return LineString([(x0, y0), (x1, y1)]).buffer(w/2, quad_segs=5)

# ---------- fence (pagar)
def picket():
    body = box(20, 0, 60, 960)
    tip = Polygon([(20, 950), (0, 1000), (40, 1100), (80, 1000), (60, 950)])
    collar = box(10, 900, 70, 925)
    return norm(rnd(unary_union([body, tip, collar]), 2, 3))
def fence_rail():
    g = rrect(1500, 50, 6)
    for x in (30, 1470): g = g.difference(hole(x, 25, 10))
    return norm(g)
def c_scroll():
    pts = arc(0, 0, 75, 40, 320, 34)
    g = LineString(pts).buffer(11, quad_segs=6)
    for a in (40, 320): g = g.union(Point(75*math.cos(math.radians(a)), 75*math.sin(math.radians(a))).buffer(18, quad_segs=6))
    return norm(g)
def s_scroll():
    up = arc(0, 62, 62, -90, 170, 30); lo = arc(0, -62, 62, 90, 350, 30)
    g = unary_union([LineString(up).buffer(10, quad_segs=6), LineString(lo).buffer(10, quad_segs=6)])
    return norm(g)
def diamond():
    o = Polygon([(0, 90), (55, 0), (110, 90), (55, 180)]); i = Polygon([(28, 90), (55, 46), (82, 90), (55, 134)])
    return norm(rnd(o, 3, 0).difference(i))
def hinge_plate():
    g = rrect(120, 80, 10)
    for x in (18, 102):
        for y in (18, 62): g = g.difference(hole(x, y, 9))
    return norm(g)
# ---------- table (meja)
def round_top(): return norm(Point(0, 0).buffer(300, quad_segs=16), .1)
def rect_top(): return norm(rrect(1000, 500, 60))
def table_leg():
    o = [(0, 420), (150, 420), (150, 385)] + [(150-95*math.sin(t), 385-385*(t/(math.pi/2))**1.25) for t in np.linspace(0.15, math.pi/2, 14)][:-1] + [(55, 0), (20, 0)]
    g = rnd(Polygon(o).buffer(0), 5, 5)
    for x in (25, 120): g = g.difference(hole(x, 402, 8))
    return norm(g)
def cross_brace():
    return norm(rrect(560, 70, 8).difference(box(278.8, 35, 281.2, 71)))
def l_gusset():
    g = Polygon([(0, 0), (90, 0), (90, 28), (28, 90), (0, 90)])
    g = rnd(g, 4, 0)
    for x, y in ((15, 72), (72, 14), (18, 18)): g = g.difference(hole(x, y, 7))
    return norm(g)
def foot(): return norm(Point(0, 0).buffer(32, quad_segs=8).difference(hole(0, 0, 9)))
# ---------- chair (kursi)
def chair_side():
    g = unary_union([
        Polygon([(0, 0), (45, 0), (62, 430), (40, 860), (0, 860), (18, 430)]),      # rear leg + back post
        Polygon([(385, 0), (425, 0), (405, 455), (360, 455)]),                         # front leg
        box(15, 405, 405, 455), box(30, 150, 400, 185)])
    return norm(rnd(g, 4, 14))
def seat():
    g = rnd(Polygon([(0, 0), (420, 0), (395, 400), (25, 400)]), 25, 0)
    for y in (110, 170, 230, 290): g = g.difference(slot(110, y, 310, y, 16))
    return norm(g)
def backrest():
    top = arc(200, -330, 640, 72, 108, 16); bot = arc(200, -590, 640, 108, 72, 16)
    g = rnd(Polygon(top+bot), 18, 0)
    c = g.centroid
    for dx in (-105, -52, 0, 52, 105): g = g.difference(slot(c.x+dx, c.y-65-0*dx, c.x+dx, c.y+50, 18))
    return norm(g)
def stretcher():
    g = rrect(380, 45, 6)
    for x in (18, 362): g = g.difference(hole(x, 22.5, 8))
    return norm(g)
def armrest():
    return norm(LineString([(0, 0), (90, 45), (200, 58), (310, 50), (330, 20)]).buffer(20, quad_segs=6))
# ---------- house numbers (nomor rumah)
FP = FontProperties(family='DejaVu Sans', weight='bold')
def glyph(ch, h):
    tp = TextPath((0, 0), ch, size=100, prop=FP); polys = [Polygon(p) for p in tp.to_polygons() if len(p) > 3]
    polys.sort(key=lambda p: -p.area); g = polys[0].buffer(0)
    for p in polys[1:]: g = g.difference(p.buffer(0)) if g.contains(p.representative_point()) else g.union(p.buffer(0))
    b = g.bounds; s = h/(b[3]-b[1])
    return norm(affinity.scale(g, s, s, origin=(0, 0)))
def number_plate():
    g = rrect(320, 200, 18)
    for x in (18, 302):
        for y in (18, 182): g = g.difference(hole(x, y, 7))
    return norm(g)
def house_plate():
    g = Polygon([(20, 0), (280, 0), (280, 150), (310, 150), (150, 270), (-10, 150), (20, 150)])
    g = g.union(box(215, 170, 245, 245)); g = rnd(g, 4, 0)
    for x in (40, 260): g = g.difference(hole(x, 18, 7))
    return norm(g)
# ---------- wall shelf and hooks (rak dinding, gantungan)
def shelf_bracket():
    o = Polygon([(0, 0), (0, 230), (210, 230), (210, 205)]+arc(210, 0, 182, 95, 172, 16)+[(28, 0)])
    g = rnd(o.buffer(0), 5, 0)
    for x, y in ((14, 40), (14, 200)): g = g.difference(hole(x, y, 7))
    return norm(g.difference(hole(52, 182, 38)))
def shelf_board():
    g = rrect(800, 200, 12)
    for x in (40, 760):
        for y in (40, 160): g = g.difference(hole(x, y, 7))
    return norm(g)
def j_hook():
    g = LineString([(0, 150), (0, 40)]+arc(32, 40, 32, 180, 360, 16)+[(64, 62)]).buffer(10, quad_segs=5).union(rrect(44, 60, 8).__class__(affinity.translate(rrect(44, 60, 8), -22, 110)))
    return norm(rnd(g, 0, 4).difference(hole(0, 153, 7)))
def key_holder():
    g = rrect(300, 70, 12)
    for k in range(5):
        x = 35+k*57.5; g = g.union(LineString([(x, 5), (x, -40)]+arc(x+14, -40, 14, 180, 330, 9)).buffer(5, quad_segs=4))
    g = rnd(g, 0, 3)
    for x in (18, 282): g = g.difference(hole(x, 52, 7))
    return norm(g)

DIG = lambda dem: [(f'digit {c}', glyph(c, 200), dem) for c in '0123456789']
SETS = {
 'P1': ('Fence', 'pagar', [('Picket', picket(), 26), ('Rail', fence_rail(), 4), ('C-scroll', c_scroll(), 26), ('S-scroll', s_scroll(), 24), ('Diamond', diamond(), 24), ('Hinge plate', hinge_plate(), 8)]),
 'P2': ('Table', 'meja', [('Round top', round_top(), 3), ('Rectangular top', rect_top(), 2), ('Curved leg', table_leg(), 20), ('Cross brace', cross_brace(), 10), ('Corner gusset', l_gusset(), 20), ('Foot disc', foot(), 20)]),
 'P3': ('Chair', 'kursi', [('Side frame', chair_side(), 12), ('Seat', seat(), 6), ('Backrest', backrest(), 6), ('Stretcher', stretcher(), 12), ('Armrest', armrest(), 12), ('Corner gusset', l_gusset(), 24)]),
 'P4': ('House number', 'nomor rumah', [('Plate', number_plate(), 16), ('House plate', house_plate(), 14)] + DIG(9)),
 'P5': ('Wall shelf', 'rak dinding', [('Shelf board', shelf_board(), 12), ('Bracket', shelf_bracket(), 30), ('J-hook', j_hook(), 50), ('Key holder', key_holder(), 16)]),
}
SETS['P6'] = ('Mixed order', 'pesanan campuran', [
 ('Picket', picket(), 10), ('C-scroll', c_scroll(), 10), ('Diamond', diamond(), 10), ('Round top', round_top(), 1), ('Curved leg', table_leg(), 8), ('Cross brace', cross_brace(), 4),
 ('Side frame', chair_side(), 4), ('Seat', seat(), 2), ('Backrest', backrest(), 2), ('Stretcher', stretcher(), 4), ('Bracket', shelf_bracket(), 10), ('J-hook', j_hook(), 16), ('House plate', house_plate(), 4)] + DIG(2))
W, LS, EDGE = 1220.0, 2440.0, 5.0

if __name__ == '__main__':
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    out = {}
    fig, axs = plt.subplots(6, 1, figsize=(16, 24))
    for ax, (k, (n, idn, parts)) in zip(axs, SETS.items()):
        x = 0; A = sum(Polygon(g.exterior).area*d for _, g, d in parts)
        for nm, g, d in parts:
            assert g.is_valid and g.geom_type == 'Polygon', nm
            if g.bounds[3] > 700: g = affinity.rotate(g, 90); g = affinity.translate(g, -g.bounds[0], -g.bounds[1])
            gx = affinity.translate(g, x, 0); ax.fill(*gx.exterior.xy, fc='#cde', ec='k', lw=.6)
            for i in gx.interiors: ax.fill(*i.xy, fc='w', ec='k', lw=.6)
            ax.text(x, -60, f'{nm} x{d}', fontsize=6); x += g.bounds[2]+50
        ax.set_aspect('equal'); ax.set_title(f'{k} {n}: {sum(p[2] for p in parts)} pcs, sheets min {A/(W*LS):.2f}')
        out[k] = dict(name=n, name_id=idn, W=W, Ls=LS, edge=EDGE, parts=[dict(id=str(i), name=nm, demand=d, exterior=list(map(list, g.exterior.coords[:-1])), holes=[list(map(list, r.coords[:-1])) for r in g.interiors]) for i, (nm, g, d) in enumerate(parts)])
        print(k, [(p['name'], len(p['exterior'])) for p in out[k]['parts']])
    json.dump(out, open('data/household_products.json', 'w')); fig.savefig('/tmp/parts.png', dpi=70, bbox_inches='tight')
