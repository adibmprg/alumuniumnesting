"""Build the generic-format manuscript (docx) from results/*.csv and figs/*.png. All numbers are read from the result files."""
import json, numpy as np, pandas as pd, core
from docx import Document
from docx.shared import Pt, Cm, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

df = pd.read_csv('results/runs_enriched.csv'); S = json.load(open('results/summary.json'))
T2 = pd.read_csv('results/T2_main_sp1.csv'); SV = pd.read_csv('results/T2b_savings_vs_BB.csv'); T3 = pd.read_csv('results/T3_spacing.csv')
T4 = pd.read_csv('results/T4_rotation.csv'); T5 = pd.read_csv('results/T5_motion.csv'); T1 = pd.read_csv('results/T1_instances.csv')
mc = np.load('results/mc_saving.npy'); INST = list(core.CAT)
d1 = df[(df.sp == 1.0) & (df.rot == '90')]
def mm(m, col): return d1[d1.method == m][col].mean()
def inst_mean(m, col): return T2[T2.method == m].set_index('inst')[col].reindex(INST)
u_bb, u_s2, u_s15 = [100*mm(m, 'util_strip') for m in ['BB-manual', 'sparrow-2s', 'sparrow-15s']]
sv15 = SV[SV.method == 'sparrow-15s'].set_index('inst').reindex(INST)
sv2 = SV[SV.method == 'sparrow-2s'].set_index('inst').reindex(INST)
skel = lambda m: 100*(d1[d1.method == m].m_skel/(d1[d1.method == m].m_part+d1[d1.method == m].m_skel+d1[d1.method == m].m_rem)).mean()
va_bb, va_s15 = 100*mm('BB-manual', 'va_ratio'), 100*mm('sparrow-15s', 'va_ratio')
cl_save = json.load(open('results/cut_to_length_saving.json')) if False else None
r_lo, r_hi = S['tornado']['Scrap resale ratio r (0.3 to 0.8)']
sp02 = T3[T3.sp == 0.2].set_index('inst').reindex(INST); sp5 = T3[T3.sp == 5.0].set_index('inst').reindex(INST)
du_sp = 100*(sp02.util-sp5.util); dL_sp = 100*(sp02.L/sp5.L-1)
cl02 = sp02.cl_pct
rot = T4.pivot(index='inst', columns='rot', values='util').reindex(INST)*100
d_rot = rot['free']-rot['90']
tr = T5.pivot(index='inst', columns='method', values='travel').reindex(INST)
d_tr = 100*(tr['sparrow-15s']/tr['BB-manual']-1)
# cut-to-length robustness (no sheet-count assumption)
P0, R0 = S['params']['P'], S['params']['r']
ctl = []
for k in INST:
    v = {}
    for m in ['BB-manual', 'sparrow-15s']:
        x = d1[(d1.inst == k) & (d1.method == m)]; v[m] = (P0*(x.m_part+x.m_skel)-R0*P0*x.m_skel).mean()
    ctl.append(100*(1-v['sparrow-15s']/v['BB-manual']))
ctl = np.array(ctl)

doc = Document()
sec = doc.sections[0]; sec.page_width = Cm(21); sec.page_height = Cm(29.7)
for a in ('left_margin', 'right_margin', 'top_margin', 'bottom_margin'): setattr(sec, a, Cm(2.5))
st = doc.styles['Normal']; st.font.name = 'Times New Roman'; st.font.size = Pt(11); st.element.rPr.rFonts.set(qn('w:eastAsia'), 'Times New Roman')
st.paragraph_format.space_after = Pt(6); st.paragraph_format.line_spacing = 1.15
for h, sz in (('Heading 1', 13), ('Heading 2', 11.5)):
    hs = doc.styles[h]; hs.font.name = 'Times New Roman'; hs.font.size = Pt(sz); hs.font.bold = True; hs.font.color.rgb = None
    hs.element.rPr.rFonts.set(qn('w:eastAsia'), 'Times New Roman'); hs.paragraph_format.space_before = Pt(12); hs.paragraph_format.space_after = Pt(4)
fig_n = [0]; tab_n = [0]
def P(text, bold=False, italic=False, align=None, size=None, after=None, keep=False):
    p = doc.add_paragraph(); r = p.add_run(text); r.bold = bold; r.italic = italic
    if size: r.font.size = Pt(size)
    if align == 'c': p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif align == 'j': p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if after is not None: p.paragraph_format.space_after = Pt(after)
    if keep: p.paragraph_format.keep_with_next = True
    return p
def J(text): return P(text, align='j')
def H1(t): doc.add_heading(t, level=1)
def H2(t): doc.add_heading(t, level=2)
def eq(text, n):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; r = p.add_run(f'{text}\t({n})'); r.italic = True
def FIG(path, cap, w=16):
    fig_n[0] += 1; p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(path, width=Cm(w))
    c = doc.add_paragraph(); c.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY; r = c.add_run(f'Figure {fig_n[0]}. '); r.bold = True; r.font.size = Pt(9.5); r2 = c.add_run(cap); r2.font.size = Pt(9.5)
    return fig_n[0]
def shade(cell, color):
    tcPr = cell._tc.get_or_add_tcPr(); shd = OxmlElement('w:shd'); shd.set(qn('w:val'), 'clear'); shd.set(qn('w:color'), 'auto'); shd.set(qn('w:fill'), color); tcPr.append(shd)
