import json, re, numpy as np, pandas as pd
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH as AL
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement, parse_xml
S = json.load(open('results/ord_summary.json')); T1 = pd.read_csv('results/ord_T1.csv').set_index('id'); M = pd.read_csv('results/ord_T2.csv').set_index(['inst', 'method']); PL = pd.read_csv('results/ord_pool.csv').set_index(['batch', 'method']); PB = pd.read_csv('results/ord_published.csv').set_index('product'); df = pd.read_csv('results/ord_runs.csv'); df['rot'] = df.rot.astype(str)
K12 = [k+str(b) for b in (1, 2, 3) for k in 'CTSM']; PN = dict(C='Chair', T='Table', S='Bookshelf', M='Mixed'); B2 = ['C2', 'T2', 'S2', 'M2']
f1 = lambda x: f'{x:.1f}'
def sg(x, n=1): return f'{x:.{n}f}'.replace('-', '−')
def rg(a, n=1): return f'{sg(min(a), n)}–{sg(max(a), n)}' if min(a) >= 0 else f'{sg(min(a), n)} to {sg(max(a), n)}'
cs = {k: [S['cost_S10'][f'{k}{b}'] for b in (1, 2, 3)] for k in 'CTSM'}; sc = {k: [S['scrap_S10'][f'{k}{b}'] for b in (1, 2, 3)] for k in 'CTSM'}; nor = {k: [S['nor'][f'{k}{b}'] for b in (1, 2, 3)] for k in 'CTSM'}
ut = lambda k, m: [M.loc[(f'{k}{b}', m), 'util'] for b in (1, 2, 3)]
sp = df[(df.rot == '90') & (df.method == 'S10') & df.inst.isin(B2)].groupby(['inst', 'sp']).consumed.mean().unstack(); c51 = 100*(1-sp[1.0]/sp[5.0]); rot = df[(df.method == 'S10') & (df.sp == 1) & df.inst.isin(B2)].groupby(['inst', 'rot']).util.mean().unstack(); dr = rot['free']-rot['90']
tr = {k: 100*(M.loc[(k, 'S10'), 'travel']/M.loc[(k, 'BB'), 'travel']-1) for k in K12}; mc = S['mc']; tor = S['tor']; tv = lambda q: next(x for n, x in tor.items() if n.startswith(q))
sb3 = [int(PL.loc[(b, 'BB'), 'sheets_sep']) for b in (1, 2, 3)]; pb3 = [int(PL.loc[(b, 'BB'), 'sheets_pool']) for b in (1, 2, 3)]
print('sep/pool BB', sb3, pb3, 'c51', c51.round(1).to_dict(), 'rot', dr.round(1).to_dict(), 'trav', {k: round(v) for k, v in tr.items()})


import copy, sys
from docx.text.paragraph import Paragraph
from docx.opc.constants import RELATIONSHIP_TYPE as RT
PDF = len(sys.argv) > 1 and sys.argv[1] == 'pdf'          # LibreOffice here cannot draw Word equations: the preview uses typed ones
ALT = {'Fig01_framework': 'Five boxes from Define to Control above a table that maps five lean wastes to nesting counterparts, waste type and indicator.', 'Fig02_parts': 'Outlines of 5 chair, 9 table and 8 bookshelf parts with sizes; chair and table parts are angular or curved, shelf parts mostly rectangular.', 'Fig03_published': 'Four rows of sheet layouts, published left and outline-based right; used lengths are similar and only the chair leaves a large remnant.', 'Fig04_chair': 'Rectangle-based layout fills three sheets with gaps between parts; the outline-based layout interlocks the same parts on two sheets.', 'Fig05_pooled': 'Four sheets: large panels fill sheets 1 and 2, chair and table parts interlock on sheets 3 and 4, and half of sheet 4 remains free.', 'Fig06_utilisation': 'Paired bars: outline-based nesting has higher utilisation and less scrap for chair, table and mixed orders, but not for bookshelves.', 'Fig07_mass_balance': 'Stacked bars: skeleton share falls from 55 to 31% for chairs and 53 to 20% for tables, but stays at 7 to 8% for bookshelves.', 'Fig08_pooling': 'Paired bars for one to three kits: sheets are equal or nearly equal, scrap slightly higher and remnants smaller in mixed batches.', 'Fig09_spacing': 'Four line charts: consumed length is nearly flat from 0.2 to 5 mm; outline-based lines lie below rectangle-based except for bookshelves.', 'Fig10_sensitivity': 'Bars: the scrap resale ratio moves the saving from 10.6 to 23.3%, other factors barely; histogram of savings from about 10 to 24%.', 'Fig11_standard_work': 'Flow chart: order, remnant, nest, compare, cut, then a remnant check; remnants of 250 mm or more return to step 2, others are sold.'}
TITLE = 'A lean manufacturing workflow for reducing material waste in the nesting of laser-cut aluminium furniture'
d = Document('template/PEA_template.docx'); B = list(d.element.body); BODY = d.element.body; SECT = B[115]
tH1, tH2, tEQ, tTC, tFC, tTB = [copy.deepcopy(B[i]) for i in (18, 24, 31, 38, 44, 39)]
DECL = {k: B[i] for k, i in dict(h=53, author=55, fund=56, coi=57, data=58, eth=60, ai=61, refh=70).items()}
W14 = '{http://schemas.microsoft.com/office/word/2010/wordml}'
def put(e):
    for x in e.iter():
        for a in ('paraId', 'textId'): x.attrib.pop(W14+a, None)
    SECT.addprevious(e); return e
def para(style): return Paragraph(put(OxmlElement('w:p')), d._body), style
def newp(style): p = d.add_paragraph(style=style); return p
def fld(p, instr, res, bold=False):
    for t in ('begin', 'instr', 'separate', 'res', 'end'):
        r = p.add_run(); r.bold = True if bold else None
        if t == 'instr': e = OxmlElement('w:instrText'); e.set(qn('xml:space'), 'preserve'); e.text = f' {instr} '; r._r.append(e)
        elif t == 'res': r.text = str(res)
        else: e = OxmlElement('w:fldChar'); e.set(qn('w:fldCharType'), t); r._r.append(e)
bid = [900]
def bm(p, name, f):
    bid[0] += 1; a = OxmlElement('w:bookmarkStart'); a.set(qn('w:id'), str(bid[0])); a.set(qn('w:name'), name); p._p.append(a); f(); z = OxmlElement('w:bookmarkEnd'); z.set(qn('w:id'), str(bid[0])); p._p.append(z)
