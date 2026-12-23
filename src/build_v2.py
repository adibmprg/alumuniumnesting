import json, numpy as np, pandas as pd
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH as AL
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement, parse_xml
import analysis_products as A
K = A.K; S = json.load(open('results/products_summary.json')); T1 = pd.read_csv('results/products_T1.csv').set_index('id'); M = pd.read_csv('results/products_T2.csv').set_index(['inst', 'method']); df = pd.read_csv('results/products_runs.csv'); df['rot'] = df.rot.astype(str)
NM = {k: T1.name[k] if False else T1.loc[k, 'name'] for k in K}
f1 = lambda x: f'{x:.1f}'; v = lambda d: np.array([d[k] for k in K]); rg = lambda a, n=1: f'{min(a):.{n}f}–{max(a):.{n}f}'
sc, co, cs = v(S['scrap_S10']), v(S['cost_S10']), v(S['consumed_S10'])
sp = df[(df.method == 'S10') & (df.rot == '90')].groupby(['inst', 'sp']).consumed.mean().unstack(); c51 = 100*(1-sp[1.0]/sp[5.0]); c102 = 100*(1-sp[0.2]/sp[1.0])
rot = df[(df.method == 'S10') & (df.sp == 1)].groupby(['inst', 'rot']).util.mean().unstack(); drot = rot['free']-rot['90']
cl = df[(df.method == 'S10') & (df.rot == '90') & (df.sp == .2)].groupby('inst').clp.mean()
du = pd.Series({k: M.loc[(k, 'S10'), 'util']-M.loc[(k, 'S2'), 'util'] for k in K}); g2 = np.mean([M.loc[(k, 'S2'), 'util']-M.loc[(k, 'BB'), 'util'] for k in K]); g10 = np.mean([M.loc[(k, 'S10'), 'util']-M.loc[(k, 'BB'), 'util'] for k in K])
nor = {k: 100*(1-A.nets(k, 'S10', 1., 4.5, .6, .6, 250)/A.nets(k, 'BB', 1., 4.5, .6, .6, 250)) for k in K}
trv = pd.Series({k: 100*(M.loc[(k, 'S10'), 'travel']/M.loc[(k, 'BB'), 'travel']-1) for k in K})
wB, wS = [np.mean([M.loc[(k, m), 'scrap'] for k in K]) for m in ('BB', 'S10')]
b = pd.read_csv('results/T2_main_sp1.csv'); bb = pd.read_csv('results/benchmark_bb_maxrects.csv').set_index('inst').util*100; b15 = b[b.method == 'sparrow-15s'].set_index('inst').util*100; bsc = 100*(1-(1/b15-.01)/(1/bb-.01))
print('nu=r', {k: round(x, 1) for k, x in nor.items()}, 'drot', drot.round(1).to_dict(), 'c51', c51.round(1).to_dict(), 'c102', c102.round(1).to_dict(), 'trv', trv.round(0).to_dict(), 'du', du.round(1).to_dict(), 'bench', bsc.round(0).to_dict(), g2, g10, wB, wS)
mc = S['mc']; tor = S['tor']; tr = lambda s: next(x for n, x in tor.items() if n.startswith(s))

d = Document(); s = d.sections[0]; s.page_width, s.page_height = Cm(21), Cm(29.7); s.left_margin = s.right_margin = Cm(2.5); s.top_margin = s.bottom_margin = Cm(2.3)
def font(st, sz, bold=None):
    st.font.name = 'Times New Roman'; st.font.size = Pt(sz); rf = st.element.get_or_add_rPr().get_or_add_rFonts()
    for a in ('asciiTheme', 'hAnsiTheme', 'eastAsiaTheme', 'cstheme'): rf.attrib.pop(qn('w:'+a), None)
    for a in ('ascii', 'hAnsi', 'eastAsia', 'cs'): rf.set(qn('w:'+a), 'Times New Roman')
    if bold is not None: st.font.bold = bold; st.font.color.rgb = RGBColor(0, 0, 0)