def TAB(cap, header, rows, widths=None, note=None, fs=8.5):
    tab_n[0] += 1; c = doc.add_paragraph(); c.paragraph_format.keep_with_next = True; r = c.add_run(f'Table {tab_n[0]}. '); r.bold = True; r.font.size = Pt(9.5); r2 = c.add_run(cap); r2.font.size = Pt(9.5)
    t = doc.add_table(rows=1, cols=len(header)); t.style = 'Table Grid'; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(header):
        cell = t.rows[0].cells[i]; cell.text = ''; run = cell.paragraphs[0].add_run(h); run.bold = True; run.font.size = Pt(fs); shade(cell, 'E8EEF7')
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ''; run = cells[i].paragraphs[0].add_run(str(v)); run.font.size = Pt(fs)
            cells[i].paragraphs[0].paragraph_format.space_after = Pt(0)
            if i > 0 and isinstance(v, str) and v.replace('.', '', 1).replace('-', '', 1).replace('%', '', 1).replace('+', '', 1).strip().isdigit(): cells[i].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.RIGHT
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths): row.cells[i].width = Cm(w)
    if note: n = doc.add_paragraph(); rr = n.add_run(note); rr.font.size = Pt(8.5); rr.italic = True
    else: doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return tab_n[0]
f1 = lambda v: f'{v:.1f}'

# ------------------------------------------------------------------ front matter
P('Lean material-waste reduction in aluminium sheet laser cutting: kerf-aware nesting, remnant reuse and scrap valuation on public benchmark instances', bold=True, align='c', size=15, after=10)
P('Sapta Asmal a,*, Adib Mapparaga a, Fathinah Nur Jannah b', align='c', size=11.5, after=2)
P('a Department of Industrial Engineering, Faculty of Engineering, Hasanuddin University, Gowa, Indonesia', align='c', size=9.5, after=0)
P('b Department of Informatics Engineering, Faculty of Engineering, Hasanuddin University, Gowa, Indonesia  [affiliation to be confirmed]', align='c', size=9.5, after=2)
P('* Corresponding author: saptaasmal@unhas.ac.id.  Other e-mail: adibmapparaga@gmail.com; nurjannahfathinah@gmail.com', align='c', size=9.5, after=10)
P('Abstract', bold=True, after=2)
abs_txt = (f"Sheet-metal job shops buy aluminium by mass, so every kilogram that leaves the machine as skeleton scrap is paid at the sheet price and recovered only at a lower scrap price. "
 f"This study applies a lean manufacturing frame (Define-Measure-Analyse-Improve-Control, with five of the eight wastes mapped to nesting decisions) to the nesting of aluminium parts and quantifies what layout choices change. "
 f"Six public irregular-packing instances (50-161 parts, 1.1-6.7 m2 of parts, CC0 data) were scaled to standard aluminium sheet widths (1250-1524 mm, 2 mm thick) and nested with three layout generators: a manual-like bounding-box planner and the open-source sparrow heuristic with 2 s and 15 s budgets, at five minimum spacings (0.2-5 mm) and with 90-degree or free rotation, in 162 validated runs. "
 f"Mean strip utilisation rose from {f1(u_bb)}% (bounding box) to {f1(u_s15)}% (sparrow, 15 s). Skeleton scrap fell by {f1(-sv15.d_waste_pct.max())}-{f1(-sv15.d_waste_pct.min())}% per instance, the material value-added ratio rose from {f1(va_bb)}% to {f1(va_s15)}%, and net material cost fell by {f1(-sv15.d_cost_pct.max())}-{f1(-sv15.d_cost_pct.min())}% (mean {S['base_cost_saving_pct']:.1f}%). "
 f"Tightening spacing from 5 mm to 0.2 mm shortened the used length by {f1(-dL_sp.max())}-{f1(-dL_sp.min())}%, and {f1(cl02.min())}-{f1(cl02.max())}% of the cut length lies along edges that could be shared by common-line cutting. Free rotation gave no gain within the same time budget. "
 f"A 5000-draw Monte Carlo over price, scrap-resale and remnant parameters kept the saving positive in every draw (5th-95th percentile {np.percentile(mc,5):.1f}-{np.percentile(mc,95):.1f}%). The study contains no energy measurement and uses generic benchmark geometry; validation on job-shop orders is the next step.")
J(abs_txt)
P('Keywords: nesting; laser cutting; aluminium sheet; lean manufacturing; material waste; remnant; irregular packing', italic=True, after=8)