def order(m):
    q = m.group(1).split('; '); return '('+'; '.join(sorted(q, key=str.lower))+')' if len(q) > 1 and all(re.fullmatch(r"[^\d;]+, \d{4}", x) for x in q) else m.group(0)
def amp(t):                                                 # APA: ampersand inside parenthetical citations
    return re.sub(r'\(([^()]*\d{4}[^()]*)\)', lambda m: '('+re.sub(r' and (?=[A-Z][^;,]*, \d{4})', ' & ', m.group(1))+')', re.sub(r'\(([^()]*\d{4}[^()]*)\)', order, t))
def piece(p, t, size, bold):
    for q in re.split(r'(\^\{.*?\}|_\{.*?\}|\*[^*]+\*)', t):
        if not q: continue
        if q[0] == '*' and len(q) > 2: r = p.add_run(q[1:-1]); r.italic = True
        elif q[:2] in ('^{', '_{'): r = p.add_run(q[2:-1]); setattr(r.font, 'superscript' if q[0] == '^' else 'subscript', True)
        else: r = p.add_run(q)
        if size: r.font.size = Pt(size)
        if bold: r.bold = True
def runs(p, t, size=None, bold=False, link=True):
    t = amp(t); pos = 0; REF = {'F': 'pea_fig_', 'T': 'pea_tab_', 'E': 'pea_eq_'}
    if link:
        for m in re.finditer(r'(Figures?|Tables?|Equation) (\(?)(\d+)(\)?)(?: and (\d+))?', t):
            piece(p, t[pos:m.start()]+m.group(1)+' '+m.group(2), size, bold); k = REF[m.group(1)[0]]; fld(p, f'REF {k}{m.group(3)} \\h', m.group(3)); piece(p, m.group(4) or '', size, bold)
            if m.group(5): piece(p, ' and ', size, bold); fld(p, f'REF {k}{m.group(5)} \\h', m.group(5))
            pos = m.end()
    piece(p, t[pos:], size, bold); return p
first = [True]
def P(t, **k):
    p = newp('PEA Body First' if first[0] else 'PEA Body Text'); first[0] = False; return runs(p, t)
def PX(t): return runs(newp('PEA Equation Explanation'), t)
def BUL(t): return runs(newp('PEA Bullet'), t)
def setp(e, t):
    p = Paragraph(put(e), d._body); r = [x for x in p.runs]; r[0].text = t; [x._r.getparent().remove(x._r) for x in r[1:]]
    for x in e.iter(qn('w:lastRenderedPageBreak')): x.getparent().remove(x); break
def H1(t): setp(copy.deepcopy(tH1), t); first[0] = True
def H2(t): setp(copy.deepcopy(tH2), t); first[0] = True
fn, tn, en = [0], [0], [0]
def cap(style, lab, name, n, t):
    p = newp(style); r = p.add_run(lab+' '); r.style = 'PEA Label'; bm(p, f'{name}{n}', lambda: fld(p, f'SEQ {lab} \\* ARABIC', n, True)); runs(p, '. '+t, link=False); return p
def FIG(f, t, w=None):
    fn[0] += 1; p = newp('PEA Figure'); p.paragraph_format.first_line_indent = Cm(0); p.paragraph_format.left_indent = Cm(0); s_ = p.add_run().add_picture(f'figs/{f}.png', width=Cm(16 if f == 'Fig04_chair' else 16.9)); dp = s_._inline.docPr; dp.set('descr', ALT[f]); dp.set('name', f'Figure {fn[0]}'); c = s_._inline.graphic.graphicData.pic.nvPicPr.cNvPr; c.set('descr', ALT[f])
    cap('PEA Figure Caption', 'Figure', 'pea_fig_', fn[0], t)
def TAB(t, hd, rows, wd, note=None, last=False, left=1):
    tn[0] += 1; cap('PEA Table Caption', 'Table', 'pea_tab_', tn[0], t).paragraph_format.space_before = Pt(6)
    tot = 9638; W_ = [round(x*tot/sum(wd)) for x in wd]; W_[-1] += tot-sum(W_); T = copy.deepcopy(tTB); put(T); g = T.find(qn('w:tblGrid')); trs = T.findall(qn('w:tr')); hr, dr = copy.deepcopy(trs[0]), copy.deepcopy(trs[1]); [T.remove(x) for x in trs]
    for x in list(g): g.remove(x)
    for x in W_: c = OxmlElement('w:gridCol'); c.set(qn('w:w'), str(x)); g.append(c)
    many = len(hd) > 9; sz = 8.5 if many else 9
    if len(hd) > 6:
        m = T.tblPr.find(qn('w:tblCellMar'))
        for sd_ in ('left', 'right'): m.find(qn('w:'+sd_)).set(qn('w:w'), '30')
        if many:
            for sd_ in ('top', 'bottom'): m.find(qn('w:'+sd_)).set(qn('w:w'), '30')
    for i, r in enumerate([hd]+rows):
        src = hr if i == 0 else dr; tr_ = copy.deepcopy(src); cs_ = tr_.findall(qn('w:tc')); txt_, num_ = copy.deepcopy(cs_[0]), copy.deepcopy(cs_[1]); [tr_.remove(x) for x in cs_]; T.append(tr_)
        for j, q in enumerate(r):
            c = copy.deepcopy(txt_ if j < left else num_); tr_.append(c); c.tcPr.find(qn('w:tcW')).set(qn('w:w'), str(W_[j])); pe = c.find(qn('w:p')); p = Paragraph(pe, d._body); [x._r.getparent().remove(x._r) for x in p.runs]; runs(p, str(q), size=sz, bold=i == 0, link=False)
            if i == 0 and j < left: p.alignment = AL.LEFT
            if i < len(rows): p.paragraph_format.keep_with_next = True
    for x in T.iter():
        for a in ('paraId', 'textId'): x.attrib.pop(W14+a, None)
    if not note: newp('PEA Spacer').paragraph_format.space_after = Pt(6); return
    p = newp('PEA Table Note'); p.paragraph_format.space_after = Pt(6); r = p.add_run('Note. '); r.style = 'PEA Label'; runs(p, note, link=False)