n = d.styles['Normal']; font(n, 11); n.paragraph_format.space_after = Pt(6); n.paragraph_format.line_spacing = 1.15
for h, z in (('Heading 1', 12.5), ('Heading 2', 11.5)): font(d.styles[h], z, True); d.styles[h].paragraph_format.space_before = Pt(12); d.styles[h].paragraph_format.space_after = Pt(4)
font(d.styles['Caption'], 9.5, False); d.styles['Caption'].font.italic = False
def runs(p, t, size=None, bold=False, italic=False):
    import re
    for q in re.split(r'(\^\{.*?\}|_\{.*?\}|\*.*?\*)', t):
        if not q: continue
        if q[0] == '*' and len(q) > 2: r = p.add_run(q[1:-1]); r.italic = True
        elif q[:2] in ('^{', '_{'): r = p.add_run(q[2:-1]); r.font.superscript = q[0] == '^'; r.font.subscript = q[0] == '_'
        else: r = p.add_run(q)
        if size: r.font.size = Pt(size)
        if bold: r.bold = True
        if italic: r.italic = True
    return p
def P(t, **k):
    al = k.pop('al', 'j'); af = k.pop('after', None); p = d.add_paragraph(); runs(p, t, **k); p.alignment = {'j': AL.JUSTIFY, 'c': AL.CENTER, 'l': AL.LEFT}[al]
    if af is not None: p.paragraph_format.space_after = Pt(af)
    return p
H1 = lambda t: d.add_heading(t, 1); H2 = lambda t: d.add_heading(t, 2)
fn = [0]; tn = [0]
def cap(lab, t, before=False):
    p = d.add_paragraph(style='Caption'); r = p.add_run(lab+' '); r.bold = True; runs(p, t); p.alignment = AL.JUSTIFY if not before else AL.LEFT; p.paragraph_format.keep_with_next = before; p.paragraph_format.space_after = Pt(4 if before else 12); p.paragraph_format.line_spacing = 1.0; return p
def FIG(f, t, w=15.9):
    fn[0] += 1; p = d.add_paragraph(); p.alignment = AL.CENTER; p.paragraph_format.keep_with_next = True; p.paragraph_format.space_before = Pt(8); p.paragraph_format.space_after = Pt(4); p.paragraph_format.line_spacing = 1.0; p.add_run().add_picture(f'figs/{f}.png', width=Cm(w)); cap(f'Figure {fn[0]}.', t)
def bord(c, **e):
    pr = c._tc.get_or_add_tcPr(); x = OxmlElement('w:tcBorders')
    for k, z in e.items(): y = OxmlElement('w:'+k); y.set(qn('w:val'), 'single'); y.set(qn('w:sz'), str(z)); y.set(qn('w:color'), '333333'); x.append(y)
    pr.append(x)
def TAB(t, hd, rows, wd, note=None, last=False, left=1):
    tn[0] += 1; cap(f'Table {tn[0]}.', t, True); T = d.add_table(rows=0, cols=len(hd)); T.alignment = WD_TABLE_ALIGNMENT.CENTER; T.autofit = False
    T._tbl.tblPr.append(parse_xml('<w:tblCellMar xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:left w:w="45" w:type="dxa"/><w:right w:w="45" w:type="dxa"/></w:tblCellMar>'))
    for j, q in enumerate(wd): T.columns[j].width = Cm(q)
    for i, r in enumerate([hd]+rows):
        R = T.add_row(); x = OxmlElement('w:cantSplit'); R._tr.get_or_add_trPr().append(x)
        for j, q in enumerate(r):
            c = R.cells[j]; c.width = Cm(wd[j]); p = c.paragraphs[0]; runs(p, str(q), size=8.5, bold=(i == 0 or (last and i == len(rows)))); p.paragraph_format.space_after = Pt(1.5); p.paragraph_format.space_before = Pt(1.5); p.paragraph_format.line_spacing = 1.0; p.alignment = AL.LEFT if j < left else AL.RIGHT
            p.paragraph_format.keep_with_next = i < len(rows)
            e = {}
            if i == 0: e = dict(top=10, bottom=5)
            if i == len(rows): e = dict(bottom=10)
            if last and i == len(rows): e = dict(top=4, bottom=10)
            if e: bord(c, **e)
    p = d.add_paragraph(); p.paragraph_format.space_after = Pt(10); p.paragraph_format.line_spacing = 1.0; p.paragraph_format.space_before = Pt(3)
    if note: runs(p, note, size=8.5)
NS = 'xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"'
mr = lambda t: f'<m:r><m:t xml:space="preserve">{t}</m:t></m:r>'; sb = lambda a, b_: f'<m:sSub><m:e>{mr(a)}</m:e><m:sub>{mr(b_)}</m:sub></m:sSub>'; fr = lambda a, b_: f'<m:f><m:num>{a}</m:num><m:den>{b_}</m:den></m:f>'
en = [0]
def EQ(x):
    en[0] += 1; p = d.add_paragraph(); p.paragraph_format.tab_stops.add_tab_stop(Cm(8), 1); p.paragraph_format.tab_stops.add_tab_stop(Cm(16), 2); runs(p, '\t'+x+f'\t({en[0]})')