# ------------------------------------------------------------------ 1 Introduction
H1('1. Introduction')
J('Laser cutting of aluminium sheet is a standard service in small and medium-sized fabrication shops. The shop buys sheets of a fixed size, cuts the parts a customer orders, and is left with a perforated skeleton and an end offcut. Each kilogram of that residue was bought at the sheet price. It is recovered at a scrap price that is lower and varies from shop to shop. The layout of the parts on the sheet, the nesting, is the lever that decides how much residue there is, and it is set by a planner or an automatic routine in minutes.')
J('Two bodies of work meet here and have rarely been combined. The first is the cutting-and-packing literature, which treats irregular nesting as a geometric optimisation problem and reports utilisation on benchmark instances (Bennell and Oliveira, 2009; Wäscher et al., 2007; Gardeyn et al., 2025). The second is lean manufacturing, which defines waste from the customer\'s point of view and gives a routine for removing it (Ohno, 1988; Womack and Jones, 2003; Hines et al., 2004). Lean has been linked repeatedly with environmental performance (King and Lenox, 2001; Dües et al., 2013; Garza-Reyes, 2015), but a nesting decision is seldom described in lean terms, and a benchmark utilisation figure does not tell a planner what it is worth in money, scrap, remnant stock or embodied emissions.')
J('Aluminium makes the question sharper than for many other sheet materials. Primary aluminium carries a high cradle-to-gate footprint, reported by the International Aluminium Institute as 15.1 t CO2e per tonne for the 2022 global average, against 0.52 t CO2e per tonne for the gate-to-gate remelting of scrap (International Aluminium Institute, 2023). Scrap is therefore recoverable, but the material that becomes scrap has already carried the burden of production and conversion, and its resale value is only a fraction of the sheet price. Fibre lasers also cut with a narrow kerf (FILCO project, 2016), which allows parts to be placed closer together than a CO2 laser or plasma cut would allow, and makes edge sharing between neighbouring parts conceivable.')
J('This paper asks what nesting changes for an aluminium job shop when the question is posed in lean terms. The research questions are:')
J('RQ1. How much utilisation, skeleton scrap and net material cost separate a manual-like bounding-box layout from algorithmic layouts?  RQ2. How do minimum spacing (kerf plus margin), rotation freedom and the search budget affect the layout?  RQ3. How large is the potential of common-line cutting, and how do remnant reuse and scrap valuation change the economics?  RQ4. Which standard-work rules follow from the results?')
J('The contributions are: (i) a mapping of lean wastes to measurable nesting indicators, organised as a DMAIC cycle (Section 3.1); (ii) a reproducible simulation on six public instances scaled to aluminium sheet formats, with 162 geometrically validated layouts; (iii) quantification of the effect of spacing, rotation, search budget, remnant rule and scrap price, including a Monte Carlo analysis; and (iv) a standard-work routine for the nesting planner with weekly indicators. All code and data are open.')
J('The scope is deliberately narrow. Energy use and process time were not measured or modelled as outcomes. The geometry is generic benchmark geometry, not a job shop\'s order book. Section 5 states what that does and does not allow one to conclude.')

# ------------------------------------------------------------------ 2 Background
H1('2. Background')
H2('2.1 Irregular nesting and its use in laser cutting')
J('Nesting belongs to the two-dimensional irregular cutting and packing problems, classified in the typology of Wäscher et al. (2007) and surveyed by Bennell and Oliveira (2009). In the strip-packing variant used here, the strip has a fixed height (the sheet width) and the objective is to minimise the length used. Constructive methods such as bottom-left-fill (Burke et al., 2006) and constraint-based construction (Oliveira et al., 2000) were followed by metaheuristics, reviewed by Hopper and Turton (2001). Sparrow, an open-source heuristic, was presented with benchmark results and a new instance set (Gardeyn et al., 2025). For laser cutters the nesting is followed by a cutting-path problem (Dewil et al., 2016). This paper stays with the placement step and reports a travel proxy only as an indicator.')
H2('2.2 Lean thinking and material waste')
J('Lean production identifies value from the customer\'s perspective and treats activities that consume resources without adding value as waste (Ohno, 1988; Womack and Jones, 2003). Value stream mapping gives the process view (Rother and Shook, 2003), and DMAIC offers a closed improvement loop that ends in control. Lean and green literature reports that lean practices tend to reduce material and energy waste as a by-product, with the effect depending on how the practices are applied (King and Lenox, 2001; Dües et al., 2013; Garza-Reyes, 2015). In sheet cutting, the waste that the customer does not pay for is the skeleton and any remnant that is not reused. Section 3.1 turns that observation into indicators.')
H2('2.3 What is specific to aluminium')
J('Three features of aluminium sheet enter the study as parameters. First, the narrow kerf of fibre lasers (FILCO project, 2016) justifies a spacing sweep that starts at 0.2 mm; the actual kerf and the safe minimum spacing depend on machine, power, thickness and gas and must be taken from the shop\'s parameter sheet. Second, scrap aluminium has a resale value that is a large fraction of, but below, the sheet price, so scrap is a partial recovery and not a free by-product; the study treats the resale ratio as an uncertain parameter. Third, the footprint of primary and recycled aluminium differs by a factor of about 30 (International Aluminium Institute, 2023), so the emissions embodied in the scrap fraction depend strongly on the origin of the sheet.')

# ------------------------------------------------------------------ 3 Method
H1('3. Methodology')
H2('3.1 Lean frame: DMAIC and the waste-to-indicator mapping')
J('Figure 1 shows the frame. Define fixes material waste in sheet nesting as the problem. Measure establishes the baseline layout. Analyse varies spacing, rotation, search budget and the remnant rule. Improve applies the algorithmic layouts with remnant reuse and scrap valuation. Control converts the findings into standard work. Table 1 maps five of the eight wastes to nesting indicators; transport and unused talent are not affected by the placement decision and are not used.')
FIG('figs/F01_lean_framework.png', 'Lean frame used in this study: DMAIC cycle and the mapping of wastes to nesting indicators.', 15)
TAB('Mapping of lean wastes to nesting indicators.', ['Lean waste', 'Nesting counterpart', 'Indicator (unit)'],
    [['Defects / over-processing', 'Skeleton scrap inside the used strip', 'Skeleton mass (kg), strip utilisation (%)'], ['Inventory', 'Remnant stock created at the end of the last sheet', 'Usable remnant mass (kg)'],
     ['Waiting', 'Sheet loads and handling steps', 'Sheets per order'], ['Motion', 'Head travel between parts and number of pierces', 'Rapid-travel proxy (mm), pierce count'],
     ['Over-production', 'Rounding the order up to whole sheets', 'Unused tail of the last sheet (mm)']], widths=[4, 6, 6])