mr = lambda t: f'<m:r><m:t xml:space="preserve">{t}</m:t></m:r>'; sb = lambda a, b_: f'<m:sSub><m:e>{mr(a)}</m:e><m:sub><m:r><m:rPr><m:sty m:val="p"/></m:rPr><m:t>{b_}</m:t></m:r></m:sub></m:sSub>'; fr = lambda a, b_: f'<m:f><m:num>{a}</m:num><m:den>{b_}</m:den></m:f>'
def EQ(om, plain):
    en[0] += 1; T = put(copy.deepcopy(tEQ)); M_ = '{http://schemas.openxmlformats.org/officeDocument/2006/math}'; o = next(T.iter(M_+'oMath'))
    new = parse_xml(f'<m:oMath xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">{om}</m:oMath>')
    if PDF: b0 = OxmlElement('w:bidiVisual'); b0.set(qn('w:val'), '0'); T.tblPr.insert(0, b0); mp = o.getparent(); pe = mp.getparent(); pe.remove(mp); p = Paragraph(pe, d._body); p.alignment = AL.CENTER; piece(p, plain, None, False)
    else: o.getparent().replace(o, new)
    b_ = next(T.iter(qn('w:bookmarkStart'))); b_.set(qn('w:name'), f'pea_eq_{en[0]}'); b_.set(qn('w:id'), str(700+en[0])); next(T.iter(qn('w:bookmarkEnd'))).set(qn('w:id'), str(700+en[0]))
    rs = list(T.iter(qn('w:t'))); [x for x in rs if x.text == '1'][0].text = str(en[0]); newp('PEA Spacer')
def sdt(e, tag, val):
    for s_ in e.iter(qn('w:sdt')):
        if s_.find(qn('w:sdtPr')).find(qn('w:tag')).get(qn('w:val')) == tag:
            c = s_.find(qn('w:sdtContent')); rs = c.findall(qn('w:r'))
            for x in list(c):
                if x is not rs[0]: c.remove(x)
            for x in rs[0].findall(qn('w:t'))[1:]: rs[0].remove(x)
            rs[0].find(qn('w:t')).text = val; return
    raise KeyError(tag)
for i in list(range(16, 115)): BODY.remove(B[i])
def FRONT(ab):
    print('abstract words', len(ab.split())); sdt(B[2], 'ARTICLE_TYPE', 'Original scientific article'); sdt(B[3], 'ARTICLE_TITLE', TITLE)
    a = B[4]
    for k, v in (('AUTHOR_1', 'Sapta Asmal'), ('AUTHOR_2', 'Adib Mapparaga'), ('AUTHOR_3', 'Fathinah Nur Jannah')): sdt(a, k, v)
    for r in list(a.findall(qn('w:r'))):                    # ORCID icons are removed until the verified iDs are supplied
        st = r.find(qn('w:rPr')); st = st.find(qn('w:rStyle')) if st is not None else None; st = st.get(qn('w:val')) if st is not None else ''
        if 'ORCID' in st: a.remove(r); continue
        t = r.find(qn('w:t'))
        if st == 'PEASuperscript': t.text = {'1': '1,*', '2': '1', '3': '2', ',*': ''}[t.text]
        if t.text == '': a.remove(r)
    AF = 'Faculty of Engineering, Hasanuddin University, Gowa 92171, Indonesia'
    for e, n, v in ((B[5], '1', f'Department of Industrial Engineering, {AF}; saptaasmal@unhas.ac.id (S.A.); adibmapparaga@gmail.com (A.M.)'), (B[6], '2', f'Department of Informatics Engineering, {AF}; nurjannahfathinah@gmail.com (F.N.J.)')):
        for x in list(e)[1:]: e.remove(x)
        p = Paragraph(e, d._body); r = p.add_run(n); r.style = 'PEA Superscript'; p.add_run(' '+v)
    BODY.remove(B[7]); sdt(B[8], 'CORRESPONDENCE', 'saptaasmal@unhas.ac.id'); sdt(B[14], 'KEYWORDS', 'lean manufacturing; waste reduction; sheet nesting; laser cutting; aluminium furniture; standard work')
    p = Paragraph(B[13], d._body); p.runs[0].text = ab; [x._r.getparent().remove(x._r) for x in p.runs[1:]]
    for t in B[15].iter(qn('w:t')):
        if t.text == 'xx': t.text = '26'
ab = (f"Lean manufacturing regards material that leaves the process without reaching the customer as waste, yet the nesting decision that generates most of this waste in sheet cutting is seldom analysed in lean terms. This study develops a lean workflow for nesting laser-cut aluminium furniture. It follows the Define–Measure–Analyse–Improve–Control cycle and separates obvious waste (skeleton scrap) from buffer waste (reusable remnants). "
 f"Openly licensed cutting files of a chair, a table and a bookshelf were nested on 1220 × 2440 mm sheets in batches of one to three kits. A rectangle-based packer, the published layouts of the designers and an outline-based heuristic were compared in 132 verified layouts. "
 f"Relative to rectangle-based nesting, outline-based nesting reduced net material cost by {rg(cs['C'],0)}% for chairs and {rg(cs['T'],0)}% for tables, but by at most {max(cs['S']):.1f}% for bookshelves, whose parts are nearly rectangular. At equal spacing it used about as many sheets as the published layouts. "
 f"Mixing the products in one batch saved sheets under rectangle-based nesting and made almost no difference under outline-based nesting, so mixed-model release carried no material penalty. The six-step workflow was evaluated computationally, not in a shop; part geometry stems from board furniture, and prices are assumptions.")
FRONT(ab)