P('Lean material-waste reduction in aluminium sheet laser cutting: shape-aware nesting of household products common in Indonesia', bold=True, size=15, al='c', after=10)
P('Sapta Asmal^{a,}*, Adib Mapparaga^{a}, Fathinah Nur Jannah^{b}'.replace('*', '∗'), size=11.5, al='c', after=4)
P('^{a} Department of Industrial Engineering, Faculty of Engineering, Hasanuddin University, Gowa, Indonesia', size=9.5, al='c', after=0)
P('^{b} Department of Informatics Engineering, Faculty of Engineering, Hasanuddin University, Gowa, Indonesia', size=9.5, al='c', after=4)
P('∗ Corresponding author: saptaasmal@unhas.ac.id', size=9.5, al='c', after=0); P('E-mail: adibmapparaga@gmail.com (A. Mapparaga); nurjannahfathinah@gmail.com (F. N. Jannah)', size=9.5, al='c', after=12)
P('Abstract', bold=True, after=2)
ab = (f"Small fabrication shops buy aluminium sheet by the kilogram and sell what is left after cutting at a scrap price. The layout of the parts decides how much is left. This study applies a lean frame (DMAIC and a waste-to-indicator mapping) to the nesting of laser-cut household products common in Indonesia: fence panels, tables, chairs, house numbers and wall shelves. "
 f"Six orders of 72–120 parts were drawn as parametric outlines and nested on 1220 × 2440 mm sheets of 2 mm aluminium. A bounding-box packer was compared with the open-source sparrow heuristic in 132 layouts, all checked for overlap, spacing and sheet limits. "
 f"Mean utilisation rose from {f1(S['util']['BB'])}% to {f1(S['util']['S10'])}%, scrap mass fell by {rg(sc,0)}% and net material cost by {rg(co)}% (mean {f1(S['base'])}%). Whole sheets were saved in only two orders; in the other four the gain is a longer remnant and disappears if that remnant is not reused. "
 f"A spacing of 1 mm instead of 5 mm shortened the consumed length by {rg(c51)}%. The mean cost saving was positive in all 5000 Monte Carlo draws (5th–95th percentile {f1(mc['p5'])}–{f1(mc['p95'])}%). A check on six public benchmark instances gave the same direction. Energy, cutting time and strength were not studied.")
print('abstract words', len(ab.split())); P(ab)
P('*Keywords:* nesting; laser cutting; aluminium sheet; lean manufacturing; material waste; remnant; household products', al='l', after=8)

H1('1. Introduction')
P('Fences, tables, chairs, house numbers and shelf brackets cut from aluminium sheet are everyday products of small fabrication shops in Indonesia. The shop buys sheets of a fixed size, cuts the parts of an order and is left with a perforated skeleton and an end piece. The skeleton was bought at the sheet price and is sold at a lower scrap price. The end piece keeps its value only if another order can use it. Both quantities are fixed when the parts are laid out on the sheet, a step known as nesting.')
P('Two bodies of literature describe this step from different sides. Cutting-and-packing research treats nesting as a geometric optimisation problem and reports utilisation on benchmark instances (Bennell and Oliveira, 2009; Wäscher et al., 2007; Gardeyn et al., 2025). Lean manufacturing defines waste as what the customer does not pay for and offers a routine for removing it (Ohno, 1988; Womack and Jones, 2003; Hines et al., 2004). Lean practice has also been linked with environmental performance (King and Lenox, 2001; Dües et al., 2013; Garza-Reyes, 2015). A utilisation figure alone, however, does not tell a planner whether a better layout saves a sheet, lengthens a remnant or only changes the shape of the scrap.')
P('Aluminium sharpens the question. The International Aluminium Institute (2023) reports 15.1 t CO_{2}e per tonne of primary aluminium as the 2022 global average, and 0.52 t CO_{2}e per tonne for the remelting step of recycling. Scrap aluminium is recyclable and has a market, so its cost is the difference between two prices and not the full sheet price. Fibre lasers cut thin sheet with a narrow kerf (FILCO project, 2016), which lets parts lie close together.')
P('The study addresses four questions:', after=2)
for q in ('*RQ1.* How much utilisation, scrap mass and net material cost separate bounding-box from shape-aware layouts?', '*RQ2.* How do minimum spacing, rotation freedom and search time change the layout?', '*RQ3.* When does a better layout become money, given remnant reuse and scrap resale, and how large is the potential of common-line cutting?', '*RQ4.* Which standard-work rules follow for the nesting planner?'): p = P(q, after=2); p.paragraph_format.left_indent = Cm(.6)
P('The paper contributes (i) an open set of six orders built from products that are familiar in Indonesian homes; (ii) a mapping of lean wastes to indicators that can be read from any nesting result; (iii) an accounting that separates sheets saved from remnants lengthened; and (iv) a standard-work routine for the planner. Code, part files and results are open.').paragraph_format.space_before = Pt(6)