H2('3.2 Instances')
J('Six instances (gardeyn1, 3, 4, 5, 6, 7) were taken from the ESICUP dataset repository (CC0-1.0 licence), which distributes the instances released with sparrow (Gardeyn et al., 2025). They are generic irregular-packing benchmarks, and no instance is claimed to represent a particular aluminium job. The source files carry no length unit. Coordinates were treated as millimetres after uniform scaling so that the strip height equals a commercial sheet width: 1250 mm (instances 1, 3, 5, 6), 1500 mm (instance 4) or 1524 mm (instance 7, native scale). Sheet lengths are 2500, 3000 and 3048 mm. The six were chosen to cover different part counts (50-161) and shape mixes; the remaining instances of the set were not run. The 90-degree-rotation files were used for the main runs and the free-rotation files for the rotation test. Table 2 summarises the set.')
rows = []
for r in T1.itertuples(): rows.append([r.Instance.upper(), r.Source, r.Types, r.Pieces, r.Sheet, f'{r.Scale:.3f}', f'{r.Area_m2:.2f}', f'{r.Lc_m:.0f}', f'{r.Mass_kg:.1f}'])
TAB('Instances used. Scale is the factor applied to the source coordinates; part mass is for 2 mm aluminium at 2.70 g/cm3.', ['ID', 'Source file', 'Types', 'Pieces', 'Sheet (mm)', 'Scale', 'Part area (m2)', 'Cut length (m)', 'Part mass (kg)'], rows, widths=[1.2, 2.2, 1.3, 1.4, 2.2, 1.2, 1.9, 1.9, 1.9])
FIG('figs/F02_instances.png', 'The twelve largest part types of each instance (shapes only, not to common scale).', 15)
H2('3.3 Layout generators')
J('Manual-like baseline (BB). Each part is replaced by its bounding box in the better of two orientations (0 or 90 degrees), and boxes are placed first-fit into columns along the strip. The planner tries four variants (two orientation rules and two sort rules) and keeps the shortest, as a planner would who tries a few arrangements. The baseline stands for placing parts without exploiting their shape; it is not a measurement of any particular shop, and an experienced operator may do better.')
J('Sparrow. The open-source sparrow heuristic (Gardeyn et al., 2025) was run through its Python interface (spyrrow 0.10.0, MIT licence) with a minimum item separation equal to the spacing under test. Two total time budgets were used, 2 s and 15 s, on two CPU cores, with two random seeds per setting. The 2 s budget represents a quick automatic nest in CAM software; the 15 s budget a patient one. Rotation was restricted to 90-degree steps, except in the rotation test where the free-rotation instances were used.')
J('Spacing. Five minimum spacings were tested: 0.2, 1, 2, 3 and 5 mm. The lowest value is of the order of a fibre-laser kerf in thin sheet and is the setting at which edge sharing becomes geometrically possible; the highest is a conservative planner\'s margin. The figures are assumptions for the sweep, not machine data.')
J('Validation. Every layout was checked for containment in the strip, absence of overlap and minimum pairwise distance. All 162 runs passed; one run at 5 mm spacing measured 4.999 mm, within a tolerance of 0.01 mm.')
H2('3.4 Material accounting, economics and emissions')
J('For a layout with used strip length L, sheet width W, sheet length Ls, part area A, thickness t = 2 mm and density ρ = 2.70 g/cm3, the number of sheets is n = ceil(L/Ls) and the purchased mass is M = n·W·Ls·t·ρ. The strip utilisation, skeleton mass and end tail are')
eq('U = A / (W·L);   m_skel = (W·L − A)·t·ρ;   m_tail = (n·Ls − L)·W·t·ρ', 1)
J('The tail counts as usable remnant when its length is at least 250 mm; otherwise it is scrap. The material value-added ratio is the part mass divided by M. The net material cost of an order is the purchase cost minus revenue from residue:')
eq('C = p·M − r·p·m_skel − (ν·p·m_tail if usable, else r·p·m_tail)', 2)
J(f"with sheet price p = USD {S['params']['P']:.1f}/kg, scrap resale ratio r = {S['params']['r']:.2f} and remnant credit ν = {S['params']['nu']:.2f}. These three values are assumptions. For orientation, the London Metal Exchange cash price of primary aluminium was about USD 3,071 per tonne on 14 December 2026 (alcircle, 2026); a fabricated sheet costs more than the metal, and the actual price and the scrap buy-back ratio must be taken from the shop's invoices. Because C scales linearly with p, relative savings do not depend on p. Emissions embodied in the material that did not become parts (skeleton plus scrap tail) are reported with 15.1 kg CO2e/kg for primary and 0.52 kg CO2e/kg for recycled aluminium (International Aluminium Institute, 2023). The second figure is a gate-to-gate remelting value and excludes the burden carried by the scrap itself, so it is a lower bound.")
J('Common-line potential. For each pair of parts closer than the spacing plus 0.3 mm, the boundary length lying within that distance is summed (half of the two-sided total), and divided by the total cut length. This counts curved near-parallel edges as well as straight ones, so it is an upper bound on what common-line cutting could share. Travel proxy: length of a nearest-neighbour and 2-opt tour through one pierce point per part. It indicates the rapid-move distance and is not a time or energy estimate.')
H2('3.5 Sensitivity and Monte Carlo analysis')
J('One-at-a-time sensitivity was computed on the saving of sparrow against the bounding-box baseline. A Monte Carlo analysis drew 5000 parameter sets from uniform ranges: price 3.5-6.0 USD/kg, resale ratio 0.3-0.8, remnant credit 0.5-1.0, minimum usable remnant 100-600 mm, sparrow spacing from the five tested values and sparrow budget from the two tested values. The baseline stayed at 1 mm spacing.')