H1('Introduction')
P('Lean manufacturing originated in the Toyota Production System, in which the elimination of waste was formulated as the central route to lower cost (Ohno, 1988). The concept was subsequently generalised into a set of principles that begin with value as defined by the customer and end with the continuous pursuit of perfection (Womack and Jones, 2003). Historical and bibliometric studies document how the approach spread from automotive assembly to other sectors and developed from a collection of shop-floor tools into a management system (Hines et al., 2004; Holweg, 2007; Samuel et al., 2015). Its operational meaning has been clarified by measurement work: Shah and Ward (2003) grouped lean practices into mutually supporting bundles, and Shah and Ward (2007) reduced the construct to ten underlying components.')
P('The empirical record is broadly favourable but conditional. Belekoukias et al. (2014) related five lean methods to the operational performance of 140 manufacturing organisations and found that the methods do not contribute equally. Bortolotti et al. (2015) associated successful implementation with organisational culture and soft practices rather than with technical tools alone. In a review of 209 papers, Bhamu and Sangwan (2014) observed a wide variety of definitions and the absence of a standard implementation framework. These findings suggest that lean principles have to be translated into the decisions of a specific process before they can guide improvement.')
P('This translation is least developed where lean is arguably most needed. Small and medium-sized enterprises (SMEs) operate with limited staff and capital, and reviews of lean in SMEs discuss the extent of adoption, its impact and the factors that enable or inhibit it (Hu et al., 2015; Alkhoraif et al., 2019). For Indonesia, Meilani and Ab Samat (2024) noted that studies on the state of lean implementation in SMEs are scarce. Existing work on furniture production, in Indonesia and elsewhere, relies mainly on value stream mapping and concentrates on lead time, activity classification and workload balance (Suhardi et al., 2019; Güner Gören, 2017). Material yield, although it determines a large part of product cost in sheet-based production, is rarely the object of analysis.')
P('The neglect is consequential for aluminium. Around half of the liquid aluminium produced each year does not reach a final product (Cullen and Allwood, 2013), and process scrap accounts for a large share of the loss (Milford et al., 2011). Primary aluminium carries an average footprint of 15.1 t CO_{2}e per tonne, against 0.52 t CO_{2}e per tonne for the remelting step of recycling (International Aluminium Institute, 2023). Improving yield is therefore a central element of material efficiency (Allwood et al., 2011). In sheet cutting, yield is decided by nesting, that is, by the arrangement of parts on the sheet. Flint et al. (2019) showed for automotive blanking that flexible nesting of parts from grouped orders could save material on an industrial scale, and Sapundzhi et al. (2026) reported an industrial laser-cutting case in which automatic nesting raised the number of parts per sheet from 44 to 76.')
P('Nesting itself has been studied extensively as a geometric optimisation problem (Bennell and Oliveira, 2009; Leao et al., 2020; Guo et al., 2022). That literature evaluates layouts by utilisation. From a lean perspective, utilisation is an incomplete measure, because it does not distinguish material that is irrevocably lost from material that is merely set aside. Thürer et al. (2017) proposed precisely this distinction at a general level: *obvious waste* can be reduced without creating another form of waste, whereas *buffer waste* cannot. In nesting, the skeleton corresponds to the former and the reusable remnant to the latter. To the authors’ knowledge, the distinction has not been applied to nesting.')
P('Lean theory also raises a question that the nesting literature does not address. Levelled, mixed-model production is a cornerstone of lean flow (Ohno, 1988; Boutbagha and El Abbadi, 2024), but its extension to low-volume, high-mix production requires adapted procedures (Bohnen et al., 2013). In a cutting shop, releasing products in mixed batches changes the set of parts available for each sheet. Whether levelling assists or impairs material yield is thus an empirical question.')
H2('1.1. The concept of waste in lean manufacturing')
P('Ohno (1988) distinguished seven categories of waste: over-production, waiting, transport, over-processing, inventory, motion and defects. Unused human talent was added later as an eighth. The categories are descriptive and overlap in practice; Thürer et al. (2017) identified four different waste concepts in the literature and argued that the ability to define waste precedes the ability to remove it. Their division into obvious and buffer waste is adopted here because it states explicitly that some waste protects the system against variability and can be removed only at the price of another waste.')
H2('1.2. Lean tools for analysis and control')
P('Value stream mapping represents material and information flows and separates value-adding from non-value-adding activities (Rother and Shook, 2003). Abdulmalek and Rajgopal (2007) combined it with simulation in order to assess lean measures before implementation, a logic that the present study shares. Extensions add environmental and social metrics (Faulkner and Badurdeen, 2014; Brown et al., 2014). The Define–Measure–Analyse–Improve–Control (DMAIC) cycle supplies a structured procedure for well-defined improvement problems (de Mast and Lokkerbol, 2012) and has been used to systematise sustainable value stream mapping (Jamil et al., 2020). Standard work documents the best known method and constitutes the baseline for further improvement (Bragança and Costa, 2015).')
H2('1.3. Lean in high-mix, low-volume production')
P('Job shops differ from the repetitive environments in which lean emerged. Reviews of high-mix, low-volume manufacturing identify production planning as the central research theme (Gan et al., 2023). Bokhorst and Slomp (2010) described lean production control at a high-variety parts manufacturer, and Bertolini et al. (2017) proposed a mapping tool for make-to-order job shops because conventional tools presuppose stable flows. Bohnen et al. (2013) levelled low-volume, high-mix production by grouping products into families. None of these studies considers the effect of the release policy on material yield.')
H2('1.4. Lean and environmental performance')
P('King and Lenox (2001) found lean production to be complementary to waste and pollution reduction. Dües et al. (2013) described lean practices as a catalyst for green practices, and later reviews confirmed the synergy while pointing to a lack of integrated evidence (Garza-Reyes, 2015; Abualfaraa et al., 2020). Garza-Reyes et al. (2018) showed that the effect depends on the method: just-in-time and total productive maintenance were most strongly related to environmental performance, whereas continuous improvement affected mainly material use and pollutant release.')
H2('1.5. Nesting and usable leftovers')
P('Nesting problems belong to the class of cutting and packing problems systematised by Wäscher et al. (2007). Solution approaches range from constructive heuristics (Oliveira et al., 2000; Burke et al., 2006) and metaheuristics (Hopper and Turton, 2001) to mathematical models (Leao et al., 2020). Sparrow is a recent open-source heuristic for the irregular strip-packing problem (Gardeyn et al., 2025). The subsequent sequencing of the cuts constitutes a separate problem (Dewil et al., 2016). A related stream treats leftovers that return to stock (Cherri et al., 2014; Nascimento et al., 2022; Senergues et al., 2026). It optimises leftovers but does not interpret them as inventory in the lean sense. Table 1 summarises the position of this study.')
TAB('Position of the study relative to selected streams of literature.', ['Stream', 'Representative studies', 'Main performance measure', 'Aspect not covered'],
  [['Lean in SMEs and furniture', 'Hu et al. (2015); Suhardi et al. (2019); Meilani and Ab Samat (2024)', 'Lead time, activity classes', 'Material yield of cutting'],
   ['Lean in high-mix production', 'Bokhorst and Slomp (2010); Bohnen et al. (2013); Bertolini et al. (2017)', 'Flow, work in process', 'Effect of release policy on yield'],
   ['Lean and green', 'Garza-Reyes (2015); Garza-Reyes et al. (2018)', 'Survey-based performance', 'Decision-level mechanism'],
   ['Irregular nesting', 'Leao et al. (2020); Guo et al. (2022); Gardeyn et al. (2025)', 'Utilisation, strip length', 'Type of waste, cost, batch mix'],
   ['Usable leftovers', 'Cherri et al. (2014); Senergues et al. (2026)', 'Trim loss, leftover length', 'Leftover as lean inventory'],
   ['This study', '–', 'Obvious and buffer waste, sheets, net cost', '–']], [3.2, 5.4, 3.8, 3.6], left=4)