H1('2. Background')
H2('2.1 Irregular nesting')
P('Nesting of irregular parts belongs to the two-dimensional cutting and packing problems classified by Wäscher et al. (2007) and introduced in the tutorial of Bennell and Oliveira (2009). Early constructive methods place one part at a time, for example TOPOS (Oliveira et al., 2000) and bottom-left-fill (Burke et al., 2006). Metaheuristics search over sequences or positions (Hopper and Turton, 2001). Sparrow, an open-source heuristic with a public instance set, is a recent addition (Gardeyn et al., 2025). In laser cutting, nesting is followed by a cutting-path problem with its own literature (Dewil et al., 2016); this paper stays with the placement step.')
H2('2.2 Lean thinking and sheet material')
P('Lean thinking starts from the value seen by the customer and removes activities and material that do not add to it (Ohno, 1988; Womack and Jones, 2003). Value stream mapping makes waste visible along the process (Rother and Shook, 2003), and DMAIC closes the loop from definition to control. In sheet cutting the waste is visible and can be weighed: the skeleton, the cut-outs and the remnant that nobody uses.')

H1('3. Methodology')
H2('3.1 Lean frame')
P('Figure 1 shows the frame. Five of the eight lean wastes have a counterpart in nesting and are tracked by one indicator each. Transport and unused talent are not changed by the placement of parts and are left out.')
FIG('Fig01_framework', 'Lean frame of the study: DMAIC steps (top) and the mapping of lean wastes to nesting indicators (bottom).')
H2('3.2 Products and orders')
P('The part outlines were drawn by the authors as parametric shapes with typical dimensions (Figures 2 and 3). The product types were chosen because they are commonly seen in Indonesia: fence panels (*pagar*), tables (*meja*), chairs (*kursi*), house numbers (*nomor rumah*) and wall shelves with hooks (*rak dinding*). The choice rests on the authors’ judgement and not on a market survey, and the outlines are not copies of a particular shop’s drawings. Orders P1–P5 contain one product type each. Order P6 mixes parts of all five, as a shop does when it combines small orders. All parts are flat blanks; bending, joining and strength are outside the scope.')
FIG('Fig02_products', 'Illustrative use of the parts in the finished products. Orange marks ornaments, braces and accessories. The drawings show how the parts are used and are not a bill of materials.')
FIG('Fig03_parts', 'Part catalogue of orders P1–P5 with overall dimensions and quantities per order. Each part is drawn to its own scale. Order P6 combines 23 of these part types.', 15.2)
P(f"Table 1 lists the orders. Internal cut-outs, such as the opening of the chair side frame and the slots of the seat, are scrap that no layout can avoid; they are reported separately.")
TAB('Orders used in the study (2 mm sheet, density 2.70 g/cm^{3}).', ['Order', 'Part types', 'Parts', 'Outline area (m^{2})', 'Net part mass (kg)', 'Cut-outs (kg)', 'Cut length (m)', 'Pierces'],
    [[f"{k} {NM[k]}", int(T1.types[k]), int(T1.pieces[k]), f'{T1.out_m2[k]:.2f}', f1(T1.net_kg[k]), f1(T1.cut_kg[k]), f'{T1.Lc_m[k]:.0f}', int(T1.pierce[k])] for k in K], [3.3, 1.6, 1.4, 2.1, 2.2, 1.9, 1.9, 1.6])