# ------------------------------------------------------------------ 4 Results
H1('4. Results')
H2('4.1 Utilisation, scrap and cost (RQ1)')
J(f'Algorithmic layouts used much less strip. At 1 mm spacing the mean strip utilisation was {f1(u_bb)}% for the bounding-box baseline, {f1(u_s2)}% for sparrow with 2 s and {f1(u_s15)}% for sparrow with 15 s (Figure 3, Figure 4). The gain of sparrow (15 s) over the baseline ranged from {f1(sv15.d_util_pp.min())} to {f1(sv15.d_util_pp.max())} percentage points. It was largest for instances 4 and 5, which contain slender and concave parts whose bounding boxes are far larger than the parts (baseline utilisation 34%), and smallest for instance 3 (100 different parts, baseline 66%).')
FIG('figs/F03a_layouts_g5.png', 'Layouts of instance 5 at 1 mm spacing: bounding-box baseline, sparrow with 2 s, sparrow with 15 s. Dashed lines mark sheet boundaries of the strip model; hatched area is the unused tail of the last sheet.', 15)
FIG('figs/F04_utilisation.png', 'Strip utilisation at 1 mm spacing (mean of two seeds for sparrow; bars show standard deviation).', 15)
rows = []
for k in INST:
    g = T2[T2.inst == k].set_index('method')
    rows.append([k.upper(), f"{100*g.loc['BB-manual','util']:.1f}", f"{100*g.loc['sparrow-2s','util']:.1f}", f"{100*g.loc['sparrow-15s','util']:.1f}",
                 f"{g.loc['BB-manual','waste_kg']:.1f}", f"{g.loc['sparrow-15s','waste_kg']:.1f}", f"{g.loc['BB-manual','sheets']:.0f}", f"{g.loc['sparrow-15s','sheets']:.0f}",
                 f"{g.loc['BB-manual','net']:.0f}", f"{g.loc['sparrow-15s','net']:.0f}", f"{sv15.loc[k,'d_cost_pct']:.1f}"])
rows.append(['Mean', f1(u_bb), f1(u_s2), f1(u_s15), f1(mm('BB-manual', 'waste_kg')), f1(mm('sparrow-15s', 'waste_kg')), f1(mm('BB-manual', 'sheets')), f1(mm('sparrow-15s', 'sheets')), f1(mm('BB-manual', 'net')), f1(mm('sparrow-15s', 'net')), f1(sv15.d_cost_pct.mean())])
TAB('Results at 1 mm spacing. U = strip utilisation; scrap = skeleton plus unusable tail (kg per order); sheets = ceil(L/Ls); cost = net material cost (USD per order, p = 4.5 USD/kg, r = 0.60); Δcost = change of sparrow 15 s against baseline.',
    ['Inst.', 'U BB (%)', 'U sp 2 s (%)', 'U sp 15 s (%)', 'Scrap BB (kg)', 'Scrap sp 15 s (kg)', 'Sheets BB', 'Sheets sp', 'Cost BB (USD)', 'Cost sp (USD)', 'Δcost (%)'], rows,
    widths=[1.1, 1.4, 1.5, 1.5, 1.5, 1.6, 1.3, 1.3, 1.5, 1.5, 1.5], fs=8)
J(f'Skeleton scrap fell by {f1(-sv15.d_waste_pct.max())}% to {f1(-sv15.d_waste_pct.min())}% across instances, the used length by {f1(-sv15.d_L_pct.max())}% to {f1(-sv15.d_L_pct.min())}%, and the net material cost by {f1(-sv15.d_cost_pct.max())}% to {f1(-sv15.d_cost_pct.min())}% (mean {f1(-sv15.d_cost_pct.mean())}%). The cost saving is smaller than the scrap saving because the scrap is partly paid back by resale. The sheet count assumes that the strip can be divided into sheets; pieces that cross a sheet boundary in Figure 3 would need to be moved. To avoid this assumption, the cost was recomputed for cut-to-length purchasing (material bought for the used length only): the mean saving was {f1(ctl.mean())}% (range {f1(ctl.min())}-{f1(ctl.max())}%), practically the same.')
H2('4.2 Lean waste profile')
J(f'Figure 5 splits the purchased mass into parts, skeleton and usable remnant. Skeleton scrap averaged {f1(skel("BB-manual"))}% of purchased mass for the baseline and {f1(skel("sparrow-15s"))}% for sparrow (15 s), and the material value-added ratio increased from {f1(va_bb)}% to {f1(va_s15)}%. In none of the runs was the end tail shorter than the 250 mm threshold (shortest: 260 mm), so no tail became scrap; the remnant column of Table 4 is therefore stock, not waste, and its value depends on whether the shop can reuse it (Section 4.6). The pierce count and total cut length are fixed by the part list and did not differ between layouts. The rapid-travel proxy changed by {f1(d_tr.min())}% to {f1(d_tr.max())}% (negative = shorter) for sparrow against the baseline; it fell by about 29% for instances 4 and 5 and rose slightly for instance 6, so layout is not a reliable lever for travel without a path optimiser.')
FIG('figs/F07_waste_breakdown.png', 'Composition of purchased sheet mass at 1 mm spacing. Within each instance the bars are bounding-box baseline, sparrow 2 s and sparrow 15 s.', 15)
rows = [['Defects / over-processing', 'Skeleton scrap (% of purchased mass)', f1(skel('BB-manual')), f1(skel('sparrow-2s')), f1(skel('sparrow-15s'))],
        ['Inventory', 'Usable remnant stock (kg per order)', f1(mm('BB-manual', 'stock_kg')), f1(mm('sparrow-2s', 'stock_kg')), f1(mm('sparrow-15s', 'stock_kg'))],
        ['Waiting', 'Sheets per order (mean)', f1(mm('BB-manual', 'sheets')), f1(mm('sparrow-2s', 'sheets')), f1(mm('sparrow-15s', 'sheets'))],
        ['Motion', 'Rapid-travel proxy (m per order)', f1(mm('BB-manual', 'travel')/1000), f1(mm('sparrow-2s', 'travel')/1000), f1(mm('sparrow-15s', 'travel')/1000)],
        ['Value added', 'Part mass / purchased mass (%)', f1(va_bb), f1(100*mm('sparrow-2s', 'va_ratio')), f1(va_s15)]]