H2('1.6. Objective and contribution')
P('This study addresses these gaps by developing a lean workflow for the nesting of laser-cut aluminium furniture and evaluating its decision rules computationally. Four research questions are posed:', after=2)
for q in ('*RQ1.* How much obvious and buffer waste do rectangle-based, published and outline-based layouts generate?', '*RQ2.* Under which conditions does a reduction of waste translate into lower net material cost?', '*RQ3.* Does the release of products in mixed batches affect material waste?', '*RQ4.* How can the findings be integrated into a lean workflow for the nesting planner?'): BUL(q)
P('The contribution is threefold. First, the study operationalises the distinction between obvious and buffer waste for sheet nesting. Second, it provides evidence on the interaction between nesting method and mixed-model release. Third, it integrates the findings into a six-step workflow, documented as standard work with indicators for control. All data and code are openly available.')

H1('Materials and Methods')
H2('2.1. Development of the lean workflow')
P('The workflow was developed along the DMAIC cycle (Figure 1). In the Define phase, material waste is delimited as the improvement object. The Measure phase quantifies two reference conditions. The Analyse phase decomposes the waste and examines batch composition, spacing and rotation. The Improve phase evaluates outline-based nesting and mixed batches, and the Control phase translates the findings into the workflow presented in Section 4.2. Five of the eight lean wastes have a counterpart in nesting. Each is assigned to the obvious or the buffer type and measured by one indicator.')
FIG('Fig01_framework', 'Development framework of the lean workflow: DMAIC phases (top) and assignment of lean wastes to nesting indicators and waste types (bottom).')
H2('2.2. Product data')
P('Part geometry was not drawn for this study but taken from an existing repository. The Opendesk collection contains cutting files of furniture designs; the subset mirrored on GitHub under free licences (Opendesk, 2017) was used. Three products of a type common in Indonesian households were selected: a chair (Slim Chair v3.0.0, J. Pacheco), a table (Hot Desk v1.1.1, D. Steiner) and a bookshelf (Fin Bookshelf v3.1.1, Fin range). All three are licensed under Creative Commons Attribution 4.0. The closed contours on the layers for through cuts were extracted at full scale; pockets and blind holes were disregarded. Figure 2 shows the resulting 22 part types.')
P('The products also differ in shape, which is useful for the analysis. The ratio of outline area to the area of the enclosing rectangles is 0.41 for the chair, 0.50 for the table and 0.99 for the bookshelf. The designs are intended for boards of 12 and 18 mm. They serve here as realistic part geometry; their joints would have to be redesigned for 2 mm aluminium sheet.')
FIG('Fig02_parts', 'Part types extracted from the published cutting files, each drawn to its own scale. Source: Opendesk (2017), CC BY 4.0; contours extracted by the authors.', 13.2)
P('One *kit* comprises four chairs, one table and one bookshelf. Batches of one, two and three kits were formed. Each batch was nested in two ways: separately for each product and as a mixed batch containing all parts. This results in twelve orders (Table 2).')
TAB('Orders per batch size (2 mm sheet, density 2.70 g/cm^{3}).', ['Order', 'Part types', 'Parts, batch 1 / 2 / 3', 'Outline area, batch 1 (m^{2})', 'Net mass, batch 1 (kg)', 'Outline / rectangle area'],
  [[PN[k], int(T1.types[k+'1']), ' / '.join(str(int(T1.pieces[f'{k}{b}'])) for b in (1, 2, 3)), f"{T1.out_m2[k+'1']:.2f}", f1(T1.net_kg[k+'1']), f"{T1.rect[k+'1']:.2f}"] for k in 'CTSM'], [2.4, 2.0, 3.6, 3.0, 2.7, 2.4])
H2('2.3. Nesting methods')
P('*Rectangle-based nesting* represents the simplest rule available to a planner. Each part is replaced by its minimum-area enclosing rectangle, and the rectangles are packed with the MaxRects and skyline heuristics of the library rectpack. For each order, 84 combinations of placement heuristic, sorting rule and orientation were evaluated and the shortest layout was retained.')
P('*Published layouts* are the arrangements contained in the cutting files. They were prepared by the designers for the same sheet format and thus represent the result of human nesting. The files hold two chairs, one table and one bookshelf.')
P('*Outline-based nesting* uses the sparrow heuristic (Gardeyn et al., 2025) through the package spyrrow 0.10.0. The parts are nested on a strip of sheet width; parts lying completely within the first sheet length are fixed, the sheet is replenished with remaining parts and nested again, and the procedure is repeated until all parts are placed. Each solve was limited to 10 s on one processor core. A limit of 2 s and free rotation were examined as variants; otherwise rotation was restricted to 90° steps.')
P('All layouts use 1220 × 2440 mm sheets with an edge margin of 5 mm, and no part extends beyond a sheet. The standard spacing between parts was 1 mm. For batches of two kits, spacings of 0.2, 2, 3 and 5 mm were also tested. In the comparison with the published layouts, the smallest spacing found in each file was applied (20.0, 11.9 and 19.7 mm). Sparrow runs were repeated with three random seeds, or two in the spacing test. Each of the 132 layouts was verified independently for containment, overlap, spacing (tolerance 0.01 mm) and completeness.')
H2('2.4. Waste accounting and net material cost')
P('On each sheet the parts occupy a used length. The remaining length constitutes a reusable remnant if it measures at least 250 mm; otherwise it is counted as scrap. With outline area *A*, sheet width *W* and consumed length *L*_{c}, defined as total sheet length less reusable remnants, layout utilisation is given by Equation (1):')
EQ(mr('U = ')+fr(mr('A'), mr('W ')+sb('L', 'c')), '*U* = *A* / (*W* · *L*_{c})')
P('The purchased mass is divided into net parts, obvious waste (skeleton and internal cut-outs) and buffer waste (reusable remnant). Net material cost follows from Equation (2):')
EQ(mr('C = p ')+sb('m', 'purchased')+mr(' − r p ')+sb('m', 'obvious')+mr(' − ν p ')+sb('m', 'buffer'), '*C* = *p* · *m*_{purchased} − *r* · *p* · *m*_{obvious} − *ν* · *p* · *m*_{buffer}')
PX('where *C* is the net material cost, the *m* terms are the masses of the three fractions, *p* denotes the sheet price, *r* the scrap resale ratio and *ν* the proportion of the sheet price credited to a remnant. The base values *p* = 4.5 USD/kg, *r* = 0.60 and *ν* = 0.85 are assumptions. For orientation, primary aluminium was quoted at about 3,071 USD/t on the London Metal Exchange in mid-December 2026 (alcircle, 2026). Relative savings are independent of *p*. The influence of *r*, *ν* and the remnant threshold was examined individually and in a Monte Carlo analysis with 5000 draws from uniform distributions (*p* 3.5–6.0 USD/kg, *r* 0.3–0.8, *ν* 0.5–1.0, threshold 100–600 mm). Rapid travel was approximated by a nearest-neighbour tour improved by 2-opt; it is an indicator and not a time estimate.')