H2('3.3 Layout methods')
P('*Sheet.* Every layout uses 1220 × 2440 mm sheets with a 5 mm margin at the edges. Sheets are filled one after another, and no part crosses a sheet border.')
P('*Bounding box.* Each part is replaced by its enclosing rectangle and the rectangles are packed with the MaxRects and skyline heuristics of the open-source library rectpack. For every order and spacing, 84 combinations of placement heuristic, sorting rule and orientation were run and the one with the shortest consumed length was kept. The baseline is therefore a strong version of layout by rectangles. It does not represent an observed operator.')
P('*Sparrow.* The sparrow heuristic (Gardeyn et al., 2025), used through the Python package spyrrow 0.10.0, works on the true outlines. The remaining parts are nested on a strip as wide as the sheet; parts that lie fully inside the first sheet length are kept, the sheet is topped up with left-over parts and nested again, and the procedure repeats for the next sheet. The time budget is given per solve, 2 s or 10 s on one processor core, and an order needs two to four solves. Parts may turn in 90° steps; free rotation was tested separately.')
P('*Design.* The bounding-box method was run at five spacings (0.2, 1, 2, 3 and 5 mm) for each order (30 layouts). Sparrow with 10 s was run at the same spacings, with three random seeds at 1 mm and two at the others (66 layouts), and with free rotation at 1 mm and three seeds (18). Sparrow with 2 s was run at 1 mm with three seeds (18). All 132 layouts passed an independent check for sheet limits, overlap, spacing (tolerance 0.01 mm) and completeness of the order.')
H2('3.4 Material balance, cost and emissions')
P('The part outline area is *A* and the sheet measures *W* × *L*_{s}. On each sheet the parts occupy a used length measured from the left edge. The rest is a reusable remnant if it is at least 250 mm long; otherwise it is counted as consumed. The consumed length *L*_{c} is the total sheet length minus the reusable remnants, and layout utilisation is')
EQ('*U* = *A* / (*W* · *L*_{c})')
P('The purchased mass splits into net parts, internal cut-outs, skeleton and reusable remnant. Net material cost credits the scrap and the remnant:')
EQ('*C* = *p* · *m*_{purchased} − *r* · *p* · (*m*_{skeleton} + *m*_{cut-outs}) − *ν* · *p* · *m*_{remnant}')
P('Here *p* is the sheet price, *r* the scrap resale ratio and *ν* the share of the sheet price credited to a remnant. Base values are *p* = 4.5 USD/kg, *r* = 0.60 and *ν* = 0.85. They are assumptions and not quotations. For orientation, primary aluminium traded at about 3,071 USD/t on the London Metal Exchange in mid-December 2026 (alcircle, 2026). Relative savings do not depend on *p*. Emissions embodied in the scrap are reported with the two factors given in Section 1; the recycled factor covers the remelting step only and is a lower bound.')
P('*Common-line potential.* The length of outline that lies within the spacing plus 0.3 mm of a neighbour is summed, counted once per pair, and divided by the total cut length. It is an upper bound because it includes nearly parallel edges and ignores heat and part movement. *Rapid travel* is the length of a nearest-neighbour tour improved by 2-opt through one point per part; it is an indicator and not a time estimate.')
H2('3.5 Sensitivity and benchmark check')
P('One parameter at a time was varied over the ranges shown in Figure 11. A Monte Carlo analysis drew 5000 sets from uniform ranges for *p* (3.5–6.0 USD/kg), *r* (0.3–0.8), *ν* (0.5–1.0) and the minimum remnant length (100–600 mm), and one of the five spacings, applied to both methods. To test whether the result depends on the authors’ own shapes, the two methods were also compared on six public instances (gardeyn1, 3, 4, 5, 6 and 7; ESICUP, CC0 licence), scaled to sheet widths of 1250–1524 mm and nested on a continuous strip at 1 mm spacing, with sparrow budgets of 2 s and 15 s on two cores.')