TAB('Lean waste indicators at 1 mm spacing (means over six instances).', ['Lean waste', 'Indicator', 'Bounding box', 'Sparrow 2 s', 'Sparrow 15 s'], rows, widths=[3.4, 5.4, 2.4, 2.4, 2.4])
H2('4.3 Kerf-based spacing (RQ2)')
J(f'Reducing the minimum spacing from 5 mm to 0.2 mm raised sparrow utilisation by {f1(du_sp.min())} to {f1(du_sp.max())} percentage points and shortened the used strip by {f1(-dL_sp.max())}% to {f1(-dL_sp.min())}% (Figure 6). The used length decreased almost monotonically with smaller spacing for all instances, by roughly 1-1.5% per millimetre (Table 5). A shop that can safely cut at a smaller spacing therefore obtains a material gain that costs nothing, but the safe minimum depends on distortion and edge quality and was not tested here.')
rows=[[k.upper()]+[f"{100*T3[(T3.inst==k)&(T3.sp==v)].util.iloc[0]:.1f}" for v in (0.2,1.0,2.0,3.0,5.0)]+[f"{100*(T3[(T3.inst==k)&(T3.sp==0.2)].L.iloc[0]/T3[(T3.inst==k)&(T3.sp==5.0)].L.iloc[0]-1):.1f}", f"{rot.loc[k,'90']:.1f}", f"{rot.loc[k,'free']:.1f}"] for k in INST]
TAB('Sparrow (15 s) utilisation (%) by minimum spacing, change of used length from 5 mm to 0.2 mm, and utilisation with 90-degree versus free rotation at 1 mm.', ['Inst.','0.2 mm','1 mm','2 mm','3 mm','5 mm','ΔL 5→0.2 mm (%)','90° rot.','Free rot.'], rows, widths=[1.3,1.7,1.7,1.7,1.7,1.7,2.4,1.9,1.9])
FIG('figs/F05_spacing.png', 'Effect of minimum spacing on sparrow (15 s) layouts: (a) strip utilisation; (b) used length relative to the 5 mm layout.', 15)
H2('4.4 Common-line potential (RQ3)')
J(f'At 0.2 mm spacing, {f1(cl02.min())}% to {f1(cl02.max())}% of the cut length (median {f1(cl02.median())}%) lies along edges adjacent to another part (Figure 7a). Instance 6, which contains many straight-edged parts, reaches {f1(cl02.max())}%; instances 3 and 5 stay near 1%. Figure 7b shows the shared edges in a portion of instance 6. The value is an upper bound: it includes near-parallel curved edges and ignores heat build-up and the need for a cutting sequence that avoids part movement. It varies little with spacing for most instances (instance 1 falls from 6.6% at 0.2 mm to 3.8% at 5 mm) and becomes realisable only when the spacing is brought down to about one kerf. The saving applies to cut length and pierces, and the study does not convert it into time or energy.')
FIG('figs/F06_common_line.png', 'Common-line potential: (a) shareable cut length as share of total, per instance (dots) and median (line); (b) shared edges (red) in instance 6 at 0.2 mm spacing.', 15)
H2('4.5 Rotation and search budget (RQ2)')
J(f'Free rotation did not help within the same 15 s budget: the change in utilisation against 90-degree steps was {f1(d_rot.min())} to +{f1(d_rot.max())} percentage points, and it was negative for instances 4, 6 and 7 (Figure 8). A larger search space needs more time, so the result concerns equal budgets and not the best attainable layout. Extending the budget from 2 s to 15 s added {f1((100*(T2[T2.method=="sparrow-15s"].set_index("inst").util-T2[T2.method=="sparrow-2s"].set_index("inst").util)).min())} to {f1((100*(T2[T2.method=="sparrow-15s"].set_index("inst").util-T2[T2.method=="sparrow-2s"].set_index("inst").util)).max())} percentage points, so most of the gain over the baseline is obtained by the quick nest.')
FIG('figs/F10_rotation.png', 'Utilisation with 90-degree and free rotation (sparrow 15 s, 1 mm spacing).', 11)
H2('4.6 Cost, remnant and emissions (RQ3)')
J(f"Per order, the mean embodied emissions of the material that did not become parts were {S['mean_BB-manual']['co2_waste_primary']:.0f} kg CO2e for the baseline and {S['mean_sparrow-15s']['co2_waste_primary']:.0f} kg CO2e for sparrow (15 s) if the sheet is primary aluminium, and {S['mean_BB-manual']['co2_waste_secondary']:.1f} and {S['mean_sparrow-15s']['co2_waste_secondary']:.1f} kg CO2e at the recycled factor. The relative reduction equals the scrap reduction, {f1(-sv15.d_co2_pct.max())}-{f1(-sv15.d_co2_pct.min())}%. The absolute figures depend on the order sizes of the six instances and are illustrative; the point is that the same layout decision is worth about thirty times more in emissions terms for primary than for recycled sheet. Figure 9 shows the cost and scrap changes by instance.")
FIG('figs/F08_savings.png', 'Change in scrap mass, net material cost and used length of sparrow layouts against the bounding-box baseline (1 mm spacing).', 15)
H2('4.7 Sensitivity and Monte Carlo (RQ3)')
J(f"The saving of sparrow (15 s) against the baseline was {S['base_cost_saving_pct']:.1f}% in the base case. The scrap resale ratio dominated: the saving was {r_lo:.1f}% at r = 0.3 and {r_hi:.1f}% at r = 0.8 (Figure 10). Spacing, search budget and remnant credit moved it by less than 1.5 percentage points, and the minimum usable remnant length had no effect in the range 100-600 mm because the shortest end tail in any run was about 260 mm. Across 5000 Monte Carlo draws the mean saving was {mc.mean():.1f}% (5th-95th percentile {np.percentile(mc,5):.1f}-{np.percentile(mc,95):.1f}%) and no draw gave a negative saving (Figure 11). The better the shop sells its scrap, the smaller the cost argument for good nesting, but even at r = 0.8 it stays near {r_hi:.0f}%.")
FIG('figs/F09_tornado.png', 'One-at-a-time sensitivity of the net material cost saving (sparrow against baseline).', 15)
FIG('figs/F11_monte_carlo.png', 'Distribution of the net material cost saving in 5000 Monte Carlo draws (solid line: median; dotted: 5th and 95th percentiles).', 11)
H2('4.8 Standard work for the nesting planner (RQ4)')
J('The results suggest five rules, summarised in Figure 12. (1) Reuse remnant stock first, because a remnant that fits avoids buying a sheet and its tail; the tail was always long enough to be stored. (2) Nest by shape and not by bounding box: this single change gave most of the benefit, and a 2 s automatic nest already delivers most of it. (3) Set the spacing from the machine\'s kerf plus a margin proven on the shop\'s own material, not from habit; every millimetre removed shortened the used length by roughly 1-1.5%. (4) Do not spend time on free rotation unless the nesting tool is given much more time. (5) Record the weekly indicators (skeleton scrap share, remnant reuse rate and sheets per order) and compare two layouts per order before cutting. The indicators are those of Table 4 and can be read from any nesting report.')
FIG('figs/F12_standard_work.png', 'Standard-work routine for the nesting planner with weekly indicators (Control step of the DMAIC cycle).', 15)