H1('Results')
H2('3.1. Reference condition: published layouts')
P(f"Figure 3 and Table 3 compare the published layouts with outline-based nesting at the same spacing. For the chair, sparrow shortened the consumed length by {100*(1-PB.S10['C']/PB['pub']['C']):.1f}%. For the table, the designer had placed all parts on one sheet; sparrow achieved the same in two of three runs and required a second sheet in the third. For the bookshelf both needed two sheets, with sparrow leaving a longer remnant. The heuristic thus performed at the level of careful manual nesting and did not clearly surpass it. Rectangle-based nesting was markedly inferior for chair and table and superior for the bookshelf.")
FIG('Fig03_published', 'Published layouts and outline-based layouts of the same parts at the same minimum spacing (median run). Published layouts: Opendesk (2017), CC BY 4.0, redrawn.', 14.2)
TAB('Consumed length and utilisation at the spacing of the published files.', ['Product', 'Spacing (mm)', 'Published (mm)', 'Rectangle-based (mm)', 'Sparrow (mm)', 'Util. published (%)', 'Util. rectangle (%)', 'Util. sparrow (%)'],
  [[{'C': 'Two chairs', 'T': 'One table', 'S': 'One bookshelf'}[k], f1(PB.spacing[k]), f"{PB['pub'][k]:.0f}", f"{PB.BB[k]:.0f}", f"{PB.S10[k]:.0f}", f1(PB.pub_util[k]), f1(PB.BB_util[k]), f1(PB.S10_util[k])] for k in 'CTS'], [2.6, 1.7, 1.9, 2.2, 1.8, 1.9, 1.9, 1.9], 'Sparrow: mean of three seeds. Sparrow also observes the spacing at the sheet edge, which makes the comparison slightly conservative.')
H2('3.2. Obvious and buffer waste (RQ1)')
P(f"At 1 mm spacing, outline-based nesting raised utilisation from {rg(ut('C','BB'),0)}% to {rg(ut('C','S10'),0)}% for chairs and from {rg(ut('T','BB'),0)}% to {rg(ut('T','S10'),0)}% for tables. Figure 4 contrasts both methods for the chair order, Figure 5 shows an outline-based layout of a mixed kit, and Figure 6 summarises all orders. For bookshelves both methods lay between {min(ut('S','BB')+ut('S','S10')):.0f}% and {max(ut('S','BB')+ut('S','S10')):.0f}%. Scrap decreased by {rg(sc['C'],0)}% for chairs, {rg(sc['T'],0)}% for tables and {rg(sc['M'],0)}% for mixed batches, whereas the change for bookshelves ranged from an increase of {-min(sc['S']):.0f}% to a decrease of {max(sc['S']):.0f}%. The potential is accordingly a property of the parts. Where parts resemble their enclosing rectangles, there is little obvious waste to remove.")
FIG('Fig04_chair', 'Layouts of eight chairs (batch of two kits) at 1 mm spacing: (a) rectangle-based; (b) outline-based, median of three runs.', 15)
FIG('Fig05_pooled', 'Outline-based layout of one mixed kit (four chairs, one table, one bookshelf) on four sheets.', 15)
FIG('Fig06_utilisation', 'Results by product and batch size at 1 mm spacing: (a) layout utilisation; (b) scrap per kit. Outline-based: mean of three seeds with standard deviation.')
P(f"Figure 7 decomposes the purchased mass for batches of two kits. Under rectangle-based nesting, skeleton scrap accounted for more than half of the aluminium purchased for chairs and tables. Outline-based nesting reduced this share to 31% and 20%, and at the same time halved the purchase for tables. Buffer waste did not decline uniformly: its share rose for chairs and fell for tables. Rapid travel changed by {sg(min(tr.values()),0)}% to +{max(tr.values()):.0f}%.")
FIG('Fig07_mass_balance', 'Composition of the purchased aluminium for batches of two kits. Purchased mass per order in parentheses; shares below 4% are not labelled.')
H2('3.3. Net material cost (RQ2)')
rows = []
for k in 'CTSM':
    for b in (1, 2, 3):
        a, z = M.loc[(f'{k}{b}', 'BB')], M.loc[(f'{k}{b}', 'S10')]; rows.append([PN[k] if b == 1 else '', b, f'{a.sheets:.0f}', f1(z.sheets) if abs(z.sheets-round(z.sheets)) > .05 else f'{z.sheets:.0f}', f1(a.util), f1(z.util), f1(a.scrap), f1(z.scrap), f1(a['rem']), f1(z['rem']), f'{a.cost:.0f}', f'{z.cost:.0f}', sg(-S['cost_S10'][f'{k}{b}'])])