H1('4. Results')
H2('4.1 Layouts and utilisation (RQ1)')
P(f"Figure 4 shows why outlines matter. The rectangle around a chair side frame is mostly empty, and the bounding-box layout needs three sheets. Sparrow interlocks the frames, places seats and backrests between the legs, and needs two. Figure 5 shows the sparrow layouts of the other orders.")
FIG('Fig04_layouts_chair', 'Layouts of the chair order (P3) at 1 mm spacing: (a) bounding box; (b) sparrow, 10 s, median of three runs.')
FIG('Fig05_layouts_all', 'Sparrow layouts (10 s, 1 mm spacing, median of three runs) of orders P1, P2, P4, P5 and P6. Left: sheet 1; right: sheet 2.', 14)
P(f"Mean utilisation was {f1(S['util']['BB'])}% for the bounding box, {f1(S['util']['S2'])}% for sparrow with 2 s and {f1(S['util']['S10'])}% with 10 s (Figure 6, Table 2). The gain was largest for the chair order and smallest for the house numbers, where plates and block digits already fill much of their rectangles. The fence order stayed at {f1(M.loc[('P1','S10'),'util'])}% because scrolls and open diamonds leave space that no other part of the order can fill. The standard deviation between seeds was at most {f1(S['sd_max'])} percentage points.")
FIG('Fig06_utilisation', 'Results at 1 mm spacing: (a) layout utilisation, mean of three seeds for sparrow with standard deviation; (b) consumed length expressed in sheets.')
rows = []
for k in K:
    a, z = M.loc[(k, 'BB')], M.loc[(k, 'S10')]; rows.append([f'{k} {NM[k]}', f1(a.util), f1(z.util), f'{a.sheets:.0f}', f'{z.sheets:.0f}', f1(a.scrap), f1(z.scrap), f1(a['rem']), f1(z['rem']), f1(a.cost), f1(z.cost), f"−{S['cost_S10'][k]:.1f}"])
mn = lambda m, c: np.mean([M.loc[(k, m), c] for k in K])
rows.append(['Mean', f1(mn('BB', 'util')), f1(mn('S10', 'util')), f1(mn('BB', 'sheets')), f1(mn('S10', 'sheets')), f1(mn('BB', 'scrap')), f1(mn('S10', 'scrap')), f1(mn('BB', 'rem')), f1(mn('S10', 'rem')), f1(mn('BB', 'cost')), f1(mn('S10', 'cost')), f"−{S['base']:.1f}"])
TAB('Bounding box (BB) and sparrow with 10 s (SP) at 1 mm spacing, per order.', ['Order', 'Util. BB (%)', 'Util. SP (%)', 'Sheets BB', 'Sheets SP', 'Scrap BB (kg)', 'Scrap SP (kg)', 'Rem. BB (kg)', 'Rem. SP (kg)', 'Cost BB (USD)', 'Cost SP (USD)', 'Cost change (%)'], rows, [2.8]+[1.05, 1.05, 1.35, 1.35, 1.1, 1.1, 1.05, 1.05, 1.2, 1.2, 1.4], 'Scrap = skeleton and internal cut-outs. Rem. = reusable remnant (≥ 250 mm). Mean cost change is the mean of the six relative changes.', last=True)
H2('4.2 Where the purchased material goes')
P(f"Figure 7 follows each purchased kilogram. Scrap per order fell from {f1(wB)} to {f1(wS)} kg on average, or by {rg(sc)}%. In orders P1, P2, P4 and P5 both methods buy two sheets, so the skeleton that is avoided turns into a longer remnant. In P3 and P6 one sheet less is bought. Sparrow changed the rapid-travel indicator by {trv.min():.0f}% to +{trv.max():.0f}%, with no consistent direction. Cut length and pierces are fixed by the parts.".replace('by -', 'by −'))
FIG('Fig07_mass_balance', 'Purchased aluminium per order split into parts, internal cut-outs, skeleton and reusable remnant (1 mm spacing). Segments below 2.1 kg are not labelled.')
H2('4.3 Cost, remnants and emissions (RQ3)')
P(f"Net material cost fell by {rg(co)}%, with a mean of {f1(S['base'])}% (Figure 8). The two orders that save a sheet gain most: {f1(S['cost_S10']['P3'])}% for the chairs and {f1(S['cost_S10']['P6'])}% for the mixed order. The other four gain {rg([S['cost_S10'][k] for k in ('P1','P2','P4','P5')])}%, and this gain rests on the remnant credit. If remnants are sold as scrap (*ν* = *r*), the saving in these four orders is zero, because the same sheets are bought and everything left over earns the same price. In P3 and P6 it is then {f1(nor['P3'])}% and {f1(nor['P6'])}%.")
P(f"The scrap of an average order embodies {wB*15.1:.0f} kg CO_{{2}}e with the bounding box and {wS*15.1:.0f} kg CO_{{2}}e with sparrow if the sheet is primary metal, and {wB*.52:.1f} and {wS*.52:.1f} kg CO_{{2}}e with the recycled factor. These figures describe the material that becomes scrap. They are not a net saving for the shop, since scrap is recycled and a longer remnant avoids production only when it is used.")
FIG('Fig08_savings', 'Reduction of (a) scrap mass and (b) net material cost relative to the bounding box at 1 mm spacing.')
H2('4.4 Spacing, rotation and search time (RQ2)')
P(f"Reducing the spacing from 5 to 1 mm shortened the consumed length of the sparrow layouts by {rg(c51)}% (Figure 9). Going further to 0.2 mm changed it by {c102.min():.1f}% to {c102.max():.1f}%, which is within the scatter between seeds. The step from a cautious to a moderate spacing is worth making; the last tenths of a millimetre are not needed for material reasons.".replace('by -', 'by −'))
FIG('Fig09_spacing', 'Consumed sheet length against minimum spacing for each order.')
P(f"Free rotation did not help within the same 10 s (Table 3): utilisation changed by {f1(drot.min())} to {f1(drot.max())} percentage points. The search space is larger and the budget is the same, so this result concerns equal time and not the best layout that free rotation could reach. Raising the budget from 2 to 10 s added {f1(du.mean())} percentage points on average, while the switch from rectangles to outlines with 2 s had already added {f1(g2)}.".replace('by -', 'by −').replace(' to -', ' to −'))
TAB('Utilisation (%) of sparrow layouts at 1 mm spacing, mean of three seeds.', ['Order', '2 s, 90° steps', '10 s, 90° steps', '10 s, free rotation'], [[f'{k} {NM[k]}', f1(M.loc[(k, 'S2'), 'util']), f1(rot.loc[k, '90']), f1(rot.loc[k, 'free'])] for k in K]+[['Mean', f1(S['util']['S2']), f1(rot['90'].mean()), f1(rot['free'].mean())]], [4, 3, 3, 3.4], last=True)
H2('4.5 Common-line potential (RQ3)')
P(f"At 0.2 mm spacing, {rg(cl)}% of the cut length lies next to another part (Figure 10). The values are highest for the wall shelf and the table, whose long straight edges line up, and lowest for the chair and mixed orders. Shapes with curved outlines offer little to share.")
FIG('Fig10_common_line', 'Common-line potential at 0.2 mm spacing: (a) upper bound of the shareable cut length per order; (b) shareable edges in one layout of the wall-shelf order.')
H2('4.6 Sensitivity')
P(f"The scrap resale ratio has the largest effect: the mean saving is {f1(max(tr('Scrap')))}% at *r* = 0.3 and {f1(min(tr('Scrap')))}% at *r* = 0.8 (Figure 11a). A shop that sells scrap well has less to gain. The remnant credit follows, with {rg(tr('Remnant'))}%. Spacing, search time and the minimum remnant length move the mean by about one percentage point or less. Over 5000 draws the median saving was {f1(mc['med'])}%, the 5th–95th percentile range {f1(mc['p5'])}–{f1(mc['p95'])}%, and the lowest value {f1(mc['min'])}% (Figure 11b). These are means over the six orders; a single order such as P4 gains far less.")
FIG('Fig11_sensitivity', 'Sensitivity of the mean cost saving of sparrow against the bounding box: (a) one parameter at a time, orange line = base case; (b) Monte Carlo distribution with the 5th, 50th and 95th percentiles.')
H2('4.7 Check on public instances')
P(f"On the six public instances sparrow (15 s) reached {f1(b15.mean())}% strip utilisation on average, against {f1(bb.mean())}% for the same bounding-box packer (Figure 12). Skeleton area fell by {rg(bsc,0)}%. The direction agrees with the household orders. The size differs with the shapes: gardeyn4 and gardeyn5 contain slender and concave parts, for which rectangles are a poor substitute.")
FIG('Fig12_benchmark', 'Strip utilisation on six public benchmark instances at 1 mm spacing.')