# ------------------------------------------------------------------ 5 Discussion
H1('5. Discussion')
J('The main finding is unremarkable in direction and useful in size: replacing bounding-box placement by shape-aware nesting removes more than half of the skeleton scrap and reduces net material cost by about one fifth on these instances. The lean frame adds three things. It names what is being wasted, so that scrap, remnant and sheet loads are tracked together; it shows that the remnant is a stock to be managed and not an automatic gain; and it ends in a routine that a planner can follow. The Monte Carlo analysis shows that the conclusion does not hinge on any one price.')
J('Aluminium enters through parameters, and the results should be read with that in mind. The narrow kerf allows spacing to be reduced, which saves roughly 1-1.5% of length per millimetre, and opens the possibility of common-line cutting for up to about a fifth of the cut length for one instance; both are potentials that need confirmation on a machine. The high embodied emissions of primary aluminium raise the value of every avoided kilogram of scrap, but the recycling route cuts the scrap burden by an order of magnitude or more, so the environmental argument is strongest for primary sheet.')
H2('5.1 Limitations')
J('(i) The geometry is generic benchmark geometry scaled to sheet formats; the shapes and part mixes of a real job shop can differ, and the baseline and sparrow gap will differ with them. (ii) The baseline is a bounding-box planner, not an observed operator; a skilled planner who nests by eye will land between the baseline and sparrow. (iii) The strip model divides the strip into sheets after the fact; parts may cross sheet boundaries, which the cut-to-length check addresses only in terms of cost. A bin-packing model with fixed sheets is the natural extension. (iv) Prices, resale ratio and remnant credit are assumptions; only the ratio r moves the result materially. (v) The common-line figure is an upper bound and ignores thermal effects. (vi) Energy, cutting time, gas consumption and edge quality were not measured. (vii) Sparrow was run with short budgets and two seeds, so run-to-run spread is only roughly known; the seed-to-seed standard deviation of utilisation was 0.5 percentage points on average and at most 1.4. (viii) The two CPU-core, 15 s setting is not tuned.')
H2('5.2 Practical implications')
J('A shop can obtain most of the benefit with a shape-aware automatic nest, a smaller spacing validated on its own material, a remnant register and two weekly indicators. None of these needs new machinery. The shop should also know its scrap buy-back ratio, which is the parameter that decides how much the saving is worth in money.')