P(f"Net material cost decreased by {rg(cs['C'])}% for chairs, {rg(cs['T'])}% for tables and {rg(cs['M'])}% for mixed batches; for bookshelves the change was between −{max(cs['S']):.1f}% and +{-min(cs['S']):.1f}% (Table 4). The magnitude follows the number of sheets. Every order with a substantial saving required at least one sheet less. If remnants had no value beyond scrap (*ν* = *r*), the saving in orders with an unchanged number of sheets would be exactly zero, since the same mass is purchased and the entire residue earns the same price. This applied to bookshelves in batches of one and two kits. A longer remnant therefore constitutes a potential, not a realised, saving.")
TAB('Rectangle-based (R) and outline-based (O) nesting at 1 mm spacing.', ['Order', 'Batch', 'Sheets R', 'Sheets O', 'Util. R (%)', 'Util. O (%)', 'Scrap R (kg)', 'Scrap O (kg)', 'Rem. R (kg)', 'Rem. O (kg)', 'Cost R (USD)', 'Cost O (USD)', 'Cost change (%)'], rows, [1.9, 1.0, 1.15, 1.15, 1.1, 1.1, 1.15, 1.15, 1.15, 1.15, 1.2, 1.2, 1.4], 'O: sparrow, 10 s per solve, mean of three seeds. Scrap = skeleton and internal cut-outs (obvious waste); Rem. = reusable remnant (buffer waste).')
i1 = lambda m: M.loc[('M1', m), 'scrap']
P(f"For one mixed kit, the scrap embodies {i1('BB')*15.1:.0f} kg CO_{{2}}e under rectangle-based and {i1('S10')*15.1:.0f} kg CO_{{2}}e under outline-based nesting if primary metal is assumed, and {i1('BB')*.52:.0f} and {i1('S10')*.52:.0f} kg CO_{{2}}e with the factor for recycling. These values describe the content of the scrap and should not be read as avoided emissions, because the scrap is recycled.")
H2('3.4. Mixed-batch release (RQ3)')
P(f"Under rectangle-based nesting, mixing the three products reduced the number of sheets from {sb3[0]} to {pb3[0]}, from {sb3[1]} to {pb3[1]} and from {sb3[2]} to {pb3[2]} for batches of one, two and three kits. Small parts filled the space beside large ones. Under outline-based nesting this advantage disappeared (Figure 8): 4, 8 and 11 sheets were needed for mixed batches, against 4, 8 and {PL.loc[(3,'S10'),'sheets_sep']:.1f} for separate nesting, and scrap was {100*(PL.loc[(1,'S10'),'scrap_pool']/PL.loc[(1,'S10'),'scrap_sep']-1):.0f}–{100*(PL.loc[(2,'S10'),'scrap_pool']/PL.loc[(2,'S10'),'scrap_sep']-1):.0f}% higher in mixed batches. Mixing and outline-based nesting thus act as substitutes, since both exploit the same unused space. The slightly higher scrap may partly reflect the fixed search time, which is distributed over more parts.")
FIG('Fig08_pooling', 'Outline-based nesting per product and as a mixed batch: (a) sheets bought; (b) scrap; (c) reusable remnant.')
H2('3.5. Spacing, rotation and search time')
P(f"Reducing the spacing from 5 to 1 mm shortened the consumed length of outline-based layouts by {rg(c51)}% (Figure 9). The differences between 0.2 and 3 mm were small and not monotonic, which indicates that they lie within the scatter of the heuristic. Free rotation changed utilisation by {sg(dr.min())} to +{dr.max():.1f} percentage points at equal search time. Extending the search from 2 to 10 s raised mean utilisation for batches of two kits from {S['util2']['S2']:.1f}% to {S['util2']['S10']:.1f}%, compared with {S['util2']['BB']:.1f}% for rectangle-based nesting.")
FIG('Fig09_spacing', 'Consumed sheet length as a function of minimum spacing (batches of two kits).')
H2('3.6. Sensitivity analysis')
P(f"Averaged over the twelve orders, the cost saving relative to rectangle-based nesting was {S['base']:.1f}%. It ranged from {min(tv('Scrap')):.1f}% to {max(tv('Scrap')):.1f}% over the range of the scrap resale ratio and was hardly affected by the remnant credit or the remnant threshold (Figure 10). In the Monte Carlo analysis the median was {mc['med']:.1f}%, with a 5th–95th percentile range of {mc['p5']:.1f}–{mc['p95']:.1f}%. The mean conceals the contrast between products reported in Table 4 and should not be transferred to other product mixes.")
FIG('Fig10_sensitivity', 'Sensitivity of the mean cost saving of outline-based relative to rectangle-based nesting: (a) one parameter at a time, dashed line = base case; (b) Monte Carlo analysis with the 5th, 50th and 95th percentiles.')

H1('Discussion')
H2('4.1. Implications for lean theory')
P('The results support the distinction between obvious and buffer waste (Thürer et al., 2017) and give it a quantitative form for sheet cutting. The skeleton behaves as obvious waste: it was reduced without any compensating disadvantage. The remnant behaves as buffer waste. A better layout converts skeleton into remnant, and the benefit is realised only when a sheet is saved or the remnant is consumed by a later order. Utilisation, the customary measure of the nesting literature, combines the two effects and may therefore overstate the economic gain.')
P('The second implication concerns levelling. Mixed-model release is usually justified by flow and responsiveness, and a planner may fear that it impairs material yield. In the present data it did not. With rectangle-based nesting it reduced the number of sheets, and with outline-based nesting it was neutral in sheets and slightly unfavourable in scrap. Levelling and material efficiency are hence compatible in this setting, which complements work on levelling in high-mix production (Bohnen et al., 2013; Boutbagha and El Abbadi, 2024). The finding is limited to parts of the same alloy and thickness, because only these can share a sheet. Flint et al. (2019) used a comparable grouping by material properties.')
P('Third, the comparison with the published layouts qualifies claims about automation. The heuristic matched the designers’ layouts but did not clearly exceed them. The value of algorithmic nesting for a shop with skilled planners may consequently lie in speed and repeatability rather than in yield, a view that accords with the lean emphasis on standardisation.')
H2('4.2. The proposed lean nesting workflow (RQ4)')
P(f'The findings are integrated into a six-step workflow (Figure 11), in which remnants circulate as a controlled buffer. Release products of the same alloy and thickness in mixed batches, since no additional sheets were required. Consult the remnant register before a new sheet is opened. Nest by outline wherever parts deviate from rectangles; for rectangular parts the simple method suffices. Set the spacing to the kerf plus a tested margin; fibre lasers permit narrow kerfs (FILCO project, 2016), but spacings below 3 mm yielded little additional material here. Compare at least two layouts, first by sheets and then by scrap, because the heuristic was occasionally inferior to the simple method. Register every remnant above the threshold and sell the remainder. Three indicators support visual control: scrap share, remnant reuse rate and sheets per order.')
FIG('Fig11_standard_work', 'Proposed lean nesting workflow, documented as standard work for the planner, with indicators for visual control.')
P('For SMEs, the workflow is modest in its requirements. It presupposes nesting software, a list of remnants and a weekly review, but no new machinery. This is consistent with the attention that reviews of lean in SMEs give to enabling and inhibiting factors (Hu et al., 2015; Alkhoraif et al., 2019).')
H2('4.3. Limitations')
P('Several limitations apply. The workflow has not been implemented in a shop; its nesting, batching and spacing rules were evaluated computationally, whereas the remnant register and the indicators are proposals. The part geometry originates from board furniture and was used without adapting joints or stiffness to thin sheet. Three products cannot represent the variety of a job shop, and their selection as typical of Indonesian households rests on the authors’ judgement. Rectangle-based nesting is a simple reference; the published layouts show that experienced planners perform better, so the reported savings are not savings relative to current practice. Prices and credits are assumptions. The sheet-by-sheet procedure is heuristic and does not guarantee a minimum number of sheets. The benefit of mixed release for flow, lead time and inventory was not measured. Energy use, cutting time, edge quality and thermal distortion were not examined.')