H1('5. Discussion')
P('Shape-aware nesting reduced scrap in every order, but scrap is not the same as cost. The accounting separates two mechanisms. A saved sheet is money that is not spent. A longer remnant is money tied up in stock, and it returns only when a later order uses it. In lean terms the second mechanism exchanges scrap for inventory, one waste for another, unless the remnant has a planned use. Four of the six orders fall in this group. A shop that installs nesting software without a remnant register should therefore expect less than the utilisation figures suggest.')
P('Combining orders is the practical answer. The mixed order saved a sheet, and small parts such as gussets, hooks and foot discs found room between large ones. The openings in the chair side frame were not used, because the heuristic treats each part by its outer outline; filling them with small parts would reduce scrap further.')
H2('5.1 Standard work for the planner (RQ4)')
P('Figure 13 turns the results into a routine. (1) Look in the remnant register before opening a new sheet. (2) Nest true outlines; a short automatic run already gives most of the gain. (3) Set the spacing to the kerf plus a tested margin; about 1 mm was sufficient for the material result, while 5 mm cost up to '+f1(c51.max())+'% in length. (4) Compare two layouts by sheets first and scrap mass second. (5) Register every end piece of at least 250 mm. Three weekly indicators show whether the routine holds: scrap share, remnant reuse rate and sheets per order.')
FIG('Fig13_standard_work', 'Standard-work routine for the nesting planner and weekly indicators (Control step).')
H2('5.2 Limitations')
P('The outlines were designed by the authors; they are typical in form but were not taken from a shop, and other designs and quantities will give other numbers. The baseline is an algorithm working on rectangles. A skilled operator who interlocks parts by eye may do better than the baseline, so the savings should not be read as savings over current practice. Prices, resale ratio and remnant credit are assumptions. Edge quality, distortion, clamping, grain direction, cutting time, gas and energy were not examined, and the safe minimum spacing must be tested on the machine. The common-line figures are upper bounds. The sheet-by-sheet procedure is a heuristic and does not prove that the number of sheets is minimal.')