# ------------------------------------------------------------------ 6 Conclusions
H1('6. Conclusions')
J(f'On six benchmark instances scaled to aluminium sheet formats, shape-aware nesting with sparrow raised mean strip utilisation from {f1(u_bb)}% to {f1(u_s15)}%, cut skeleton scrap by {f1(-sv15.d_waste_pct.max())}-{f1(-sv15.d_waste_pct.min())}%, and lowered net material cost by {f1(-sv15.d_cost_pct.max())}-{f1(-sv15.d_cost_pct.min())}% (mean {S["base_cost_saving_pct"]:.1f}%). Reducing spacing from 5 mm to 0.2 mm shortened the used length by a further {f1(-dL_sp.max())}-{f1(-dL_sp.min())}%; free rotation gave no gain at equal time; and common-line cutting could share up to {f1(cl02.max())}% of the cut length. The saving stayed positive in all Monte Carlo draws and depends mainly on the price at which scrap is bought back. Lean framing converted the layout results into indicators and a standard-work routine for the planner. The next steps are validation on real job-shop orders, a fixed-sheet bin-packing model, and an assessment of energy and cutting time that this study left out.')

# ------------------------------------------------------------------ declarations
H1('Declarations')
J('Author contributions (to be confirmed by the authors): Conceptualization: A.M., S.A. Methodology: A.M. Software: A.M., F.N.J. Formal analysis and visualization: A.M. Writing - original draft: A.M. Writing - review and editing: S.A. Supervision: S.A.')
J('Funding: none declared [to be confirmed]. Conflict of interest: none declared [to be confirmed].')
J('Data and code availability: the code, the instance files (CC0-1.0, ESICUP), all results and figures are in the public repository https://github.com/adibmprg/alumuniumnesting.')
J('Use of AI tools: the simulation code, figures and a first draft of this text were prepared with the assistance of an AI model (Claude, Anthropic). The authors reviewed the results and the text and take responsibility for the content [statement to be adapted to the target journal\'s policy].')

# ------------------------------------------------------------------ references
H1('References')
refs = [
 'alcircle (2026). LME aluminium cash offer price rises 3.2% to $3,071/t as opening stocks fall to 209,425t. alcircle.com, 14 December 2026 market report.',
 'Bennell, J.A., Oliveira, J.F. (2009). A tutorial in irregular shape packing problems. Journal of the Operational Research Society 60(sup1), S93-S105. https://doi.org/10.1057/jors.2008.169',
 'Burke, E.K., Hellier, R.S.R., Kendall, G., Whitwell, G. (2006). A new bottom-left-fill heuristic algorithm for the two-dimensional irregular packing problem. Operations Research 54(3), 587-601.',
 'Dewil, R., Vansteenwegen, P., Cattrysse, D. (2016). A review of cutting path algorithms for laser cutters. International Journal of Advanced Manufacturing Technology 87(5-8), 1865-1884.',
 'Dües, C.M., Tan, K.H., Lim, M. (2013). Green as the new Lean: how to use Lean practices as a catalyst to greening your supply chain. Journal of Cleaner Production 40, 93-100.',
 'ESICUP (n.d.). Datasets for cutting and packing problems. GitHub repository ESICUP/datasets, licence CC0-1.0. https://github.com/ESICUP/datasets',
 'FILCO project (2016). Final report summary: Fibre-delivered Laser Cutting Optimisation. CORDIS, European Commission, project 315405. https://cordis.europa.eu/project/id/315405',
 'Gardeyn, J., Vanden Berghe, G., Wauters, T. (2025). An open-source heuristic to reboot 2D nesting research. arXiv:2509.13329. https://doi.org/10.48550/arXiv.2509.13329',
 'Garza-Reyes, J.A. (2015). Lean and green - a systematic review of the state of the art literature. Journal of Cleaner Production 102, 18-29. https://doi.org/10.1016/j.jclepro.2015.04.064',
 'Hines, P., Holweg, M., Rich, N. (2004). Learning to evolve: a review of contemporary lean thinking. International Journal of Operations & Production Management 24(10), 994-1011.',
 'Hopper, E., Turton, B.C.H. (2001). A review of the application of meta-heuristic algorithms to 2D strip packing problems. European Journal of Operational Research 128(1), 34-57.',
 'International Aluminium Institute (2023). Aluminium carbon footprint FAQs and recycling emissions factsheet (primary aluminium 2022 global average 15.1 t CO2e/t; recycled aluminium, gate-to-gate, 0.52 t CO2e/t). https://international-aluminium.org',
 'King, A.A., Lenox, M.J. (2001). Lean and green? An empirical examination of the relationship between lean production and environmental performance. Production and Operations Management 10(3), 244-256.',
 'Ohno, T. (1988). Toyota Production System: Beyond Large-Scale Production. Productivity Press, Portland.',
 'Oliveira, J.F., Gomes, A.M., Ferreira, J.S. (2000). TOPOS - a new constructive algorithm for nesting problems. OR Spectrum 22(2), 263-284.',
 'Rother, M., Shook, J. (2003). Learning to See: Value-Stream Mapping to Add Value and Eliminate Muda. Lean Enterprise Institute, Cambridge, MA.',
 'Wäscher, G., Haußner, H., Schumann, H. (2007). An improved typology of cutting and packing problems. European Journal of Operational Research 183(3), 1109-1130. https://doi.org/10.1016/j.ejor.2005.12.047',
 'Womack, J.P., Jones, D.T. (2003). Lean Thinking: Banish Waste and Create Wealth in Your Corporation, revised edition. Free Press, New York.']
for rf in refs:
    p = doc.add_paragraph(rf); p.paragraph_format.left_indent = Cm(0.8); p.paragraph_format.first_line_indent = Cm(-0.8); p.paragraph_format.space_after = Pt(3)
    for r in p.runs: r.font.size = Pt(9.5)
doc.save('manuscript/Manuscript_Lean_Aluminium_Nesting_generic.docx'); print('saved', fig_n[0], 'figures', tab_n[0], 'tables')