H1('Conclusions')
P(f"This study developed a lean workflow for sheet nesting that separates obvious from buffer waste and links batch release, remnant control, outline-based nesting and visual indicators in six steps. Outline-based nesting reduced net material cost by {rg(cs['C'],0)}% for chairs and {rg(cs['T'],0)}% for tables relative to rectangle-based nesting, but had almost no effect for bookshelves with nearly rectangular parts. At equal spacing it performed on a par with the layouts published by the designers. Cost savings arose mainly from sheets that were not purchased; longer remnants represent buffer waste whose value depends on reuse. Mixed-batch release required no additional sheets, which indicates that levelling need not conflict with material efficiency. Future research should implement the workflow in job shops, measure remnant reuse over time and include flow indicators alongside material waste.")


put(DECL['h'])
def decl(k, t):
    p = Paragraph(put(DECL[k]), d._body); rs = p.runs; [x._r.getparent().remove(x._r) for x in rs[1:]]
    for x in list(p._p):
        if x.tag == qn('w:hyperlink'): p._p.remove(x)
    rs[0].text = rs[0].text.split(':')[0]+': '; rs[0].font.color.rgb = RGBColor(0, 0, 0); linkrun(p, t)
def hyper(p, url, size=None, style='PEA Hyperlink'):
    h = OxmlElement('w:hyperlink'); h.set(qn('r:id'), d.part.relate_to(url, RT.HYPERLINK, is_external=True)); r = p.add_run(url); r.style = style; h.append(r._r); p._p.append(h)
    if size: r.font.size = Pt(size)
def linkrun(p, t, size=None):
    for q in re.split(r'(https://\S+[^\s.;,)])', t):
        if q.startswith('https://'): hyper(p, q, size)
        elif q: piece(p, q, size, False)
decl('author', 'Conceptualization, S.A.; Methodology, A.M.; Software, A.M. and F.N.J.; Validation, F.N.J.; Formal analysis, A.M.; Investigation, A.M.; Writing – original draft, A.M.; Writing – review & editing, S.A. and F.N.J.; Visualization, A.M.; Supervision, S.A. All authors approved the final manuscript.')
decl('fund', 'This research received no external funding.'); decl('coi', 'The authors declare no conflicts of interest.')
decl('data', 'Extracted part outlines, code, layouts and results: https://github.com/adibmprg/alumuniumnesting. Original cutting files: https://github.com/airfoof/Opendesk (CC BY 4.0).')
d.paragraphs[-1].alignment = AL.LEFT; decl('eth', 'Not applicable. The study did not involve human participants, personal data or animals.')
decl('ai', 'Claude (Anthropic; model Claude Opus 5.6) assisted with data extraction, simulation code, figures, literature search and drafting of the text. All layouts were checked by an automated geometric test, and the reported results are generated from the stored result files. The authors take full responsibility for the content.')
put(DECL['refh'])
# ---- APA 7 reference list
def apa(r):
    if r.startswith('alcircle'): return 'alcircle. (2026, December 14). *LME aluminium cash offer price rises 3.2% to $3,071/t as opening stocks fall to 209,425t*. https://www.alcircle.com'
    if r.startswith('FILCO'): return 'FILCO Project. (2016). *Final report summary: Fibre-delivered laser cutting optimisation* (Project No. 315405). CORDIS, European Commission. https://cordis.europa.eu/project/id/315405'
    if r.startswith('Gardeyn'): return 'Gardeyn, J., Vanden Berghe, G., & Wauters, T. (2025). *An open-source heuristic to reboot 2D nesting research*. arXiv. https://doi.org/10.48550/arXiv.2509.13329'
    if r.startswith('International Al'): return 'International Aluminium Institute. (2023). *Aluminium carbon footprint and recycling factsheets*. https://international-aluminium.org'
    if r.startswith('Ohno'): return 'Ohno, T. (1988). *Toyota production system: Beyond large-scale production*. Productivity Press.'
    if r.startswith('Opendesk'): return 'Opendesk. (2017). *Slim Chair v3.0.0 (J. Pacheco), Hot Desk v1.1.1 (D. Steiner) and Fin Bookshelf v3.1.1* [Cutting files; CC BY 4.0]. GitHub mirror. https://github.com/airfoof/Opendesk'
    if r.startswith('Rother'): return 'Rother, M., & Shook, J. (2003). *Learning to see: Value stream mapping to create value and eliminate muda*. Lean Enterprise Institute.'
    if r.startswith('Womack'): return 'Womack, J. P., & Jones, D. T. (2003). *Lean thinking: Banish waste and create wealth in your corporation* (Rev. ed.). Free Press.'
    if r.startswith('Holweg'): r += ' https://doi.org/10.1016/j.jom.2006.04.001'
    m = re.match(r'(.*?) \((\d{4})\)\. (.*[.?]) ([^.?]+) (\d+)(\([^)]*\))?, (.*?)\. (https\S+)$', r); assert m, r
    au, y, ti, jo, vo, iss, pg, url = m.groups(); au = re.sub(r'(?<=[A-Z])\.(?=[A-Z])', '. ', au); L = re.findall(r"([^,]+), ((?:[A-ZÀ-Ý]\.[ -]?)+)(?:, |$)", au); N = [f'{a.strip()}, {b_.strip()}' for a, b_ in L]; assert ', '.join(N) == au, (au, N)
    a = N[0] if len(N) == 1 else ', '.join(N[:-1])+', & '+N[-1]
    return f'{a} ({y}). {ti} *{jo}*, *{vo}*{iss or ""}, {pg}. {url}'
R = open('references.txt').read().strip().split('\n'); txt = ' '.join(''.join(t.text or '' for t in p.iter(qn('w:t'))) for p in BODY.iter(qn('w:p')))
print(len(R), 'refs')
for r in R:
    a = re.split(r'[,(]', r)[0].strip(); y = re.search(r'\((\d{4})\)', r).group(1)
    if not re.search(re.escape(a)+r"[^;()]{0,60}\(?"+y, txt, re.I): print('UNCITED', a, y)
    linkrun(newp('PEA References'), apa(r), 9)
for hd in (s_.header for s_ in d.sections):
    for t in hd._element.iter(qn('w:t')): t.text = t.text.replace('Name and Surname et al.', 'Sapta Asmal et al.')
BODY.append(SECT)
xml = d.element.xml
for k, rel in list(d.part.rels.items()):
    if rel.reltype in (RT.IMAGE, RT.HYPERLINK) and f'"{k}"' not in xml: del d.part.rels[k]
cp = d.core_properties; cp.title = TITLE; cp.author = 'Sapta Asmal; Adib Mapparaga; Fathinah Nur Jannah'; cp.subject = cp.keywords = cp.comments = ''
out = '/tmp/pea_preview.docx' if PDF else 'manuscript/PEA_Manuscript_Lean_Nesting.docx'; d.save(out); print(out, fn, tn, en)