H1('6. Conclusions')
P(f"For six orders of household products cut from 2 mm aluminium sheet, nesting true outlines instead of rectangles raised mean utilisation from {f1(S['util']['BB'])}% to {f1(S['util']['S10'])}%, reduced scrap mass by {rg(sc,0)}% and lowered net material cost by {f1(S['base'])}% on average. Two orders saved a whole sheet. In the other four the benefit was a longer remnant, which has value only if it is reused. A spacing near 1 mm captured the material gain available from closer placement, free rotation gave no gain at equal search time, and the scrap resale ratio was the most influential economic parameter. The lean mapping makes these effects visible with three indicators and a six-step routine. Validation with real shop orders, operators’ layouts and measured kerf is the next step.")

H1('Declarations')
P('*Author contributions.* S. Asmal: conceptualization, supervision, writing – review and editing. A. Mapparaga: methodology, software, formal analysis, visualization, writing – original draft. F. N. Jannah: software, validation, writing – review and editing.')
P('*Funding.* This research received no external funding. *Competing interests.* The authors declare none.')
P('*Data and code availability.* Part outlines, code, layouts and results: https://github.com/adibmprg/alumuniumnesting. Public benchmark instances: https://github.com/ESICUP/datasets (CC0-1.0).', al='l')
P('*Use of AI tools.* An AI model (Claude, Anthropic) assisted with the part drawings, simulation code, figures and drafting of the text. The authors are responsible for the content of the paper.')
H1('References')
src = open('src/build_refs_source.py').read(); i = src.index('refs = ['); ns = {}; exec(src[i:src.index("]\nfor rf in refs")+1], ns)
R = ns['refs']; R = [r.replace('Productivity Press, Portland.', 'Productivity Press, Cambridge, MA.').replace('Lean Enterprise Institute, Cambridge, MA.', 'Lean Enterprise Institute, Brookline, MA.').replace('87(5-8), 1865-1884.', '87(5-8), 1865-1884. https://doi.org/10.1007/s00170-016-8609-1') for r in R]
import re
for r in R:
    r = r.replace('S93-S105', 'S93–S105').replace('87(5-8)', '87(5–8)').replace(' green - a', ' green – a').replace('TOPOS - a', 'TOPOS – a').replace('CO2e', 'CO_{2}e').replace(', licence CC0-1.0', '')
    r = re.sub(r'(?<=\d)-(?=\d+[,.])', '–', r) if 'doi.org' not in r else re.sub(r'(?<=\d)-(?=\d+[,.])', '–', r.split(' https')[0]+' ')+'https'+r.split(' https')[1]
    p = P(r, size=9.5, after=3, al='l'); p.paragraph_format.left_indent = Cm(.8); p.paragraph_format.first_line_indent = Cm(-.8)
fp = s.footer.paragraphs[0]; fp.alignment = AL.CENTER; r = fp.add_run()
for t, x in (('begin', None), (None, 'PAGE'), ('end', None)):
    if t: e = OxmlElement('w:fldChar'); e.set(qn('w:fldCharType'), t)
    else: e = OxmlElement('w:instrText'); e.text = x
    r._r.append(e)
d.core_properties.title = 'Lean material-waste reduction in aluminium sheet laser cutting'; d.core_properties.author = 'Sapta Asmal; Adib Mapparaga; Fathinah Nur Jannah'
d.save('manuscript/Manuscript_Lean_Aluminium_Nesting.docx'); print(fn, tn)
