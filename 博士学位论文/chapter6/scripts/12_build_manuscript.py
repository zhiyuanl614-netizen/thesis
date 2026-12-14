"""12_build_manuscript.py -- builds the English journal manuscript (Word .docx).

All numbers are taken from outputs produced by scripts 01-11 (see README).
Focus: cooling-water-induced generator failure -> household activities; PR impacts on household activities (main); SPD/DPD early-warning re-evaluation (extension, Section 5).
Figures: outputs/paper_figures_en/ (script 11).  Output: report/Manuscript_EN.docx
Inline markup in text: **bold**, *italic*, _{subscript}, ^{superscript}.
"""
import re
from pathlib import Path
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / 'outputs' / 'paper_figures_en'
OUT = ROOT / 'report' / 'Manuscript_EN.docx'
UNC = ROOT / 'outputs' / 'uncertainty'          # script 10b
SOU = ROOT / 'outputs' / 'robustness_south'     # script 10c
FONT = 'Times New Roman'

doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
sec.left_margin = sec.right_margin = Cm(2.5)
sec.top_margin = sec.bottom_margin = Cm(2.5)

st = doc.styles['Normal']
st.font.name = FONT
st.font.size = Pt(12)
st.element.rPr.rFonts.set(qn('w:eastAsia'), FONT)
st.paragraph_format.line_spacing = 1.5
st.paragraph_format.space_after = Pt(6)
for lvl, size in [(1, 14), (2, 12), (3, 12)]:
    hs = doc.styles[f'Heading {lvl}']
    hs.font.name = FONT
    hs.font.size = Pt(size)
    hs.font.bold = True
    hs.font.italic = (lvl == 3)
    hs.font.color.rgb = RGBColor(0, 0, 0)
    hs.element.rPr.rFonts.set(qn('w:eastAsia'), FONT)
    hs.element.rPr.rFonts.set(qn('w:ascii'), FONT)
    hs.element.rPr.rFonts.set(qn('w:hAnsi'), FONT)
    hs.paragraph_format.space_before = Pt(12)
    hs.paragraph_format.space_after = Pt(6)
    hs.paragraph_format.keep_with_next = True

# continuous line numbers + page numbers (common requirement for submissions)
ln = OxmlElement('w:lnNumType')
ln.set(qn('w:countBy'), '1'); ln.set(qn('w:restart'), 'continuous'); ln.set(qn('w:distance'), '284')
sec._sectPr.append(ln)
fp = sec.footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
for tag, txt in [('begin', None), (None, 'PAGE'), ('end', None)]:
    r = fp.add_run()
    if tag:
        e = OxmlElement('w:fldChar'); e.set(qn('w:fldCharType'), tag); r._r.append(e)
    else:
        e = OxmlElement('w:instrText'); e.set(qn('xml:space'), 'preserve'); e.text = txt; r._r.append(e)

TOK = re.compile(r'(\[\[.+?\]\]|\*\*.+?\*\*|\*.+?\*|_\{.+?\}|\^\{.+?\})')


def runs(p, text, size=None, bold=False, italic=False, color=None):
    for part in TOK.split(text):
        if not part:
            continue
        b, i, sub, sup, t, col = bold, italic, False, False, part, color
        if part.startswith('[['):
            t, col = '[' + part[2:-2] + ']', RED
        elif part.startswith('**'):
            b, t = True, part[2:-2]
        elif part.startswith('*') and part.endswith('*') and len(part) > 2:
            i, t = True, part[1:-1]
        elif part.startswith('_{'):
            sub, t = True, part[2:-1]
        elif part.startswith('^{'):
            sup, t = True, part[2:-1]
        r = p.add_run(t)
        r.bold, r.italic = b, i
        r.font.subscript, r.font.superscript = sub, sup
        r.font.name = FONT
        if size:
            r.font.size = Pt(size)
        if col:
            r.font.color.rgb = RGBColor(*col)
    return p


def P(text, align='justify', indent=True, size=None, after=6, italic=False, keep=False):
    p = doc.add_paragraph()
    p.alignment = {'justify': WD_ALIGN_PARAGRAPH.JUSTIFY, 'center': WD_ALIGN_PARAGRAPH.CENTER,
                   'left': WD_ALIGN_PARAGRAPH.LEFT}[align]
    if indent:
        p.paragraph_format.first_line_indent = Cm(0.75)
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.keep_with_next = keep
    runs(p, text, size=size, italic=italic)
    return p


def BUL(items):
    for t in items:
        p = doc.add_paragraph(style='List Bullet')
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        runs(p, t)


def Hd(text, lvl):
    doc.add_heading(text, level=lvl)


def EQ(text, num):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.tab_stops.add_tab_stop(Cm(8.0), WD_TAB_ALIGNMENT.CENTER)
    pf.tab_stops.add_tab_stop(Cm(16.0), WD_TAB_ALIGNMENT.RIGHT)
    pf.space_before = Pt(4); pf.space_after = Pt(4)
    runs(p, '\t' + text + f'\t({num})')


def set_border(cell, **kw):
    tcPr = cell._tc.get_or_add_tcPr()
    b = tcPr.find(qn('w:tcBorders'))
    if b is None:
        b = OxmlElement('w:tcBorders'); tcPr.append(b)
    for edge, val in kw.items():
        el = OxmlElement(f'w:{edge}')
        el.set(qn('w:val'), 'single' if val else 'nil'); el.set(qn('w:sz'), str(val or 0)); el.set(qn('w:space'), '0')
        el.set(qn('w:color'), '000000')
        b.append(el)


def TABLE(caption, header, rows, widths=None, note=None, size=9.5):
    cp = doc.add_paragraph()
    cp.paragraph_format.keep_with_next = True
    cp.paragraph_format.space_before = Pt(10)
    cp.paragraph_format.line_spacing = 1.15
    runs(cp, caption, size=10.5)
    t = doc.add_table(rows=1 + len(rows), cols=len(header))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for j, h in enumerate(header):
        c = t.rows[0].cells[j]
        c.paragraphs[0].paragraph_format.line_spacing = 1.0
        runs(c.paragraphs[0], h, size=size, bold=True)
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            c = t.rows[i + 1].cells[j]
            c.paragraphs[0].paragraph_format.line_spacing = 1.0
            c.paragraphs[0].paragraph_format.space_after = Pt(1)
            runs(c.paragraphs[0], str(v), size=size)
    n = len(t.rows)
    for i, r in enumerate(t.rows):
        for c in r.cells:
            set_border(c, top=8 if i == 0 else 0, bottom=4 if i == 0 else (8 if i == n - 1 else 0), left=0, right=0)
            if widths:
                pass
    if widths:
        for j, w in enumerate(widths):
            for r in t.rows:
                r.cells[j].width = Cm(w)
    if note:
        np_ = doc.add_paragraph()
        np_.paragraph_format.line_spacing = 1.0
        np_.paragraph_format.space_after = Pt(10)
        runs(np_, note, size=9)
    return t


def FIGURE(fname, caption, width=16.0):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(FIG / fname), width=Cm(width))
    c = doc.add_paragraph(); c.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    c.paragraph_format.line_spacing = 1.15; c.paragraph_format.space_after = Pt(12)
    runs(c, caption, size=10.5)


def PAGEBREAK():
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


RED = (192, 0, 0)

# ====================================================================== title page
t = doc.add_paragraph(); t.alignment = WD_ALIGN_PARAGRAPH.CENTER
t.paragraph_format.space_after = Pt(18)
TITLE = 'Impacts of cooling-water-induced generator failures on household activities'
runs(t, TITLE, size=16, bold=True)
a = doc.add_paragraph(); a.alignment = WD_ALIGN_PARAGRAPH.CENTER
runs(a, '[Author 1]^{a,*}, [Author 2]^{b}, [Author 3]^{a}', color=RED)
a = doc.add_paragraph(); a.alignment = WD_ALIGN_PARAGRAPH.LEFT
runs(a, '^{a} [Department, University, City, Postcode, Country]\n^{b} [Department, Institution, City, Postcode, Country]\n'
        '^{*} Corresponding author. E-mail address: [email]', size=11, color=RED)

HIGHLIGHTS = ['Without reserves, a 26-min trip of 22% of load interrupts ~59,000 residents.',
              'Impacts vary 15–25-fold with clock time and peak in the evening, unlike energy.',
              'Older and isolated residents lose 1.3–1.6 times more activity per affected hour.',
              'Ranked 164th of 431 local outages by customer-hours, the failure is 6th by people.',
              'Early warning cuts people interrupted by 93.5–99.0%, less than ENS (98.7–99.8%).']
assert all(len(h) <= 85 for h in HIGHLIGHTS), [len(h) for h in HIGHLIGHTS]
Hd('Highlights', 1)
BUL(HIGHLIGHTS)

Hd('Abstract', 1)
ABSTRACT = ('Thermoelectric units that depend on cooling water can be forced offline when water is scarce, yet such failures, and the strategies designed to prevent them, are judged by power-system metrics such as energy not supplied (ENS) which say little about daily life. We couple a water–power co-simulation of a cooling-water shortage in Shelby County, Tennessee (USA), with a minute-resolved model of residential electricity use built from American Time Use Survey diaries calibrated to the county population and end-use energy. Under passive response, the 319 MW unit runs until a protection trip, removing 22.2% of county load for 26 min, assuming that no reserves or imports cover it. Averaged over clock times, the failure interrupts 11,200 person-hours of in-home electricity-using activity and the activities of about 59,000 residents (8% of those aged 15+). The impact varies 15–25-fold between the 10th and 90th percentile clock times and peaks in the evening, whereas forgone energy peaks in the early morning. Older and isolated residents lose 1.3–1.6 times more activity per affected hour than working-age residents. Among 431 observed county outages, the failure ranks 164th by customer-hours but 6th by people interrupted. Two early-warning strategies from a companion study reduce people interrupted by 93.5% and 99.0%, less than ENS (98.7% and 99.8%), and most residual interruptions are too short to register in standard reliability indices. Results are robust to diary resampling, activity weighting and regional diaries. Assessments of cooling-water risks should report people-based activity metrics and the clock time of shortfalls alongside ENS.')
assert len(ABSTRACT.split()) <= 250, len(ABSTRACT.split())
P(ABSTRACT, indent=False)
p = doc.add_paragraph(); runs(p, '**Keywords:** Cooling-water shortage; Thermoelectric generation; Generator failure; '
                                  'Early warning; Time-use survey; Household activities; Reliability indices; Energy justice')

Hd('Nomenclature', 1)
TABLE('', ['Symbol', 'Definition (unit)'], [
    ['*a*(*t*)', 'Share of residents without electricity in minute *t* (–)'],
    ['*α*', 'Ratio of the residential curtailment share to the system shortfall share; equivalently, the fraction of the '
            'shortfall not absorbed by reserves or imports (–)'],
    ['*A*', 'Set of in-home electricity-using activity classes 1–6'],
    ['*A*_{ph}', 'Affected person-hours, all activity states (person-h)'],
    ['*C*_{res}', 'Residential electricity customers in the county (385,014)'],
    ['*CH*', 'Customer-hours of interruption (customer-h)'],
    ['*C*_{tot}', 'Total electricity customers in the county (422,904)'],
    ['*D*', 'Interrupted activity per person interrupted, *T*_{loss}/*H*_{int} (min)'],
    ['*d*(*q*)', 'Interruption duration of a customer with curtailment priority *q* (min)'],
    ['*E*_{loss}', 'Forgone behaviour-driven electricity use (MWh)'],
    ['ENS', 'Energy not supplied in the co-simulation (MWh)'],
    ['*f*(*t*)', 'Shortfall share: unserved power / county load (–)'],
    ['*H*_{int}', 'Number of people whose in-home electricity-using activity was interrupted (persons)'],
    ['*κ*', 'Conversion factor *T*_{loss}/*CH* (person-h per customer-h)'],
    ['*L*', 'County load in the co-simulation (1,434 MW)'],
    ['*N*', 'Shelby County residents aged 15+ (724,691)'],
    ['P90/P10', 'Ratio of the 90th to the 10th percentile of an impact metric across warning clock times (–)'],
    ['*P*_{k}(*m*)', 'Mean behaviour-driven power of activity class *k* at minute-of-day *m* (W person^{−1})'],
    ['*R*_{X}', 'Reduction of metric *X* relative to PR (%; extension)'],
    ['*s*_{k}(*m*)', 'Share of residents engaged in activity class *k* at minute-of-day *m* (–)'],
    ['*T*_{loss}', 'Interrupted in-home electricity-using activity time (person-h)'],
    ['*T*_{w}', 'Activity-weighted interrupted activity time (person-h)'],
    ['*U*(*t*)', 'Unserved power in the co-simulation (MW)'],
    ['*V*', 'Duration-weighted disruption index (two-hour interruption equivalents; extension)'],
    ['*w*_{k}', 'Weight of activity class *k* (–)'],
    ['*φ*(*d*)', 'Relative disruption of one interruption of duration *d*, normalised to a 2-h interruption (–)'],
    ['PR; SPD, DPD', 'Passive response (main case); static and dynamic proactive dispatch (early-warning strategies of the companion study; extension, Section 5)'],
    ['AAT', 'Available adjustment time: remaining usable cooling water divided by the current loss rate (min)'],
    ['*α*_{w}', 'Warning fraction of the usable basin volume at which the cooling-water warning is issued (0.12)'],
    ['*V*, *h*', 'Cooling-water basin volume (m^{3}) and level (m); subscripts norm, warn and prot denote the normal, warning and low-water levels'],
], size=10)

PAGEBREAK()
# ====================================================================== 1 Introduction
Hd('1. Introduction', 1)
P('Thermoelectric power plants withdraw large volumes of water for cooling, and their output is constrained when water '
  'is scarce or too warm. Assessments for the United States and Europe project reductions of usable thermoelectric '
  'capacity during dry and hot periods (van Vliet et al., 2012, 2016), and an analysis of more than a thousand US '
  'plants found that climate- and water-related constraints can markedly reduce usable capacity and reserve margins in '
  'the coming decades (Miara et al., 2017). These constraints already bind. A national inventory documented dozens of '
  'water-related curtailments and shutdowns of US thermoelectric plants between 2000 and 2015, most of them during '
  'heat waves and droughts (McCall et al., 2016), and in the region studied here the Tennessee Valley Authority (TVA) '
  'had to reduce output at its Browns Ferry nuclear plant in 2007, 2010 and 2011 because river temperatures were too '
  'high (GAO, 2023). Such constraints tend to bind when electricity demand is high and outages are most dangerous '
  '(Stone et al., 2023). Recent winter storms have also shown how quickly generation-side failures translate into firm '
  'load shedding: during Winter Storm Uri (2021) in Texas and Winter Storm Elliott (2022) in the south-eastern United '
  'States, operators had to curtail customers when generating units failed (Busby et al., 2021; FERC et al., 2023).')
P('Operators can respond to an impending cooling-water shortage in different ways. Without forewarning, a unit keeps '
  'running until a protection system trips it, and the remaining fleet must then make up the lost output. A companion '
  'water–power co-simulation study developed two early-warning operating strategies, a static and a dynamic proactive '
  'dispatch, that take the unit offline before the trip, and showed at the grid level that they reduce energy not '
  'supplied (ENS) by two to three orders of magnitude. ENS, peak unserved power and customer-hours are, however, '
  'power-system metrics. Standard reliability indices count customers and customer-minutes interrupted, and they '
  'exclude interruptions of 5 min or less from SAIFI and SAIDI (IEEE, 2022); a recent review identifies the neglect of '
  'societal and equity dimensions as one of the main gaps in such metrics (Parag et al., 2026). They implicitly treat '
  'every unserved megawatt-hour, and every customer-hour, as equally harmful, whereas the consequences of an '
  'interruption depend on what people are doing when the power fails. A 20-min shortfall at 02:00 affects a mostly '
  'sleeping population, whereas the same shortfall at 19:00 interrupts cooking, hygiene, screen-based leisure and home '
  'working for a large share of residents.')
P('Several lines of research address the household side of outages. Interruption-cost surveys let customer damage '
  'functions vary with the time of day (Sullivan et al., 2015), although the latest US national update retains '
  'duration but not time of day in its residential function (Larsen et al., 2026). Production-function approaches '
  'treat electricity as an input to leisure and household production and assess an interruption by the time lost, '
  'weighted by how strongly each activity depends on electricity (Praktiknjo et al., 2011; Shivakumar et al., 2017); '
  'these and survey-based studies find that the household impact depends on when an outage occurs, with weekday '
  'evenings the most critical (de Nooij et al., 2007; Reichl et al., 2013). Capability-based studies measure the social '
  'burden of disruptions through the household functions lost, such as cooking, hygiene and communication (Clark et '
  'al., 2023; Peterson et al., 2024; Clark et al., 2026). Health and equity studies show that outages amplify heat- and '
  'cold-related risks, particularly for older adults, and concentrate in socially vulnerable areas (Casey et al., 2020; '
  'Stone et al., 2023; Do et al., 2023; Ganz et al., 2023). Together, these studies establish that the timing of an '
  'outage and the activities under way shape its household impact. They rely, however, on hourly or daily time-use '
  'aggregates, stylised outages of an hour or more, or post-event recall. None resolves a shortfall that lasts minutes '
  'and changes from minute to minute, and none distinguishes how many people are affected from how much activity time '
  'is lost.')
P('Time-use diaries offer the missing link. Since the work of Richardson et al. (2008, 2010), Widén et al. (2009), '
  'Widén and Wäckelgård (2010) and Muratori et al. (2013), time-use diaries have been converted into high-resolution '
  'residential load profiles by attaching appliance use to activities (reviewed by Torriti, 2014), and Zhang et al. '
  '(2024) and Zhang (2025) extended the approach to residential occupancy and urban energy modelling. These models were '
  'designed to *generate* demand, not to evaluate *disruption*. The same activity–energy mapping can, however, be '
  'inverted: for every minute of a supply shortfall, it indicates how many people would have been engaged in an '
  'electricity-using activity and which activities would have been interrupted.')
P('Three gaps follow from this review. First, to our knowledge, no study has translated a simulated generation-side '
  'failure into the household activities it interrupts at minute resolution. Second, operating strategies designed to '
  'prevent such failures, including early warning of cooling-water shortages, have been evaluated only in power-system '
  'terms. Third, it is not known how such a failure compares with observed outages when it is measured by the people '
  'affected rather than by customer-hours. This paper addresses these gaps for Shelby County, Tennessee, the core '
  'county of the Memphis metropolitan area, which is supplied by the TVA system. Its focus is the impact of a '
  'cooling-water-induced generator failure on household activities under passive response, the situation that the '
  'companion study set out to avoid. Three research questions are addressed. **RQ1**: How does the failure '
  'disrupt household activities, in terms of the people affected, the activities interrupted and the activity time '
  'lost? **RQ2**: How do the clock time of the failure and the population group shape this disruption? **RQ3**: How '
  'large is the disruption compared with outages observed in the county, and what do power-system metrics miss? As an '
  'extension, the early-warning strategies of the companion study, so far evaluated only at the grid level, are '
  're-evaluated in terms of household activities. The study does not monetise impacts; it quantifies the people and '
  'activities affected, which are the physical basis of any valuation.')
P('The paper makes three contributions:', keep=True)
BUL(['It traces the full chain from the cooling-water basin level through the generator response and the unserved '
     'power to the household activities interrupted, minute by minute.',
     'It develops an energy-calibrated, minute-resolved model of behaviour-driven residential electricity use, in which '
     'survey end-use energy fixes the daily totals and time-use diaries fix the minute-level shape, and defines '
     'people- and activity-based impact metrics (forgone activity energy, interrupted activity time and number of '
     'people interrupted) with bootstrap uncertainty and a regional robustness check.',
     'It places the simulated failure among eleven years of observed outages in the county and shows how system '
     'metrics, including standard reliability indices, understate sudden, short shortfalls, both for the failure '
     'itself and for the residual shortfalls left by early warning.'])
P('The remainder of the paper is organised as follows. Section 2 describes the study area and data. Section 3 presents '
  'the modelling chain for the passive-response failure: the co-simulation, the behaviour model, the coupling metrics, '
  'the historical benchmark and the treatment of uncertainty. Section 4 reports the household activity impacts of the '
  'failure. Section 5 presents the extension, in which the early-warning strategies of the companion study are '
  're-evaluated with the same metrics. Section 6 discusses implications and limitations, and Section 7 concludes.')

# ====================================================================== 2 Study area and data
Hd('2. Study area and data', 1)
Hd('2.1. Study area', 2)
P('The study area is Shelby County, Tennessee (FIPS 47157), the core county of the Memphis, TN–MS–AR metropolitan '
  'statistical area (MSA). The county lies in the south-western corner of the state on the east bank of the Mississippi '
  'River, bordering Mississippi to the south and Arkansas to the west (Fig. 1a, b). Its climate is humid subtropical '
  '(Köppen Cfa). The 1991–2020 normals at Memphis International Airport give an annual mean temperature of 17.4 °C, a '
  'July mean of about 28 °C, 72 days per year with maxima of at least 32.2 °C (90 °F) and 1,395 mm of precipitation '
  '(NOAA NCEI, 2021). Long, hot summers raise air-conditioning load at the same time as warm and low surface waters '
  'constrain the cooling of thermoelectric units, which is when cooling-water-induced failures are most likely.')
P('According to the 2020–2024 American Community Survey (ACS), the county had 919,173 residents, of whom 724,691 were '
  'aged 15 or older, the population covered by the American Time Use Survey (ATUS), living in 362,741 households '
  '(Table 1). Compared with the MSA as a whole and with Tennessee, the county has a younger adult population, more '
  'one-person households (34.3% of households) and adults living alone (18.5%), and more renters (45.9%). Age and living '
  'alone are central to the group analysis in Section 4.5. About half of all households (52.6%) heat mainly with '
  'electricity.')
P('Residential electricity is distributed by Memphis Light, Gas and Water (MLGW), a municipal utility that served '
  '385,014 residential customers in 2025 with an average annual consumption of 13,699 kWh per customer (MLGW, 2026). '
  'MLGW purchases all of its power from the Tennessee Valley Authority (TVA), and the county lies within the TVA '
  'balancing authority, whose hourly demand had a median of 18.1 GW and a maximum of 35.1 GW in the EIA-930 records '
  'used here. TVA relies heavily on thermoelectric units cooled by river and reservoir water. During the 2007 '
  'drought, high intake temperatures forced it to curtail or shut down units at the Browns Ferry, Gallatin and '
  'Cumberland plants (Kimmell and Veil, 2009). Within the county, water availability has also shaped the operation of '
  'the 1,100 MW Allen Combined Cycle Plant: plans to cool it with wells in the Memphis aquifer were halted after a '
  'hydraulic connection with contaminated shallow groundwater was found (Carmichael et al., 2018).')
P('Outages are frequent. The EAGLE-I records identify 431 outage events with a peak of at least 1% of customers out '
  'between November 2014 and December 2025, with a median duration of 3.25 h (Fig. 1c; Section 3.4). Thunderstorms '
  'account for 61% of all customer-hours, and the largest events were multi-day storms, which left up to 36.7% of '
  'customers without power (May 2017), and the February 2022 ice storm (32.6%). More than half of the events (234) occurred without any '
  'National Weather Service warning in effect. Generation shortfalls have also reached customers. During Winter Storm '
  'Elliott in December 2022, TVA ordered rotating outages that left up to 19.9% of the county\'s customers without '
  'power (FERC et al., 2023), and in February 2025 an outage without weather warning interrupted 17.3% of customers '
  'for 30 min.')
P('Four features make the county a suitable case. First, the companion water–power co-simulation was set up for its '
  'load. It uses a 59-bus network of the county built from public data (Rangrazjeddi, 2022), '
  'with a constant load of 1,434 MW supplied by a cooling-water-dependent unit of 319 MW and by other units totalling '
  '1,115 MW; the cold end of that unit follows a generic template rather than a specific plant. Second, the public ATUS files identify respondents in the '
  'Memphis MSA, so behaviour can be described with local diaries. Third, county-level outage records allow the '
  'simulated failure to be compared with observed events. Fourth, the recent load shedding shows that generation '
  'shortfalls in the region can reach households.')
TABLE('**Table 1.** Characteristics of the study area, the Memphis MSA and Tennessee, and composition of the local diary sample.',
      ['Characteristic', 'Shelby County', 'Memphis MSA', 'Tennessee', 'MSA diaries: ATUS weights → calibrated'], [
          ['Total population', '919,173', '1,341,924', '7,066,383', '—'],
          ['Population aged 15+', '724,691', '1,065,818', '5,777,865', '176 diaries'],
          ['Aged 15–44 (% of 15+)', '51.4', '50.4', '48.3', '33.9 → 51.4'],
          ['Aged 65+ (% of 15+)', '18.8', '19.0', '20.9', '26.0 → 18.8'],
          ['Female (% of 15+)', '53.4', '53.0', '51.4', '51.5 → 53.4'],
          ['Adults living alone (% of 18+)', '18.5', '16.7', '15.5', '18.9 → 18.5'],
          ['Adults with a disability (% of 18+)^{a}', '15.6', '16.6', '17.8', '—'],
          ['Households', '362,741', '522,879', '2,824,277', '—'],
          ['One-person households (%)', '34.3', '31.5', '29.5', '—'],
          ['Average household size (persons)', '2.49', '2.53', '2.45', '—'],
          ['Renter-occupied households (%)', '45.9', '39.5', '33.1', '—'],
          ['Electricity as main heating fuel (%)', '52.6', '49.2', '63.7', '—'],
          ['Residential electricity customers (MLGW, 2025)', '385,014', '—', '—', '—'],
          ['Residential consumption (kWh customer^{−1} yr^{−1})', '13,699', '—', '—', '—'],
      ], widths=[5.4, 2.4, 2.4, 2.4, 3.6], size=9,
      note='Sources: ACS 2020–2024 5-year estimates, tables B01001, B09021, B11016, B18101, B25010, B25040 and B25117 '
           '(U.S. Census Bureau, 2025); MLGW (2026). ^{a} Civilian non-institutionalised population. The last column gives '
           'shares in the 176 MSA diaries weighted with the ATUS final weights and after calibration to Shelby County '
           'margins (Section 3.2.1); 25% of the weighted diaries are from Mississippi counties of the MSA.')
FIGURE('Fig1_study_area.png', '**Fig. 1.** Study area. (a) Location of Shelby County and the regional diary samples used '
       'in the robustness check (Census South region and its East South Central division). (b) Shelby County within the '
       'Memphis MSA, the sampling area of the local diaries. (c) Outage events in Shelby County from November 2014 to '
       'December 2025 (EAGLE-I; events with a peak of at least 1% of customers out), by peak share of customers out and '
       'cause; the dashed line marks the peak shortfall of the simulated passive-response failure. Boundaries: U.S. '
       'Census Bureau (2024).')

Hd('2.2. Data', 2)
P('The analysis combines four data streams (Table 2): the supply shortfall from the co-simulation; time-use diaries '
  'describing what residents do minute by minute; population and residential energy data that calibrate the diaries '
  'to the county; and observed outages and system load that serve as benchmark and clock-time weights. All data other '
  'than the co-simulation are public.')
Hd('2.2.1. Cooling-water shortage co-simulation', 3)
P('The co-simulation provides, at 1-s resolution over 18,000 s, the water volume and level of the cooling-water basin, '
  'the output of the affected unit and of the other units, and the unserved power, for passive response (Section 3.1) '
  'and for the two early-warning strategies of the extension (Section 5.1). The basin level falls from 3.5 m, and the early warning is issued when it '
  'reaches 1.3 m, 11,261 s into the simulation. In every second, affected unit, other units and unserved power sum to '
  '1,434 MW, and the ENS recomputed from the time series reproduces the reported values (PR 62.267, SPD 0.811 and DPD '
  '0.104 MWh). The co-simulation has no calendar or clock time, and no bus- or feeder-level allocation of the '
  'shortfall is available; both are handled in Section 3.3.')
Hd('2.2.2. Time-use diaries', 3)
P('ATUS is a continuous survey of a subsample of Current Population Survey households in which one resident aged 15+ '
  'reports the activities of the previous day from 04:00 to 04:00, with their start and end times, location and '
  'company (BLS, 2026). Diaries for the Memphis MSA were pooled over 2021–2025, giving 176 diaries (87 weekday and 89 '
  'weekend or holiday diaries). Each diary was expanded to 1,440 one-minute states, and diaries recorded on federal '
  'holidays were classified as weekend days, following BLS convention. Behaviour patterns are therefore borrowed from '
  'the MSA, whereas the population structure is calibrated to Shelby County (Table 1; Section 3.2.1). For the robustness '
  'check, the national ATUS respondent, activity, roster and CPS files for 2021–2025 were merged, and all 14,854 diaries '
  'from the Census South region, 2,739 of them from the East South Central division, were retained (Fig. 1a; '
  'Section 3.5). The ATUS 2025 summary tables serve as an external check of activity durations.')
Hd('2.2.3. Population and residential energy data', 3)
P('ACS 2020–2024 county tables of sex by age, living arrangements and employment provide the calibration margins and '
  'the population scaling. RECS 2020 microdata for urban Tennessee households (*n* = 285) provide end-use electricity '
  'consumption together with 60 replicate weights for sampling error, and RECS 2024 saturations update appliance '
  'ownership (EIA, 2023, 2026). Hot-water end-use shares (Chen et al., 2020; DeOreo et al., 2016) allocate water-heating '
  'energy to activities, and rated appliance powers (Zhang, 2025) are used for screen and IT devices and for a '
  'comparison method. MLGW metered residential sales are used to reconcile the modelled totals.')
Hd('2.2.4. Outage records, weather warnings and system load', 3)
P('EAGLE-I reports the number of customers out of service in each county at 15-min intervals (Brelsford et al., 2024). '
  'The records were converted from UTC to US Central time; gaps of up to 6 h between non-zero records were filled with '
  'zeros, and longer gaps were treated as missing. The total number of customers, 422,904, is the EAGLE-I modelled '
  'customer count. The share of missing intervals is below 3% in most years but reaches 8.5% in 2018 and 24.4% in '
  '2019. National Weather Service warnings archived by the Iowa Environmental Mesonet (IEM, 2026) were used to assign '
  'a weather cause to each event (Fig. 1c). Hourly demand of the TVA balancing authority from EIA-930 (second half of '
  '2022 and 2024–2025; EIA, 2026) was screened for implausible values (outside 5,000–60,000 MW) and provides the '
  'clock hours of high system load for the clock-time weighting (Section 3.3).')
TABLE('**Table 2.** Data sources.', ['Data stream', 'Dataset (source)', 'Spatial coverage', 'Period and resolution', 'Use (Section)'], [
    ['Supply shortfall', 'Water–power co-simulation (companion study)', 'Shelby County load, 1,434 MW', '18,000 s at 1 s; 3 strategies', 'Basin level, unit output, unserved power (3.1, 3.3)'],
    ['Behaviour', 'ATUS respondent and activity files (BLS, 2026)', 'Memphis MSA; 176 diaries', '2021–2025 pooled; 1 min', 'Minute-level activity sequences (3.2)'],
    ['Behaviour (robustness)', 'ATUS respondent, activity, roster and CPS files (BLS, 2026)', 'Census South region; 14,854 diaries', '2021–2025 pooled; 1 min', 'Representativeness of the local diaries (3.5)'],
    ['Behaviour (check)', 'ATUS 2025 summary tables (BLS, 2026)', 'United States', '2025; annual means', 'External check of activity durations (3.2.3)'],
    ['Population', 'ACS 5-year tables (U.S. Census Bureau, 2025)', 'Shelby County, MSA, Tennessee', '2020–2024', 'Calibration margins; population scaling (3.2.1)'],
    ['Residential energy', 'RECS 2020 microdata with 60 replicate weights; RECS 2024 saturations (EIA, 2023, 2026)', 'Urban Tennessee; *n* = 285', '2020, 2024; annual', 'End-use energy calibration; sampling error (3.2.2, 3.2.3)'],
    ['Residential energy', 'Hot-water end uses (Chen et al., 2020; DeOreo et al., 2016); appliance ratings (Zhang, 2025)', 'United States', '—', 'Allocation of energy to activities; comparison method (3.2.2)'],
    ['Residential energy', 'Metered residential sales (MLGW, 2026)', 'MLGW service area', '2025; annual', 'Reconciliation of totals (3.2.3)'],
    ['Outages', 'EAGLE-I county outage records (Brelsford et al., 2024)', 'Shelby County; 422,904 customers', 'Nov 2014–Dec 2025; 15 min', 'Historical benchmark; clock-time weighting (3.3, 3.4)'],
    ['Outages', 'NWS warnings, VTEC archive (IEM, 2026)', 'Shelby County and forecast zone', '2014–2025; event-based', 'Cause of historical events (Fig. 1c)'],
    ['System load', 'EIA-930 hourly demand, TVA balancing authority (EIA, 2026)', 'TVA balancing authority', '2022 H2, 2024–2025; 1 h', 'Clock-time weighting (3.3)'],
], widths=[2.4, 4.6, 3.0, 2.8, 3.6], size=8.5)

# ====================================================================== 3 Methods
Hd('3. Methods', 1)
P('The analysis links four modules in sequence (Fig. 2). It follows the structure of bottom-up, time-use-based models of '
  'residential electricity demand (Richardson et al., 2010; Muratori et al., 2013), extended upstream by a '
  'supply-failure module and downstream by an impact module. (i) A cooling-water and dispatch co-simulation, adopted '
  'from the companion study, gives the unserved power *U*(*t*) at 1-s resolution for the passive-response failure '
  '(Section 3.1). (ii) A behaviour-driven electricity model gives, for every minute of the day, the share of residents '
  'engaged in each in-home electricity-using activity and the associated power (Section 3.2). (iii) A coupling module '
  'converts the shortfall into the share of residents without power and combines it with the activity profiles to '
  'obtain the impact metrics (Section 3.3). (iv) The metrics are compared with observed outages (Section 3.4) and '
  'propagated through an uncertainty, representativeness and weighting analysis (Section 3.5). The coupling runs in '
  'one direction: household behaviour does not feed back into the grid simulation, in which the county load is held '
  'constant at 1,434 MW during the event. The same chain is applied, unchanged, to the early-warning strategies in the '
  'extension (Section 5).')
FIGURE('Fig2_framework.png', '**Fig. 2.** Research framework and modelling chain; section numbers refer to the Methods. '
       'The upper row is the chain analysed for the passive-response (PR) failure; the dashed box marks the extension '
       '(Section 5), in which the early-warning strategies SPD and DPD of the companion study are re-evaluated with the '
       'same metrics. AAT = available adjustment time; ATUS = American Time Use Survey; ACS = American Community Survey; '
       'RECS = Residential Energy Consumption Survey.')

Hd('3.1. Cooling-water failure under passive response', 2)
P('The supply side is the companion water–power co-simulation, summarised here with the settings needed to interpret '
  'the household results. The Shelby County case is a nodal network '
  'of 59 buses, 73 branches and eight generators serving about 1,434 MW, built from public data (Rangrazjeddi, 2022). '
  'The water-constrained unit, generator G2 at bus 2, runs at *P*_{0} = 319 MW, 92.5% of its 344.865 MW capacity, and is '
  'cooled by a closed-loop wet cooling tower. Its cold end is represented by a 500 MW reference template with a design '
  'circulating flow of 15.77 m^{3} s^{−1} (EPRI, 2013); design flow and basin area are scaled by *P*_{max}/500 MW. The '
  'template is not calibrated to a specific plant, so all event times are conditional on its settings (Appendix '
  'Table A1).')
Hd('3.1.1. Cold-end response to the loss of makeup water', 3)
P('The contingency is a complete loss of makeup water at *t* = 0 that is not restored within the 18,000-s horizon; '
  'blowdown is not isolated. The basin volume *V* then falls as', keep=True)
EQ('d*V*/d*t* = *Q*_{mu}(*t*) − *E*(*t*) − *B*(*t*) − *D*(*t*),   *Q*_{mu}(*t*) = 0 for *t* ≥ 0,   *h*(*t*) = *V*(*t*) / *A*,', 1)
P('where *E*, *B* and *D* are evaporation, blowdown and drift, *h* is the basin level and *A* the basin area. '
  'Evaporation follows from the heat rejected to the cooling water, which depends on unit output through a part-load '
  'efficiency curve; drift is a fixed fraction *δ* of the circulating flow *Q*_{cw}, and blowdown maintains fixed cycles '
  'of concentration (CoC):', indent=False, keep=True)
EQ('*E* = *φ*_{E} *Q*_{w} / (*ρ*_{w} *L*_{v}),   *D* = *δ Q*_{cw},   *B* = max{*E* / (CoC − 1) − *D*, 0},   *q*_{loss} = *E* + *B* + *D*,', 2)
P('where *Q*_{w} is the heat transferred to the cooling water, *φ*_{E} the share removed by evaporation, *ρ*_{w} the '
  'density of water and *L*_{v} the latent heat of vaporisation. The circulating pumps follow the available head and net '
  'positive suction head with a first-order lag, and their flow target is set to zero when the level reaches the '
  'low-water boundary *h*_{prot} = 1.0 m. Cooling-tower (*ε*–NTU) and condenser (*UA*) dynamics translate the falling '
  'flow into rising saturation temperature and condenser backpressure *p*_{b}. Backpressure limits the available '
  'output through a piecewise-linear derating factor *f*_{PB}, and the unit trips at the first integration step at which '
  '*p*_{b} reaches 15 kPa(a):', indent=False, keep=True)
EQ('*P*_{avail} = *P*_{rated} *f*_{PB}(*p*_{b}),   *t*_{trip} = min{*t* : *p*_{b}(*t*) ≥ 15 kPa(a)}.', 3)
P('The cold-end equations are integrated with a 1-s step. Because backpressure builds up only after the pump flow '
  'collapses, the trip lags the low-water boundary by 1.7 min in the Shelby case.', indent=False)
Hd('3.1.2. Cooling-water warning and passive response', 3)
P('A cooling-water warning is issued when the basin volume falls to', keep=True)
EQ('*V*_{warn} = *V*_{prot} + *α*_{w} (*V*_{norm} − *V*_{prot}),', 4)
P('where *V*_{norm} and *V*_{prot} are the volumes at the normal level (3.5 m) and at the low-water boundary (1.0 m). The '
  'companion study selected the warning fraction *α*_{w} = 0.12 from a finite candidate set with a knee-point criterion '
  'that trades the lead time of the warning against ENS; the warning level is then 1.30 m. At a decision time '
  '*t*_{a}, the available adjustment time (AAT) estimates how long the remaining usable water lasts at the current loss '
  'rate:', indent=False, keep=True)
EQ('AAT(*t*_{a}) = [*V*(*t*_{a}) − *V*_{prot}] / *q*_{loss}(*t*_{a}).', 5)
P('In the Shelby case, the warning is reached 11,261 s (187.7 min) after the loss of makeup water, with an AAT of '
  '25.6 min. The warning time serves as the time origin of all scenarios and is the reference for placing the event '
  'at different clock times (Section 3.3). Under passive response (PR; termed PRS in the companion study), the warning '
  'is not acted upon. The affected unit holds its setpoint of 319 MW, the basin crosses the 1.0 m boundary 25.6 min '
  'after the warning, and backpressure protection trips the unit 27.3 min after the warning. The healthy units hold '
  'their output until the trip and then follow a DC-feasible emergency redispatch under their up-ramp limits of '
  '0.007 *P*_{rated} min^{−1} (up to 13.7 MW min^{−1} in total), so the full 319 MW is lost at once and the shortfall '
  'persists until the other units have ramped up. Operating strategies that act on the warning are treated in the '
  'extension (Section 5.1).', indent=False)
Hd('3.1.3. System boundary', 3)
P('The co-simulation treats the county as a supply area whose shortfall cannot be covered from '
  'outside: the other units, totalling 1,115 MW, are the only source of replacement power, and imports and operating '
  'reserves are not represented. In reality, MLGW is supplied by TVA, whose balancing-authority demand ranged from 11.9 '
  'to 35.1 GW in the EIA-930 data used here (median 18.1 GW). The loss of a 319 MW unit, about 1.8% of median TVA '
  'demand, would normally be covered by contingency reserves without curtailing customers. The scenarios therefore '
  'describe impacts *conditional* on import limits and insufficient reserves, the situation of Winter Storm Elliott in '
  'December 2022, when generating-unit failures forced TVA to order rotating outages (FERC et al., 2023). Within this '
  'framing, the residential curtailment share α of Section 3.3 (distinct from the warning fraction *α*_{w}) can be read as the fraction of the unserved power not absorbed by reserves or '
  'imports: α = 1 means no absorption, α → 0 full absorption, and all impact metrics scale with α.')

Hd('3.2. Minute-resolved behaviour-driven electricity model', 2)
Hd('3.2.1. Activity classes and population calibration', 3)
P('Each ATUS activity episode was assigned to one of eight classes using the six-digit activity code (TRCODE) and the '
  'location code (TEWHERE) (Table 3). Classes 1–6 constitute the *core layer* of in-home electricity-using activities '
  'and enter all impact metrics. Class 7 groups in-home sleep and activities without active appliance use, and class 8 '
  'covers time away from home. Personal-care activities (01xxxx), for which ATUS does not record location, were treated '
  'as in-home. Base-load end uses that run regardless of activity (space conditioning, refrigeration, water-heater '
  'standby losses and plug loads in standby) form a *background layer*. This layer was used only to reconcile the model '
  'with RECS and metered sales, and is excluded from the impact metrics.')
TABLE('**Table 3.** Activity classes (rules apply to in-home episodes unless stated otherwise).',
      ['Class', 'Label', 'ATUS codes'], [
          ['1', 'Personal care', '01xxxx except sleep (0101)'],
          ['2', 'Cooking and food preparation', '020201, 020202'],
          ['3', 'Laundry and housework', 'Other 02xxxx'],
          ['4', 'Screen-based leisure', '120303–120308'],
          ['5', 'Work and study at home', '05xxxx, 06xxxx, 160103'],
          ['6', 'Other lit activities', 'All other in-home activities'],
          ['7', 'Sleep / no active appliance', '0101, 010499, 020501, 13xxxx, 18xxxx'],
          ['8', 'Away from home', 'Any episode with TEWHERE ≠ 1'],
      ], widths=[1.5, 5.5, 8.0])
P('Starting from the pooled final weights (TUFINLWGT/5), diary weights were calibrated by iterative proportional '
  'fitting (raking; Deville and Särndal, 1992) to Shelby County margins of sex × three age groups and the share of '
  'adults living alone (18.5%). Adjustment factors were bounded to [0.3, 3.5]; the realised range was 0.64–1.70 and '
  'convergence was reached after nine iterations. Calibrated weights sum to the 724,691 residents aged 15+. The Kish '
  'effective sample size decreased from 95.2 to 71.9. An additional employment margin (ACS employment rate 58.8% versus '
  '65.0% in the sample) was tested as a sensitivity case.')
Hd('3.2.2. Energy-calibrated allocation', 3)
P('Time-use-based demand models map activities to appliances and build up demand from rated powers, ownership '
  'statistics and assumed utilisation (Richardson et al., 2010; Widén and Wäckelgård, 2010; Torriti, 2014). The '
  'present model keeps the activity–appliance mapping but anchors daily energy to RECS, so that the diaries determine '
  'only the timing of use. Let *a*_{i}(*m*) denote the activity of respondent *i* in minute-of-day *m* and *w*_{i} the calibrated weight. The '
  'mean behaviour-driven power of class *k* and the share of residents engaged in it are')
EQ('*P*_{k}(*m*) = Σ_{i} *w*_{i} *p*_{i,k}(*m*) / Σ_{i} *w*_{i},', 6)
EQ('*s*_{k}(*m*) = Σ_{i} *w*_{i} **1**[*a*_{i}(*m*) = *k*] / Σ_{i} *w*_{i},', 7)
P('where *p*_{i,k}(*m*) is the electric power attributed to respondent *i* in class *k*. Three appliance types are '
  'distinguished. For *energy-type* appliances (electric water heating, cooking appliances, dishwasher, washer and '
  'dryer), the energy per activity minute is derived from RECS rather than from rated power:', indent=False)
EQ('*e*_{g} = *E*_{g}^{RECS} / *d̄*_{g},   *d̄*_{g} = Σ_{i} *w*_{i} *d*_{i,g} / Σ_{i} *w*_{i},', 8)
P('where *E*_{g}^{RECS} is the per-capita daily electricity use of end use *g*, post-stratified to the Shelby '
  'heating-fuel mix and updated to RECS 2024 saturations, and *d̄*_{g} is the weighted mean number of activity minutes '
  'that trigger *g*. The energy is spread uniformly from the start of the activity to its end plus an appliance run-on '
  'time (dishwasher 120 min, dryer 60 min, hot water 10 min). Electric water-heating energy is first reduced by an 8% '
  'standby loss, which is assigned to the background layer. The remainder is allocated to personal care (57.3%), kitchen '
  'use (27.5%), dishwashing (5.1%) and laundry (10.2%) according to national end-use shares (Chen et al., 2020; DeOreo '
  'et al., 2016). For *power-type* devices (television, computer, audio), rated powers from Zhang (2025) are applied for '
  'the duration of the activity with a utilisation factor of one. *Lighting* energy (RECS indoor lighting × an indoor '
  'share of 0.85) is distributed over awake in-home minutes, weighted by a darkness factor computed from daily sunrise '
  'and sunset at the latitude of Memphis (daytime factor 0.25). Because daily totals are anchored to RECS and the '
  'minute-level shape is given by ATUS, the method avoids assumed utilisation factors for energy-intensive appliances. '
  'The rated-power method of Zhang (2025) is retained as a comparison. Minute-level curves were smoothed with a 15-min '
  'circular moving average (61 min for laundry and dishwashing), which preserves daily energy. Because only 17 diarists '
  'did laundry and 35 washed dishes on their diary day, the weekday/weekend ratio of these two components was taken from '
  'the national ATUS 2025 tables (housework 1.40; food preparation and clean-up 1.06).', indent=False)
Hd('3.2.3. Sampling uncertainty and validation of the behaviour model', 3)
P('Sampling uncertainty was quantified by 500 bootstrap replicates, drawn within the weekday and weekend strata, with '
  'full re-calibration in each replicate. In each replicate, the RECS end-use energy was also perturbed with the RECS '
  'replicate weights (Fay balanced repeated replication with coefficient 0.5; Judkins, 1990). Seventeen one-at-a-time '
  'sensitivity cases covered standby losses, lighting shares, LED penetration, hot-water shares, run-on times, smoothing '
  'windows, sparse-component treatment, weighting schemes and RECS post-stratification. Model totals (core plus '
  'background layers) were reconciled with RECS and MLGW sales, and activity durations were compared with national ATUS '
  'estimates.')

Hd('3.3. Coupling the shortfall with household activities', 2)
P('The unserved power is converted into a dimensionless shortfall share at 1-min resolution:')
EQ('*f*(*t*) = *U*(*t*) / *L*,   *a*(*t*) = *α f*(*t*),', 9)
P('where *U*(*t*) is the unserved power averaged from seconds to minutes and *L* = 1,434 MW. Because activity profiles '
  'are constant within a minute, minute averaging conserves energy. The share of residents without power is *a*(*t*). '
  'In the main specification α = 1, i.e. residential customers are curtailed in the same proportion as the system '
  'load. Since no bus- or feeder-level data are available, α is treated as a sensitivity parameter (0.8–1.25); values '
  'below 1 also represent partial absorption of the shortfall by reserves or imports (Section 3.1).',
  indent=False)
P('With *N* = 724,691 residents aged 15+, *m*_{t} the clock minute corresponding to event minute *t*, Δ*t* = 1 min and '
  '*A* the set of core classes 1–6, the impact metrics are:', keep=True)
EQ('*E*_{loss} = Σ_{t} *a*(*t*) *N* Σ_{k∈A} *P*_{k}(*m*_{t}) Δ*t*,', 10)
EQ('*T*_{loss} = Σ_{t} *a*(*t*) *N* Σ_{k∈A} *s*_{k}(*m*_{t}) Δ*t*,', 11)
EQ('*A*_{ph} = Σ_{t} *a*(*t*) *N* Δ*t*,', 12)
EQ('*H*_{int} = *N* ∫_{0}^{max a} Σ_{i} *ŵ*_{i} **1**[∃*t*: *a*(*t*) > *q*, *a*_{i}(*m*_{t}) ∈ *A*] d*q*,', 13)
EQ('*D* = *T*_{loss} / *H*_{int}.', 14)
P('*E*_{loss} is the behaviour-driven electricity use that would have occurred (MWh). *T*_{loss} is the in-home '
  'electricity-using activity time interrupted (person-hours). *A*_{ph} counts all affected person-hours, including sleep '
  'and time away. *H*_{int} is the number of people whose core activity was interrupted at least once, and *D* is the '
  'mean interrupted activity time per person interrupted. Eq. (13) requires an assumption about *which* residents lose '
  'power. A nested load-shedding order is assumed: each resident has a fixed curtailment priority *q* ∈ [0, 1] and is '
  'without power whenever *a*(*t*) > *q*, so that the first customers curtailed are the last restored. For each diarist '
  '(normalised weight *ŵ*_{i}), the model checks whether a core activity was under way during that diarist\'s outage '
  'window; the integral over *q* is evaluated on 400 grid points. Rotating load shedding would produce more people '
  'interrupted, each for a shorter time; the nested assumption therefore yields a lower bound for *H*_{int} '
  'and an upper bound for *D*. Metrics for '
  'activity classes and population groups are obtained by replacing *P*_{k} and *s*_{k} with class- or group-specific '
  'profiles. The groups considered are sex, age (15–44, 45–64, 65+ and 15–64), high solitude (≥8 h alone on the diary '
  'day), single-person households and self-reported disability. Group results use all-days profiles because '
  'day-type-specific group samples are too small.', indent=False)
P('The co-simulation has no clock time. Its warning time was therefore placed at each of 288 clock times (every 5 min), '
  'using all-days profiles, and expected values assume a uniform distribution of warning times. Two alternative '
  'clock-time weightings were also applied: the onset-hour distribution of EAGLE-I outage events in the county, and '
  'the clock-hour distribution of the top 10% load hours in the TVA balancing authority (EIA-930), which represents the '
  'hours when generation and cooling-water constraints are most likely to bind.')

Hd('3.4. Historical benchmark', 2)
P('To judge how large the simulated failure is in practical terms, it was compared with the outages actually '
  'recorded in the county by EAGLE-I at 15-min resolution (Section 2.2.4; Brelsford et al., 2024). Following the '
  'threshold-based event definitions of county-level outage studies (e.g. Do et al., 2023), an outage event is a continuous period with at least 0.25% of customers out; periods '
  'separated by less than 2 h were merged, and only events with a peak of at least 1% (about 4,200 customers) were '
  'retained. For each event, the same metrics were computed from the customer outage share, using the day type of each '
  'calendar date and the first 24 h of each event, and customer-hours were obtained by integrating customers out over '
  'time. The simulated shortfall was converted into equivalent customer-hours and ranked among the historical events:')
EQ('*CH*^{sim} = (ENS / *L*) *C*_{tot},   *κ* = *T*_{loss} / *CH*.', 15)

Hd('3.5. Uncertainty, representativeness and activity weighting', 2)
P('For a given shortfall and warning time, *T*_{loss} and *H*_{int} are weighted sums of the contributions of the '
  'individual diarists. These contributions were computed once for all 288 warning times, and the metrics were then '
  'recomputed for each of the 500 stratified bootstrap replicates of Section 3.2.3. This yields replicate-level 90% '
  'intervals for *T*_{loss}, *H*_{int}, *D*, the ratios of group intensities to that of residents aged 15–64 and the '
  'clock-time ratios. A group difference is interpreted only if the 90% interval of its ratio excludes 1. The ratio '
  'between the most and the least harmful warning time depends on a single 5-min position with very few active '
  'diarists; the ratio between the 90th and 10th percentiles of the clock-time distribution (P90/P10) is therefore '
  'used as the main measure of clock-time dependence.')
P('To test whether the results depend on the small local diary sample, the behaviour model was re-estimated with three '
  'samples drawn from the national ATUS files: the 176 diaries of the Memphis core-based statistical area (a '
  'reproduction check, with age and sex taken from the household roster), the 2,739 diaries of the East South Central '
  'division (Alabama, Kentucky, Mississippi and Tennessee) and all 14,854 diaries of the Census South region. Each '
  'sample was raked to the same Shelby County margins, and the activity classification, the per-minute energy '
  'intensities and the coupling were applied unchanged, so that differences reflect only the timing and composition of '
  'activities.')
P('Finally, Eqs. (11) and (13) count every interrupted activity minute equally. As a robustness check that leaves the '
  'main metrics unchanged, activity weights *w*_{k} replace the unit weights in Eq. (11):', keep=True)
EQ('*T*_{w} = Σ_{t} *a*(*t*) *N* Σ_{k∈A} *w*_{k} *s*_{k}(*m*_{t}) Δ*t*.', 16)
P('Four schemes were applied. (W1) Relative time value multiplied by electricity dependence, following the '
  'time-use logic of production-function studies (Praktiknjo et al., 2011; Shivakumar et al., 2017): relative to work '
  'and study (1.0), screen-based leisure, personal care and other activities receive 0.5, as in US guidance on '
  'personal time (USDOT, 2016), and cooking and housework 0.7, reflecting the replacement logic for household '
  'production; electricity dependence ranges from 0.3 for other light-using activities to 0.9 for '
  'screen-based leisure. (W2) A basic-needs priority with weight 1 for personal care, cooking and work or study and '
  '0.3–0.4 for the other classes. (W3) Daylight-conditioned lighting, in which other light-using activities count only '
  'in the share of days on which the outage minute falls between sunset and sunrise in Memphis. (W4) A bound that '
  'counts only screen-based leisure and work or study. Weights change the level and the clock-time profile of the '
  'impact. How each source of uncertainty is propagated is summarised in Appendix Table A2.', indent=False)

# ====================================================================== 4 Results
Hd('4. Results', 1)
P('The results follow the modelling chain. Section 4.1 describes the cooling-water failure and the resulting supply '
  'shortfall, and Section 4.2 the behaviour-driven electricity use against which it is evaluated. Sections 4.3–4.5 '
  'quantify the household activities interrupted by the passive-response failure in total, by clock time and by '
  'population group (RQ1, RQ2). Section 4.6 places the failure among observed outages (RQ3), and Section 4.7 tests the '
  'robustness of these results. All results in this section refer to PR; the early-warning strategies are treated '
  'separately in Section 5.')
Hd('4.1. From cooling-water shortage to generator failure and supply shortfall', 2)
P('Under PR, the cold-end response follows the sequence of the companion co-simulation. '
  'After the loss of makeup water, the basin level falls steadily from 3.5 m, by about 0.012 m min^{−1}, and reaches '
  'the warning level of 1.30 m after 11,261 s (187.7 min). The AAT estimated at that moment is 25.6 min, and the basin '
  'indeed crosses the 1.0 m low-water boundary 25.6 min later, at 12,796.5 s (Fig. 3a). Once the pump-flow target '
  'drops to zero, circulating flow declines sharply, the condenser saturation temperature rises from its initial '
  '38.98 °C to 54.08 °C, and backpressure reaches the 15 kPa(a) trip threshold at 12,900 s, 1.7 min after the boundary '
  'and 27.3 min after the warning. Until that moment the unit delivers its full 319 MW, so its entire output is lost at '
  'once (Fig. 3b). The healthy units, limited by their up-ramp rates, need 26 min to replace it: the shortfall starts '
  'at 22.2% of county load and decays to zero over 26 min (Fig. 3c), giving an ENS of 62.27 MWh, 0.87% of demand '
  'over the 18,000-s horizon. Fig. 3d shows who is affected for a warning at 19:00: of the 157,800 residents '
  'who lose power at the trip (19:27), about 115,000 are engaged in an in-home electricity-using activity, 60,000 of '
  'them in screen-based leisure and 30,000 in other lit activities, whereas 31,000 are away from home and 12,000 are '
  'asleep or not using appliances.')
FIGURE('Fig3_failure_mechanism.png', '**Fig. 3.** From cooling-water shortage to interrupted household activities under '
       'passive response (PR). (a) Cooling-water basin level; (b) output of the affected unit (solid) and additional '
       'output of the other units above their initial 1,115 MW (dashed); (c) unserved power; (d) residents aged 15+ '
       'without power by activity state, for a warning issued at 19:00 (α = 1). Time is measured from the cooling-water '
       'warning (basin level 1.30 m, *α*_{w} = 0.12); the dotted line in (a) marks the 1.0 m low-water boundary and the '
       'dash-dotted lines the protection trip.')

Hd('4.2. Behaviour-driven residential electricity use', 2)
P('Residents aged 15+ use 5.62 kWh person^{−1} day^{−1} (90% bootstrap interval 5.49–5.75) for in-home '
  'electricity-using activities, 5.63 kWh on weekdays and 5.61 kWh on weekends (Appendix Table A3). Personal care (1.60 kWh), '
  'laundry and housework (1.58 kWh) and cooking (1.19 kWh) account for 77.5% of this energy but only 23.0% of the '
  '8.5 h day^{−1} spent in core activities, because they involve water heating and resistive appliances. Screen-based '
  'leisure takes 44.3% of the time (227 min day^{−1}) but only 15.7% of the energy (0.88 kWh). On '
  'weekdays, demand peaks at 06:22 (666 W person^{−1}), driven by morning hygiene, with a second peak in the late '
  'afternoon (about 17:30–18:00) driven by cooking (Fig. 4a). On weekends, the morning peak shifts to about 10:50 '
  '(Fig. 4b). The weekday morning and evening hourly peaks are of similar size (531 and 568 W person^{−1}), so the '
  'timing of the absolute peak is not robust: across bootstrap replicates it falls either in the early morning or in '
  'the late afternoon, and regional diary samples show a lower morning peak (Section 4.7). The share of residents '
  'engaged in a core activity is highest in the evening (Fig. 4c, d).')
FIGURE('Fig4_behaviour_profile.png', '**Fig. 4.** Minute-resolved behaviour-driven residential electricity demand (a, b) '
       'and share of residents engaged in each core activity (c, d) for Shelby County residents aged 15+, on weekdays '
       '(a, c) and weekends/holidays (b, d). Curves are 15-min circular moving averages (61 min for laundry and '
       'dishwashing).')
P('The model closes with external data. Core plus background layers total 18,535 Wh person^{−1} day^{−1}, matching '
  'RECS (18,533 Wh; 90% CI 18,194–18,871); MLGW metered sales are 3.2% higher. The core layer represents 30.3% of '
  'residential electricity use. The rated-power method of Zhang (2025) yields 4.03 kWh person^{−1} day^{−1}, 28% less, '
  'mainly because rated powers combined with activity durations underestimate water-heating energy. Across the '
  'sensitivity cases, daily energy varies between −6.0% (water-heater standby loss of 20%) and +3.0% (indoor lighting '
  'share of 1.0) (Appendix Table A4). Ten of twelve activity × day-type duration comparisons with national ATUS 2025 '
  'estimates fall within the 90% bootstrap intervals; the exceptions are weekday housework and weekday paid work, '
  'consistent with the higher employment share of the diary sample.')

Hd('4.3. Household activities interrupted by the passive-response failure', 2)
P('Averaged over warning clock times, the PR failure leaves 31,467 person-hours without power. Of these, 38.1% fall '
  'on residents who are asleep or not using appliances and 26.3% on residents who are away from home; the remaining '
  '35.6%, 11,203 person-hours (90% interval 10,065–12,530), are in-home electricity-using activities that are '
  'interrupted (Table 4). These expected values follow directly from ENS. Under a uniform distribution of warning '
  'times, the shortfall is equivalent to every resident losing power for ENS/*L* = 2.6 min, and the expected affected '
  'person-hours, interrupted activity time and forgone energy equal this equivalent outage multiplied by the '
  'population and by the daily totals of Appendix Table A3 (24 h, 8.5 h of core activity and 5.62 kWh per resident). The '
  'forgone behaviour-driven electricity use of 7.37 MWh (4.79–10.20 MWh) is therefore 11.8% of the system ENS, the '
  'share of county load that the behaviour-driven demand of residents aged 15+ represents.')
P('The activity model adds the quantities that do not scale with ENS: how many people are interrupted, for how long '
  'each, at which clock times and in which groups. The failure interrupts the activities of 58,954 residents '
  '(53,331–65,527), about 8% of the population aged 15+. At the moment of the trip, about 158,000 residents lose power '
  'at once, and 56,000 of them are in the middle of an electricity-using activity. A person whose activity is '
  'interrupted loses on average 11.4 min of it (11.3–11.5). Converted to customer-hours, the failure amounts to 18,363 '
  'customer-hours, or 0.61 person-hours of interrupted activity per customer-hour.')
P('For the same reason, the composition of interrupted activity time mirrors daily activity time (Table 5): '
  'screen-based leisure accounts for 44.3%, followed by other lit activities (23.7%), work and study at home (9.0%), '
  'personal care (8.6%), laundry and housework (8.3%) and cooking (6.1%). In energy terms the ranking reverses: personal '
  'care, laundry and housework, and cooking account for 77.5% of forgone energy. Measured by energy, the failure would '
  'thus appear to fall mainly on hygiene and housework; measured by time, it falls mainly on leisure, lit activities '
  'and home working. The number of people interrupted, which is not fixed by daily totals, confirms the time-based '
  'picture: 26,877 residents are interrupted during screen-based leisure and 16,208 during other lit activities, '
  'compared with 6,642 during personal care and 4,433 during cooking.')
TABLE('**Table 4.** Household activity impacts of the passive-response (PR) failure.',
      ['Metric', 'Expected value over clock times (90% CI)', 'Range over warning clock times'], [
          ['ENS (MWh)', '62.27', '—'],
          ['Peak residents without power', '157,808', '—'],
          ['Affected person-hours, *A*_{ph}', '31,467', '—'],
          ['*E*_{loss} (MWh)', '7.37 (4.79–10.20)', '0.38–18.3'],
          ['*T*_{loss} (person-h)', '11,203 (10,065–12,530)', '267–24,168'],
          ['*H*_{int} (persons)', '58,954 (53,331–65,527)', '1,332–125,977'],
          ['*D*, interrupted activity per person interrupted (min)', '11.4 (11.3–11.5)', '5.5–12.2'],
          ['Equivalent customer-hours, *CH*^{sim}', '18,363', '—'],
          ['*κ* = *T*_{loss} / *CH* (person-h per customer-h)', '0.61', '0.01–1.32'],
      ], widths=[6.6, 5.0, 4.4], size=9.5,
      note='Uniform distribution of the warning clock time (288 positions at 5-min spacing); α = 1. Values in parentheses '
           'are 90% bootstrap intervals: replicate-level for *T*_{loss}, *H*_{int} and *D* (Section 3.5); pointwise envelope '
           'of the minute-level demand band, including RECS replicate error, for *E*_{loss}. *H*_{int} assumes nested load '
           'shedding and is a lower bound.')
TABLE('**Table 5.** Interrupted activity time and people interrupted by activity class in the PR failure (expected values).',
      ['Activity class', '*T*_{loss} (person-h)', 'Share of *T*_{loss} (%)', '*E*_{loss} (MWh)', 'Share of *E*_{loss} (%)', '*H*_{int} (persons)'], [
          ['1 Personal care', '968', '8.6', '2.09', '28.4', '6,642'],
          ['2 Cooking', '686', '6.1', '1.55', '21.1', '4,433'],
          ['3 Laundry and housework', '927', '8.3', '2.07', '28.1', '5,741'],
          ['4 Screen-based leisure', '4,959', '44.3', '1.15', '15.7', '26,877'],
          ['5 Work/study at home', '1,004', '9.0', '0.21', '2.8', '5,450'],
          ['6 Other lit activities', '2,658', '23.7', '0.30', '4.0', '16,208'],
          ['All core activities', '11,203', '100', '7.37', '100', '58,954'],
      ], widths=[4.6, 2.3, 2.3, 2.2, 2.3, 2.3], size=9,
      note='Under a uniform distribution of warning times, the shares of *T*_{loss} and *E*_{loss} equal the time and energy '
           'shares of Table A3. *H*_{int} of the classes do not sum to the total because one person can be interrupted in '
           'more than one activity.')

Hd('4.4. Clock time of the failure', 2)
P('The clock time of the failure is decisive (Fig. 5a; Appendix Table A5). A failure warned at 19:45 interrupts 24,168 '
  'person-hours, one warned at 01:50 only 267. The ratio of 91 between these extremes is statistically fragile because '
  'it rests on the few diarists active in the small hours (90% bootstrap interval 46–475). The ratio between the 90th '
  'and 10th percentiles of the clock-time distribution is more robust, at 24.8 (16.3–40.7). The most harmful warning '
  'time lies between 17:40 and 19:50 in 90% of the replicates and in the evening (17:00–22:00) in all of them. By people '
  'interrupted, a failure warned at 20:00 affects 125,977 people and one warned at 02:10 1,332 (P90/P10 = 21.5). For a warning at 19:00, '
  'the case shown in Fig. 3d, 23,042 person-hours and 116,832 people are affected. Averaged over warning periods, PR '
  'interrupts 7,900 people at night (00:00–05:00), 56,200 in the morning (05:00–09:00), 68,200 during the day '
  '(09:00–17:00) and 108,200 in the evening (17:00–22:00).')
P('Forgone energy does not follow the same pattern. It peaks for warnings at about 05:50, when hot-water-intensive '
  'morning hygiene dominates, and is almost as high for morning as for evening warnings (10.3 and 10.6 MWh), whereas '
  'interrupted activity time is twice as high in the evening as in the morning (Appendix Table A5). The hours of largest energy '
  'loss and of largest human impact therefore do not coincide. The activity composition also changes with clock time '
  '(Fig. 5b): personal care dominates for warnings between 03:00 and 06:00, laundry, housework and home working gain '
  'weight between 07:00 and 14:00, cooking peaks at 16:00–17:00, and screen-based leisure accounts for 50–75% of '
  'interrupted time between 17:00 and 23:00. Interruption per person interrupted is shortest at night (10.0 min) and '
  'longest during the day (11.6 min). Weighting warning times by the onset hours of observed outages or by TVA '
  'high-load hours raises expected *T*_{loss} by 14% and 33% (Appendix Table A6).')
FIGURE('Fig5_PR_impact.png', '**Fig. 5.** Household activities interrupted by the passive-response (PR) failure as a '
       'function of the warning clock time. (a) Interrupted activity time with 90% bootstrap interval, number of people '
       'interrupted and forgone activity energy (right axis); shading marks the morning (05:00–09:00) and evening '
       '(17:00–22:00) periods. (b) Composition of interrupted activity time by activity class.')

Hd('4.5. Population groups', 2)
P('Per affected person-hour, residents lose on average 21.4 min of in-home electricity-using activity in the PR failure '
  '(Fig. 6a; Appendix Table A7). Residents aged 65+ lose 26.5 min and those living alone 26.9 min, compared with 20.2 min for '
  'residents aged 15–64; the ratios of 1.31 and 1.34 have 90% bootstrap intervals of 1.10–1.55 and 1.09–1.57. '
  'Residents who spend at least 8 h alone lose 32.2 min (ratio 1.60; 1.40–1.82). The ten diarists reporting a '
  'disability lose 36.8 min (1.82; 1.46–2.26); although this interval excludes 1, a ratio based on ten diaries is '
  'reported for description only. Differences by sex are not robust: men lose more than women in the local diaries, '
  'but the order reverses with regional diaries (Section 4.7). The groups with higher ratios spend more of the day at '
  'home and awake. The gap is largest for daytime failures (Fig. 6b): for warnings between 10:00 and 14:00, residents '
  'aged 65+ lose 26–37 min per affected hour, high-solitude residents 41–47 min and people with disabilities 45–50 min, '
  'compared with 22–24 min for the population as a whole. For a warning at 19:00, most groups lose 42–53 min.')
FIGURE('Fig6_population_groups.png', '**Fig. 6.** Interrupted in-home electricity-using activity per affected '
       'person-hour by population group in the PR failure: (a) expected values over warning clock times (dotted line: '
       'overall population); (b) by warning clock time. The disability group is based on ten diaries and is descriptive '
       'only.')

Hd('4.6. The failure in the context of historical outages', 2)
P('Of the 431 outage events recorded in the county between November 2014 and December 2025 (Section 2.1), 267 lasted '
  'less than 6 h. Only four of them, all multi-day storms lasting at least five days, reached a '
  'higher peak share of customers out than the 22.2% of the PR failure. Converted to customer-hours, however, the PR '
  'failure (18,363 customer-hours) ranks only 164th, and 172nd by interrupted activity time, because it is short '
  '(Fig. 7a). By the number of people interrupted, it ranks 6th, exceeded only by five multi-day storms and ice storms '
  '(Fig. 7b). The closest observed analogue is an unannounced 30-min outage on a weekday morning in February 2025, which '
  'peaked at 17.3% of customers and interrupted the activities of about 42,000 residents (rank 14). The ratio of '
  'interrupted activity to customer-hours of the PR failure (*κ* = 0.61) is close to the historical median (0.59). This '
  'is a consistency check rather than a validation: both values derive from the same activity profiles and differ only '
  'in the outage shapes, so the agreement shows only that simulated and observed events are placed on a compatible '
  'scale. For historical outages shorter than 6 h, the rank correlation between customer-hours and people interrupted '
  'is only 0.38–0.46 (Spearman), confirming that customer-based metrics are a poor guide to the breadth of disruption '
  'caused by short, sudden events such as generator failures.')
FIGURE('Fig7_historical_benchmark.png', '**Fig. 7.** The simulated PR failure among 431 historical outages in Shelby '
       'County (2014–2025). (a) Interrupted activity time and (b) number of people interrupted versus customer-hours '
       '(first 24 h of each historical event). Star: expected value of the PR failure; bars: range between the least and '
       'most harmful warning times.')

Hd('4.7. Robustness and representativeness', 2)
P('**Sampling uncertainty.** Sampling error affects the levels of the impact metrics moderately. The 90% intervals of '
  '*T*_{loss} and *H*_{int} extend 10–12% on either side of the point estimates, whereas *D* varies by less than 1% '
  '(Table 4). The clock-time contrast is the least precise result (P90/P10 16.3–40.7; Section 4.4), but the evening '
  'remains the most harmful period in every replicate.', indent=False)
P('**Curtailment share.** With α = 0.8 and 1.25, all PR metrics change in proportion, by −20% and +25%; *T*_{loss}, '
  'for example, becomes 8,962 and 14,003 person-hours.', indent=False)
P('**Activity weighting.** Activity weights change the level of the impact but hardly its timing (Appendix Table A8). The expected PR impact ranges from 38% to 86% of its '
  'equal-weight value. The most harmful warning time is 19:20–20:10 under four schemes and 17:15 under the basic-needs '
  'scheme, which emphasises dinner preparation; the least harmful is 01:45–02:40 under all schemes. The rank '
  'correlation of the clock-time profile with the equal-weight profile is 0.94–0.97. Restricting lighting dependence to '
  'darkness lowers the expected impact by 14.5% but leaves the timing pattern intact.', indent=False)
P('**Diary sample.** Replacing the 176 local diaries with larger regional samples changes the behaviour profile but hardly the impact '
  'metrics (Appendix Table A9). The roster-based Memphis sample reproduces the main results to within 0.3%. With 2,739 East '
  'South Central and 14,854 South-region diaries, expected *T*_{loss} and *H*_{int} are 0.1–2.8% higher and *D* changes '
  'by less than 0.2%. The clock-time profile remains highly correlated with the local profile (Pearson *r* = 0.98–0.99), '
  'and the most harmful warning time remains 19:15–19:50. The clock-time contrast is smaller, however: P90/P10 falls '
  'from 24.8 to 15–17 and the ratio between extremes from 91 to 26–27, because the larger samples contain more '
  'night-time activity. The local clock-time contrast is therefore an upper estimate, although it remains above an '
  'order of magnitude. Group ratios are consistent for residents aged 65+ (1.31 locally; 1.33–1.37 regionally) and for '
  'high-solitude residents (1.60; 1.41–1.48), whereas those for residents living alone (1.34; 1.14–1.16) and for people '
  'with disabilities (1.82; 1.39–1.48) are smaller in the regional samples, and the sex difference changes sign. The '
  'behaviour profile differs most in its peaks and level. The regional samples have a lower weekday morning peak '
  '(326–358 versus 531 W person^{−1} as hourly mean) and a higher core-layer energy (6.45–6.50 versus 5.62 kWh '
  'person^{−1} day^{−1}), because the per-minute energy intensities were held at the values derived from the local '
  'diaries (Eq. 8); re-deriving them would restore the RECS totals. These differences affect *E*_{loss} but not the '
  'activity-based metrics.', indent=False)


# ====================================================================== 5 Extension
Hd('5. Extension: early-warning strategies in terms of household activities', 1)
P('Sections 3 and 4 analysed the failure that occurs when the cooling-water warning is not acted upon. The companion '
  'study developed two early-warning strategies that avoid this failure and evaluated them by ENS. This section '
  're-evaluates them with the household metrics of Section 3.3, applied without modification, and reports only what '
  'the comparison with PR adds: Section 5.1 summarises the strategies and the comparison metrics, Section 5.2 their '
  'grid-level response and Section 5.3 the household activities they still interrupt.', keep=True)

Hd('5.1. Strategies and comparison metrics', 2)
P('Both strategies act on the warning of Section 3.1.2 through water-constrained proactive dispatch. A nodal DC optimal '
  'power flow (DC-OPF) is solved as a linear programme on time knots at most 60 s apart, from the decision time to the '
  'end of the horizon:', keep=True)
EQ('min *J* = *c*_{shed} ENS + *ρ* Σ_{i} *c̃*_{i} *E*_{i},', 17)
P('subject to nodal power balance with load shedding, DC branch flows within thermal limits, capacity bounds, '
  'non-decreasing output of the healthy units with an up-ramp limit of 0.007 *P*_{rated} min^{−1}, and non-increasing '
  'output of the affected unit *F*. ENS is the shed energy and *E*_{i} the energy generated by unit *i*; *c̃*_{i} are '
  'normalised relative dispatch weights, not monetary costs, *c*_{shed} = 1, and *ρ* = 0.20 is the weight selected for '
  'the Shelby case. The cooling-water constraint links dispatch to the basin. Water loss is approximated as affine in '
  'the output of unit *F*, and the cumulative loss until a planned shutdown may not exceed the remaining usable volume:',
  indent=False, keep=True)
EQ('Σ_{k=k_a}^{K_stop−1} *q̃*_{loss}(*P*_{F,k}) Δ*t*_{k} ≤ *V*(*t*_{a}) − *V*_{prot},   *P*_{F,k} = 0 for *t*_{k} ≥ *t*_{stop} = *t*_{a} + AAT(*t*_{a}).', 18)
P('Every schedule is replayed through the nonlinear cold-end model at 1-s resolution, and ENS is evaluated over the '
  'full 18,000-s horizon. The two strategies differ in how often the schedule is updated (Table 6; Fig. 8a, b):',
  indent=False, keep=True)
BUL(['**Static proactive dispatch (SPD).** A single schedule is optimised at the warning (Eqs. 17 and 18) and executed '
     'open-loop. The affected unit is ramped down at about 12 MW min^{−1} while the healthy units ramp up in parallel, '
     'and it is shut down at the planned time *t*_{a} + AAT, 25.6 min after the warning.',
     '**Dynamic proactive dispatch (DPD).** Starting from the same schedule, the plan is re-optimised every 60 s with the '
     'updated basin volume, loss rate and AAT (51 updates). Because every reduction in output extends the AAT, the unit '
     'is ramped down more slowly (about 5.2 MW min^{−1}) and shut down 51.7 min after the warning.'])
P('In both strategies, a small residual shortfall arises in the last minutes before shutdown, when the final block of '
  'output is removed faster than the healthy units, limited by their up-ramp rates, can follow. These residual dips '
  '(at most 25.8 MW for a few minutes) are of the size that frequency-response and regulating reserves are designed to '
  'absorb, so under the system boundary of Section 3.1.3 their household impacts are upper bounds.', indent=False)
P('The benefit of strategy *s* ∈ {SPD, DPD} is expressed as the reduction of metric *X* relative to PR,', keep=True)
EQ('*R*_{X} = 1 − *X*_{s} / *X*_{PR},   *X* ∈ {ENS, *E*_{loss}, *T*_{loss}, *H*_{int}, *V*},', 19)
P('computed for expected values and for each clock time, with replicate-level bootstrap intervals (Section 3.5). '
  'Under a uniform clock-time distribution, Eqs. (10)–(12) imply that the expectations of *E*_{loss}, *T*_{loss} and '
  '*A*_{ph} are proportional to Σ_{t} *a*(*t*), and hence to ENS. Their expected reductions therefore equal the ENS '
  'reduction *by construction*; the same holds for any activity weights in Eq. (16) and any value of α. The informative '
  'comparison comes from quantities that are non-linear in *a*(*t*): *H*_{int}, which counts people rather than '
  'person-minutes, and the duration weighting described next.', indent=False)
P('Eq. (11) assumes that disruption accumulates linearly with the duration of an interruption, so that ten '
  'interruptions of 1 min count as much as one of 10 min. Survey evidence suggests otherwise: each interruption '
  'carries a fixed disruption (devices must be reset, cooking or washing restarted, interrupted tasks resumed), and '
  'further minutes add progressively less. This matters little for PR but is central for the brief residual '
  'shortfalls, and was therefore tested at the customer level. Under the nested order of Section 3.3, a customer with '
  'priority *q* is without power for *d*(*q*) = Σ_{t} **1**[*a*(*t*) > *q*] Δ*t* minutes, in a single spell because the '
  'shortfall is unimodal. For the *C*_{res} = 385,014 residential customers, the duration-weighted disruption index is',
  keep=True)
EQ('*V* = *C*_{res} ∫_{0}^{1} *φ*(*d*(*q*)) d*q*,', 20)
P('where *φ*(*d*) is the relative disruption of one interruption of duration *d*, normalised so that a 2-h '
  'interruption equals 1; *V* is thus expressed in two-hour interruption equivalents. Only the *shape* of *φ* is '
  'taken from the residential function of ICE Calculator 2, the most recent national survey of interruption impacts '
  '(4,156 validated responses; Larsen et al., 2026). Its momentary (up to 5 min) and 2-h values imply that a '
  'momentary interruption carries 17% of the disruption of a 2-h one; *φ* was interpolated log-linearly between '
  'these points (*φ* ∝ *d*^{0.56}) and held constant below 5 min. Three alternative shapes were tested: the '
  'momentary value placed at 2.5 min, the Phase 1 survey values, and a fixed-plus-linear function through the same '
  'two points. Because the reductions *R*_{X} are ratios, they do not depend on the normalisation, and the monetary '
  'level of the survey is not used. The survey function does not distinguish time of day or advance notice and was '
  'therefore not used to derive activity weights.', indent=False)
P('Two qualifications from the companion study apply to all comparisons in this section. First, the strategies are '
  'combined warning-and-dispatch policies; the comparison with PR does not isolate the value of the warning '
  'information itself. Second, the dispatch model does not enforce a technical minimum output. The affected unit '
  'spends 559 s (SPD) and 1,755 s (DPD) at positive output below 40% of its capacity, a diagnostic threshold rather '
  'than a modelled constraint. If such a minimum had to be respected, the final part of the ramp-down would be '
  'replaced by an earlier shutdown step, and the residual shortfalls, particularly under DPD, could be larger than '
  'those analysed here.', indent=False)

Hd('5.2. Generator response and supply shortfall', 2)
P('Both strategies replace the protection trip by a controlled shutdown (Fig. 8a). SPD ramps the affected unit down '
  'from the moment of the warning, which reduces heat rejection and water loss. The basin level therefore falls more '
  'slowly, and the unit is shut down at the planned time, 25.6 min after the warning, with 1.10 m of water remaining. '
  'The healthy units follow almost in step, and the shortfall is limited to a 6-min dip with a peak of 25.8 MW. DPD '
  'updates its plan 51 times, ramps the unit down more slowly and keeps it running for 51.7 min, until the basin '
  'reaches 1.0 m. Its residual shortfall peaks at 4.1 MW and lasts 3 min (Fig. 8b). ENS falls from 62.27 MWh under PR '
  'to 0.811 MWh under SPD and 0.104 MWh under DPD, reductions of 98.70% and 99.83% (Table 6). DPD also delays the '
  'residual shortfall by about 24 min relative to PR (onset 51.0 instead of 27.3 min after the warning), which matters '
  'for the activities affected (Section 5.3).')
TABLE('**Table 6.** Grid-level response and household activity impacts of PR and the early-warning strategies SPD and DPD (expected values over warning clock times).',
      ['Metric', 'PR (passive)', 'SPD (early warning)', 'DPD (early warning)', '*R* SPD / DPD (%)'], [
          ['***Grid level (co-simulation)***', '', '', '', ''],
          ['Action after warning', 'None (setpoint held)', 'One DC-OPF schedule', 'DC-OPF replanned every 60 s', '—'],
          ['Unit offline, min after warning', '27.3 (trip)', '25.6 (shutdown)', '51.7 (shutdown)', '—'],
          ['Basin level when unit goes offline (m)', '1.00', '1.10', '1.00', '—'],
          ['Ramp-down of affected unit (MW min^{−1})', 'Instantaneous', '≈12', '≈5.2', '—'],
          ['Onset / duration of shortfall (min)', '27.3 / 26', '25.0 / 6', '51.0 / 3', '—'],
          ['Peak unserved power, MW (% of load)', '319 (22.2)', '25.8 (1.8)', '4.1 (0.29)', '91.9 / 98.7'],
          ['ENS (MWh)', '62.27', '0.811', '0.104', '98.70 / 99.83'],
          ['***Household level***', '', '', '', ''],
          ['*T*_{loss} (person-h)^{a}', '11,203', '146 (131–163)', '18.6 (16.7–20.8)', '98.70 / 99.83'],
          ['*H*_{int} (persons)', '58,954', '3,810 (3,425–4,260)', '605 (543–676)', '93.54 / 98.97'],
          ['*R* for *H*_{int}, range over clock times (%)', '—', '92.44–98.74', '95.34–99.74', '—'],
          ['*D* (min per person interrupted)', '11.4', '2.30', '1.85', '—'],
          ['Peak residents without power', '157,808', '10,667', '1,696', '93.24 / 98.93'],
          ['Customers interrupted', '83,856', '5,660', '886', '93.25 / 98.94'],
          ['Customers interrupted for ≤5 min (%)', '21.9', '89.8', '100', '—'],
          ['Mean interruption per customer (min)', '12.0', '2.3', '1.9', '—'],
          ['*V*, central shape (two-hour equivalents)', '22,695', '962', '149', '95.76 / 99.35'],
          ['*V*, range across four shapes', '18,292–27,771', '839–1,030', '128–152', '95.41–96.29 / 99.30–99.45'],
          ['*V* per customer interrupted', '0.27', '0.17', '0.17', '—'],
          ['Rank among 431 historical outages by *H*_{int}', '6', '323', '422', '—'],
      ], widths=[5.2, 2.6, 2.7, 2.7, 2.8], size=8.5,
      note='Ramp rates are medians over the ramping period; county load is constant at 1,434 MW. ^{a} Reductions of '
           '*T*_{loss}, *E*_{loss} and *A*_{ph} equal the ENS reductions by construction (Section 5.1). Values in '
           'parentheses are replicate-level 90% bootstrap intervals; α = 1. *V* is dimensionless (a 2-h interruption of '
           'one customer = 1); *C*_{res} = 385,014.')

Hd('5.3. Household activities interrupted after early warning', 2)
P('Interrupted activity time falls in the same proportions as ENS, from 11,203 to 146 and 18.6 person-hours, as it must '
  'by construction (Section 5.1). The number of people interrupted falls less: from 58,954 to 3,810 under SPD and 605 '
  'under DPD, reductions of 93.54% and 98.97% (90% intervals 93.50–93.58% and 98.97–98.98%) (Table 6; Fig. 8f). '
  'Relative to PR, SPD thus leaves 1.3% of the ENS but 6.5% of the people interrupted, five times more than ENS alone '
  'would suggest; for DPD the ratio is about six (0.17% versus 1.03%). Because all strategies are evaluated with the '
  'same re-weighted diaries, the reductions are far more precise than the levels. The reason for the gap is visible in '
  'Fig. 8c. The early-warning strategies do not merely scale the PR shortfall down; they turn a deep, 26-min shortfall '
  'into a shallow, few-minute dip. Thousands of residents still experience an interruption, but a brief one: '
  'interrupted activity per person interrupted falls from 11.4 min under PR to 2.3 min under SPD and 1.9 min under DPD, '
  'and 90% of the customers interrupted under SPD and all of those under DPD lose power for at most 5 min.')
P('The duration weighting of Eq. (20) leads to the same conclusion. Under PR, about 83,900 residential customers lose '
  'power, for 12.0 min on average; under SPD and DPD, 5,660 and 890 customers lose power for 2.3 and 1.9 min. With the '
  'central shape, the PR failure corresponds to about 22,700 two-hour interruption equivalents, SPD to 962 and DPD to '
  '149, reductions of 95.8% and 99.35% that lie between those in ENS and in people interrupted and differ by less than '
  'one percentage point across shapes (95.4–96.3% and 99.30–99.45%). The reason is the fixed disruption of each '
  'interruption: a residual interruption of about 2 min carries 0.17 two-hour equivalents per customer, 63% of the 0.27 '
  'of a PR interruption that lasts five times longer. The residual disruption under SPD is therefore 4.2% of that under '
  'PR rather than the 1.3% implied by ENS, 3.3 times larger; under DPD it is 0.65% instead of 0.17%, 3.9 times larger. '
  'DPD still reduces the disruption of SPD by 84.6%.')
P('The benefit varies with clock time within narrow bounds (Fig. 8d, e). Across the 288 warning times, the reductions '
  'in people interrupted range from 92.44% to 98.74% (SPD) and from 95.34% to 99.74% (DPD), and the evening remains the '
  'most harmful period after early warning: an evening DPD failure (warning at 19:00; 1,276 people interrupted) is of '
  'the same order of magnitude as a night-time PR failure (7,900 people on average between 00:00 and 05:00, and 1,332 '
  'at the most favourable time). The timing of the residual shortfall itself matters. Because DPD shifts the shortfall '
  'about 24 min later than PR, its impact can be smaller or larger than a PR outcome scaled down by the ENS ratio: for a '
  'warning at 23:25, the shortfall slips past midnight and the DPD impact is 0.45 times the scaled value; for a warning '
  'at 02:15, it is delayed to 03:06, when early risers start their morning hygiene, and the impact is 2.33 times the '
  'scaled value.')
P('Early warning reduces the people interrupted in every activity class, by 93.7–94.9% under SPD and 99.0–99.2% under '
  'DPD, least for screen-based leisure and work or study at home, the activities most often under way in the evening. '
  'The interrupted activity per affected person-hour of every population group changes by less than 0.5 min, so early '
  'warning reduces the exposure of all groups in the same proportion but does not narrow the relative disadvantage of '
  'older and isolated residents. Among the historical outages, SPD and DPD fall below every event by customer-hours, '
  'but rank 323rd and 422nd by people interrupted (Table 6). The reductions are insensitive to the residential '
  'curtailment share α, which scales all strategies alike, to the clock-time weighting (changes below 0.02 percentage '
  'points; Appendix Table A6) and to the diary sample (changes below 0.02 percentage points with regional diaries; '
  'Appendix Table A9). They inherit the two qualifications of Section 5.1: they compare combined warning-and-dispatch '
  'policies with PR, and the advantage of DPD over SPD rests on a longer period of deep part-load operation that a '
  'technical minimum output could curtail.')
FIGURE('Fig8_early_warning_comparison.png', '**Fig. 8.** Re-evaluation of the early-warning strategies of the companion '
       'study (extension). Grid level: (a) output of the affected unit and (b) unserved power (log scale) under PR, SPD '
       'and DPD; dash-dotted lines mark the times at which the unit goes offline. Household level: (c) residents engaged '
       'in an electricity-using activity who are without power, for a warning at 19:00 (log scale; α = 1); (d) number '
       'of people interrupted as a function of the warning clock time; (e) residual impact of SPD and DPD as a '
       'percentage of PR at each clock time, with the ENS ratio dotted; (f) expected metrics as a percentage of PR, '
       'where *V* is the duration-weighted disruption index (central shape) and *D* the interrupted activity per person '
       'interrupted; for *T*_{loss}*, the expected reduction equals that of ENS by construction (Section 5.1).')

# ====================================================================== 6 Discussion
Hd('6. Discussion', 1)
P('The discussion first sets the main findings against related evidence (Table 7) and then turns to their '
  'implications for impact metrics, the timing and distribution of disruption, and early warning, before addressing '
  'limitations and transferability.', keep=True)
TABLE('**Table 7.** Main findings, related evidence and implications.',
      ['Finding', 'Evidence in this study', 'Related evidence', 'Implication'], [
          ['Customer-based metrics understate the breadth of sudden failures',
           'PR ranks 164th of 431 events by customer-hours but 6th by people interrupted; for outages <6 h, Spearman ρ = 0.38–0.46',
           'Standard indices count customers and customer-minutes, not the activities under way (IEEE, 2022)',
           'Report *H*_{int} and *D* alongside ENS and customer-hours'],
          ['Clock time dominates the impact',
           'P90/P10 of 15–25 across warning times; evening most harmful in every replicate; forgone energy peaks in the early morning',
           'Household interruption costs highest on weekday evenings (de Nooij et al., 2007); evening peaks of active occupancy (Richardson et al., 2010)',
           'Weight risk assessments by clock time; avoid the evening when curtailment can be scheduled'],
          ['Unequal intensity at equal exposure',
           'Residents aged 65+, living alone or alone ≥8 h lose 1.3–1.6 times more activity per affected hour',
           'Outages concentrate in socially vulnerable areas (Do et al., 2023; Ganz et al., 2023); heavier burdens with disability (Peterson et al., 2024)',
           'Target notification at groups at home, especially for daytime events'],
          ['Early warning helps less than ENS suggests',
           'People interrupted fall by 93.5% and 99.0%, ENS by 98.7% and 99.8%; duration-weighted residual 3.3–3.9 times the ENS-implied value',
           'Each interruption carries a fixed disruption; a momentary one 17% of a 2-h one (Larsen et al., 2026)',
           'Add people-based objectives to shutdown optimisation'],
          ['Residual interruptions fall below reporting thresholds',
           '90% (SPD) and 100% (DPD) of interrupted customers lose power for at most 5 min',
           'Interruptions of ≤5 min are momentary and excluded from SAIFI and SAIDI (IEEE, 2022)',
           'Evaluate early warning with momentary or people-based metrics'],
      ], widths=[3.4, 4.6, 4.6, 3.4], size=8.5)

Hd('6.1. What power-system metrics miss', 2)
P('Averaged over the time of day, interrupted activity time, forgone activity energy and affected person-hours are '
  'proportional to ENS by construction, so ENS is a sufficient yardstick for the total amount of activity interrupted. '
  'Three features of the disruption are, however, invisible to system metrics. The first is its breadth. By '
  'customer-hours, the PR failure looks like a mid-sized outage; by people interrupted, it would be the sixth-largest '
  'event in eleven years, and for short historical outages customer-hours and people interrupted are only weakly '
  'correlated. Utility reliability reporting already counts customers interrupted and, through indices such as CELID, '
  'customers with long interruptions (IEEE, 2022), but none of these indices asks what the customers were doing. '
  'Sudden generation-side failures, which are deep and short, are exactly the kind of event that customer-hours '
  'underrate. The second is its timing. Forgone energy peaks for early-morning failures, when water heating dominates, '
  'whereas interrupted activity peaks in the evening, so energy-based metrics point to the wrong hours. The third is its '
  'composition. Screen-based leisure, lit activities and home working dominate interrupted time, whereas water heating '
  'and appliances dominate forgone energy. Reporting the number of people interrupted and the interruption per person '
  '(*D*) alongside ENS would make these features explicit. The specific numbers belong to this co-simulation case; what '
  'generalises is that the impact on daily life depends on the clock time and the shape of a shortfall, not on its '
  'energy alone.')

Hd('6.2. Timing and equity', 2)
P('The impact of the same failure varies by a factor of 15–25 between the 10th and 90th percentile warning times; the '
  'local diaries give the upper end of this range and regional diaries the lower end. The evening peak agrees with '
  'production-function estimates for the Netherlands, in which household interruption costs are highest on weekday '
  'evenings (de Nooij et al., 2007), and with the evening peak of active occupancy in time-use demand models '
  '(Richardson et al., 2010; Torriti, 2014). The present results locate this peak at minute resolution and show that it '
  'arises from leisure, lighting and home working rather than from energy-intensive end uses. Two consequences follow. '
  'For risk assessment, the hours when generation and cooling-water constraints are most likely to bind overlap with '
  'the hours of greatest disruption: weighting warning times by the TVA high-load hours raises the expected impact by '
  '33% (Appendix Table A6). For operations, where a curtailment can be scheduled, as in rotating outages, it should '
  'avoid the evening activity peak (17:00–22:00) and the early-morning hygiene peak.')
P('Older residents and residents who spend most of the day alone lose 1.3–1.6 times more activity time per affected '
  'hour than working-age residents; the bootstrap intervals exclude parity, and similar ratios are obtained with '
  'regional diaries. The ratio for people with disabilities points in the same direction (1.4–1.8) but rests on ten '
  'local diaries and is descriptive only. The gap is largest for daytime failures. This complements county-level '
  'findings that outages concentrate in socially vulnerable areas (Do et al., 2023; Flores et al., 2023; Ganz et al., '
  '2023): even at equal exposure, these groups experience more intense disruption because of when they are at home. '
  'Post-event surveys after Winter Storm Uri similarly found heavier burdens in households with disabilities '
  '(Peterson et al., 2024). Targeted notification of these groups is most useful for daytime events, whereas evening '
  'events affect the whole population.')

Hd('6.3. Implications for early warning (extension)', 2)
P('The extension shows that the early-warning strategies of the companion study retain most, but not all, of their '
  'grid-level benefit in household terms (Section 5.3). The warning gives about 27 min before the protection trip, '
  'enough to take the unit offline in a controlled manner, so cooling-water monitoring and early warning for exposed '
  'thermoelectric units are justified on social as well as technical grounds (van Vliet et al., 2016; Miara et al., '
  '2017). What ENS hides is the shape of the residual shortfall: because it is brief but wide, and because every '
  'interruption carries a fixed disruption, an ENS-based evaluation overstates the benefit of early warning for '
  'people. Standard reliability indices would hide the residual disruption altogether, because almost all residual '
  'interruptions last 5 min or less, count as momentary and are excluded from SAIFI and SAIDI (IEEE, 2022), although '
  'they still interrupt the activities of several thousand residents.')
P('Three design implications follow. First, the residual shortfall arises in the last minutes before shutdown, when the '
  'final block of output is removed faster than the healthy units can follow. Coordinating this final ramp with the '
  'ramp-up of the other units, an objective that ENS-based optimisation has little reason to pursue, could remove much '
  'of the remaining exposure, within the limits set by the technical minimum output that the current dispatch model '
  'does not enforce (Section 5.1). Second, timing matters as much as strategy: a shift of a few tens of minutes can '
  'halve or double the residual impact of DPD, and communicating planned curtailments would let residents finish '
  'cooking or postpone laundry. Third, the number of people interrupted and the duration-weighted index can be added '
  'to the shutdown objective, subject to basin and thermal limits, without changing the structure of the dispatch '
  'model. Such shortfalls reach customers only when reserves and imports are exhausted (Section 3.1.3), but that this '
  'can happen in the region is shown by Winter Storm Elliott in December 2022, when TVA ordered rotating outages that '
  'left up to 19.9% of Shelby County customers without power (FERC et al., 2023).')

Hd('6.4. Limitations', 2)
BUL(['**Single co-simulation case.** The analysis rests on one unit, one basin and a constant county load of 1,434 MW. '
     'The cold end follows a generic template that is not calibrated to a specific plant, and the dispatch model is a '
     'lossless DC formulation without a technical minimum output or communication delays (Appendix Table A1). Results for other '
     'units, fleets or load-dependent dispatch may differ, and the precise reductions (for example 93.5% of people '
     'interrupted under SPD) are specific to this case. The contrast between the proportional reduction of activity '
     'time and the less-than-proportional reduction of people interrupted follows from the shape of the shortfall and '
     'should be general.',
     '**System boundary.** Imports from the wider TVA system and operating reserves, which would normally cover the loss '
     'of a 319 MW unit, are not represented. The impacts are therefore conditional on a supply area that cannot draw on '
     'reserves, as during Winter Storm Elliott, and are upper bounds for normal operating conditions. For the brief '
     'residual dips of SPD and DPD, which reserves are designed to absorb, they are upper bounds in almost all '
     'conditions, so the benefit of early warning is, if anything, understated.',
     '**Clock time and season.** The co-simulation has no calendar time. The warning was placed at all clock times with '
     'uniform weights, and behaviour was described with all-days profiles. Cooling-water shortages are most likely '
     'during hot, dry periods, when space cooling matters most and activity patterns may differ from the annual average.',
     '**Scope of impacts.** The core layer excludes space conditioning, refrigeration and medical devices, whose loss '
     'drives most health risks during heat waves (Casey et al., 2020; Stone et al., 2023). The metrics therefore '
     'measure disruption of daily activities, not health or welfare outcomes, and are conservative for summer events. '
     'For the durations simulated here (at most 26 min, about 2 min per interrupted customer with early warning), indoor '
     'temperatures are unlikely to become hazardous: smart-thermostat data indicate that most homes tolerate outages of '
     'up to about 2 h in heat waves (Wang et al., 2021). The omission matters more for longer or repeated events.',
     '**Weighting.** The main metrics weight every activity minute equally. Alternative activity weights change levels '
     'but not the expected reductions. The duration weighting borrows only the shape of a national survey function that '
     'did not include TVA or MLGW customers and does not distinguish time of day; a local survey linking reported '
     'impacts to the activities under way would allow activity and duration weights to be estimated directly. Monetary '
     'valuation is outside the scope of this study.',
     '**Allocation of the shortfall.** Residential customers are assumed to be curtailed in proportion to the system '
     'shortfall (α = 1), and *H*_{int} relies on a nested load-shedding order, which makes it a lower bound; rotating '
     'shedding would increase the number of people interrupted. All metrics scale in proportion to α, so the '
     'reductions are unaffected.',
     '**Behaviour model.** The model rests on 176 local diaries describing routine days. Replicate-level bootstrap '
     'intervals are reported, and re-estimation with 14,854 South-region diaries changes the impact metrics by less '
     'than 3% but reduces the clock-time contrast and some group ratios (Section 4.7). Results for small groups, such '
     'as people with disabilities, are descriptive only. For shortfalls of a few minutes, behavioural adaptation is '
     'limited (Rubin and Rogers, 2019), but catch-up of interrupted activities after restoration is not modelled.'])

Hd('6.5. Transferability', 2)
P('All inputs other than the co-simulation are public and nationally consistent: ATUS microdata, ACS margins, RECS '
  'end-use estimates, EIA-930 load data and EAGLE-I outages. The coupling requires only a time series of unserved power '
  'and can therefore be attached to any power-system simulation, for any US county or metropolitan area with enough '
  'ATUS diaries, pooled over years if necessary; where local diaries are few, regional samples raked to local margins '
  'reproduce the impact levels closely but smooth the clock-time contrast (Section 4.7). The approach thus provides a '
  'direct way to express the benefits of early warning, operating strategies or reserve investments in terms of the '
  'household activities they protect.')


# ====================================================================== 7 Conclusions
Hd('7. Conclusions', 1)
P('This study traced a cooling-water-induced generator failure in Shelby County, Tennessee, from the cooling-water '
  'basin to the household activities it interrupts, by coupling a water–power co-simulation with a population- and '
  'energy-calibrated, minute-resolved model of behaviour-driven residential electricity use. The conclusions below '
  'hold for passive response and for a supply area in which reserves and imports cannot cover the loss.')
BUL(['**Scale of the disruption (RQ1).** The trip of the 319 MW unit removes 22.2% of county load for 26 min. Averaged '
     'over clock times, it interrupts 11,200 person-hours of in-home electricity-using activity and the activities of '
     'about 59,000 residents, 8% of the population aged 15+; an evening failure affects almost twice as many. '
     'Screen-based leisure and other lit activities account for two-thirds of the interrupted time, whereas hygiene, '
     'laundry and cooking account for 77.5% of the forgone energy.',
     '**Clock time and population groups (RQ2).** The impact differs by a factor of 15–25 between the 10th and 90th '
     'percentile clock times and peaks for evening failures, whereas forgone energy peaks in the early morning, so '
     'energy-based metrics point to the wrong hours. Older residents and residents who spend most of the day alone lose '
     '1.3–1.6 times more activity per affected hour than working-age residents, most of all in daytime failures.',
     '**Comparison with observed outages (RQ3).** The failure ranks 164th among 431 outages in the county by '
     'customer-hours but 6th by people interrupted, and for short outages the two measures are only weakly correlated. '
     'Customer-based metrics therefore understate the breadth of sudden, short generation-side failures.',
     '**Early warning (extension).** The early-warning strategies of the companion study reduce ENS by 98.7% and 99.8% '
     'but the number of people interrupted by only 93.5% and 99.0%, because the residual shortfall is brief but wide. '
     'Because each interruption carries a fixed disruption, ENS-proportional metrics understate the residual disruption '
     'by a factor of three to four, and most residual interruptions last 5 min or less and would not appear in SAIFI or '
     'SAIDI. Early warning does not narrow the gaps between population groups.',
     '**Robustness.** The main conclusions are robust to diary sampling error and to replacing the local diaries with '
     'regional ones (impact metrics change by less than 3%), although regional diaries smooth the clock-time contrast and '
     'some group ratios. Activity weighting and the residential curtailment share change impact levels but not the '
     'clock-time pattern or the reductions achieved by early warning. The precise percentages are specific to the '
     'simulated case.'])
P('Three recommendations follow. First, assessments of cooling-water risks, and of the strategies designed to mitigate '
  'them, should report the number of people interrupted and the interruption per person alongside ENS and '
  'customer-hours. Second, they should weight scenarios by the clock time of the shortfall, because the hours when '
  'generation and cooling-water constraints bind coincide with the hours of greatest disruption. Third, early-warning '
  'schemes should be evaluated with momentary or people-based indicators, since their residual interruptions fall '
  'below standard reporting thresholds. Future work should extend the analysis to season- and weekday-specific '
  'behaviour, to load-dependent dispatch with technical minimum output and explicit reserves and imports, and to '
  'multiple units and plants, and should use local surveys that link reported impacts to the activities under way, so '
  'that activity and duration weights can be estimated directly.')

# ====================================================================== declarations
Hd('CRediT authorship contribution statement', 1)
P('[[Author 1]]: Conceptualization, Methodology, Software, Formal analysis, Writing – original draft. [[Author 2]]: Data '
  'curation, Validation, Writing – review & editing. [[Author 3]]: Supervision, Funding acquisition, Writing – review & '
  'editing. [[To be confirmed by the authors.]]', indent=False)
Hd('Declaration of competing interest', 1)
P('The authors declare that they have no known competing financial interests or personal relationships that could have '
  'appeared to influence the work reported in this paper.', indent=False)
Hd('Data availability', 1)
P('ATUS microdata (Memphis MSA subsample and national files for the regional robustness check), ACS, RECS, EIA-930 '
  'and EAGLE-I data are publicly available from the sources listed in Table 2. The processing code, which reproduces '
  'every table and figure from the raw inputs, the minute-resolved activity–energy profiles and all derived tables '
  'are available at [[repository URL / DOI]]. The co-simulation output is available from the corresponding author on '
  'reasonable request.', indent=False)
Hd('Declaration of generative AI and AI-assisted technologies in the writing process', 1)
P('During the preparation of this work, the authors used an AI-assisted tool to support code development, data '
  'processing and language editing. After using this tool, the authors reviewed and edited the content as needed and '
  'take full responsibility for the content of the publication.', indent=False)
Hd('Acknowledgements', 1)
P('[[Funding sources and acknowledgements.]]', indent=False)

# ====================================================================== Appendix
PAGEBREAK()
Hd('Appendix A. Supplementary tables', 1)
P('Tables A1 and A2 document the co-simulation settings and the treatment of uncertainty (Section 3); Tables A3–A9 '
  'give supplementary results for the PR failure (Section 4) and, where stated, for the extension (Section 5).', indent=False)
TABLE('**Table A1.** Settings of the cooling-water co-simulation for the Shelby County case (companion co-simulation).',
      ['Component', 'Setting', 'Value'], [
          ['Network', 'Buses / branches / generators; demand', '59 / 73 / 8; ≈1,434 MW (Rangrazjeddi, 2022)'],
          ['Affected unit', 'Generator G2 at bus 2: *P*_{0} / *P*_{max}', '319 / 344.865 MW (92.5% loading)'],
          ['Cold-end template', 'Reference unit; design circulating flow', '500 MW; 15.77 m^{3} s^{−1}, scaled by *P*_{max}/500 MW (EPRI, 2013)'],
          ['Time constants', 'Tower / condenser / pump', '300 / 90 / 10 s'],
          ['Contingency', 'Makeup water', 'Lost at *t* = 0, not restored; blowdown not isolated'],
          ['Basin levels', 'Normal / warning / low-water boundary', '3.5 / 1.30 / 1.0 m'],
          ['Basin volumes', '*V*_{norm} / *V*_{warn} / *V*_{prot}', '3,862.5 / 1,434.6 / 1,103.6 m^{3}'],
          ['Unit protection', 'Backpressure trip', '15 kPa(a)'],
          ['Early warning', 'Warning fraction *α*_{w}; warning time; AAT at warning', '0.12; 11,261 s; 25.6 min'],
          ['Dispatch model', 'Formulation; knot spacing; DPD replanning', 'Nodal DC-OPF (linear programme); ≤60 s; every 60 s'],
          ['Dispatch weights', '*c*_{shed}; *ρ*', '1; 0.20'],
          ['Healthy units', 'Up-ramp limit', '0.007 *P*_{rated} min^{−1}'],
          ['Simulation', 'Integration step; horizon', '1 s; 18,000 s'],
      ], widths=[3.4, 5.6, 7.0], size=9.5,
      note='Template values are not plant-calibrated. The DC-OPF is lossless and does not enforce a technical minimum '
           'output or communication delays.')
TABLE('**Table A2.** Treatment of uncertainty in the household impact metrics.', ['Source', 'Treatment'], [
    ['Diary sample (176 diaries)', 'Stratified bootstrap (500 replicates); replicate-level 90% intervals for *T*_{loss}, *H*_{int}, *D*, *R*_{X}, group and clock-time ratios; pointwise envelope for *E*_{loss}'],
    ['Representativeness of local diaries', 'Re-estimation with 2,739 East South Central and 14,854 South-region diaries (Table A9)'],
    ['RECS sampling error', '60 replicate weights, Fay BRR (relative standard errors 1.0–1.7%)'],
    ['Model parameters', 'Seventeen one-at-a-time sensitivity cases'],
    ['Residential curtailment share α; reserves', 'α = 0.8, 1, 1.25; α → 0 for full absorption by reserves or imports'],
    ['Clock time of the failure', 'Uniform (main); EAGLE-I onset distribution; TVA top-10% load hours; P90/P10 ratio'],
    ['Load-shedding pattern', 'Nested order (lower bound for *H*_{int}); rotating shedding discussed qualitatively'],
    ['Relative value of activities', 'Four alternative activity-weighting schemes, Eq. (16)'],
    ['Duration dependence of disruption (extension only)', 'Customer-level duration weighting with four shapes of *φ*(*d*), Eq. (20) (Section 5.1)'],
], widths=[5.0, 11.0])

TABLE('**Table A3.** Behaviour-driven electricity use and time by activity class and day type, Shelby County residents aged 15+.',
      ['Activity class', 'Weekday (kWh)', 'Weekend (kWh)', 'All days (kWh)', 'All days (min)', 'Energy share (%)', 'Time share (%)'], [
          ['1 Personal care', '1.78', '1.21', '1.60', '44.3', '28.4', '8.6'],
          ['2 Cooking', '1.22', '1.11', '1.19', '31.4', '21.1', '6.1'],
          ['3 Laundry and housework', '1.42', '1.91', '1.58', '42.4', '28.1', '8.3'],
          ['4 Screen-based leisure', '0.80', '1.06', '0.88', '226.9', '15.7', '44.3'],
          ['5 Work/study at home', '0.19', '0.09', '0.16', '46.0', '2.8', '9.0'],
          ['6 Other lit activities', '0.22', '0.24', '0.23', '121.7', '4.0', '23.7'],
          ['Core layer total', '5.63 (5.22–5.94)', '5.61 (5.06–6.39)', '5.62 (5.49–5.75)', '512.7', '100', '100'],
          ['7 Sleep / no active appliance', '—', '—', '—', '547.9', '—', '—'],
          ['8 Away from home', '—', '—', '—', '379.4', '—', '—'],
      ], widths=[4.0, 2.3, 2.3, 2.4, 1.8, 1.6, 1.6], size=9,
      note='Values in parentheses are 90% bootstrap intervals. Minutes are weighted means per resident per day. Shares '
           'refer to the core layer (classes 1–6) on all days.')
TABLE('**Table A4.** One-at-a-time sensitivity of the core-layer daily energy (all days; main result 5.622 kWh person^{−1} day^{−1}).',
      ['Parameter', 'Alternative value (main value)', 'kWh person^{−1} day^{−1}', 'Change (%)'], [
          ['Indoor lighting share', '0.70 (0.85)', '5.455', '−3.0'],
          ['Indoor lighting share', '1.00 (0.85)', '5.788', '+3.0'],
          ['LED update', 'Lighting −15% (RECS 2020→2024)', '5.480', '−2.5'],
          ['Daytime lighting factor', '0 or 0.5 (0.25)', '5.622', '0.0'],
          ['Water-heater standby loss', '0.05 (0.08)', '5.707', '+1.5'],
          ['Water-heater standby loss', '0.20 (0.08)', '5.282', '−6.0'],
          ['Hot-water end-use shares', 'REU2016 instead of LBNL', '5.567', '−1.0'],
          ['Appliance run-on time', 'Zero or doubled', '5.622', '0.0'],
          ['Smoothing window', '5/31 or 31/121 min (15/61)', '5.622', '0.0'],
          ['Sparse-component treatment', 'Off (diary-day split)', '5.622', '0.0'],
          ['Weights', 'ATUS base weights (no calibration)', '5.613', '−0.1'],
          ['Weights', 'Additional employment margin', '5.634', '+0.2'],
          ['RECS post-stratification', 'None (urban Tennessee)', '5.687', '+1.2'],
          ['Vacuum cleaner', 'Included (1,500 W × 35%)', '5.742', '+2.1'],
      ], widths=[4.4, 5.6, 3.2, 2.4],
      note='Run-on time, smoothing and sparse-component treatment redistribute energy within the day without changing the '
           'all-days total; they affect peak power and the weekday/weekend split.')
TABLE('**Table A5.** Impacts of the PR failure by period of the warning (mean over warning times within each period).',
      ['Period of warning', '*T*_{loss} (person-h)', '*H*_{int} (persons)', '*E*_{loss} (MWh)', '*D* (min)'], [
          ['Night (00:00–05:00)', '1,351', '7,888', '1.66', '10.0'],
          ['Morning (05:00–09:00)', '10,380', '56,210', '10.33', '11.1'],
          ['Day (09:00–17:00)', '13,159', '68,222', '8.60', '11.6'],
          ['Evening (17:00–22:00)', '20,797', '108,163', '10.56', '11.5'],
          ['Late evening (22:00–24:00)', '5,662', '32,008', '2.84', '10.6'],
          ['All warning times (expected)', '11,203', '58,954', '7.37', '11.4'],
      ], widths=[4.4, 3.0, 3.0, 3.0, 2.6], size=9.5)
TABLE('**Table A6.** Sensitivity of scenario impacts to clock-time weighting and to the residential curtailment share α.',
      ['Case', '*E*_{loss}', '*T*_{loss}', '*H*_{int}', '*H*_{int} reduction SPD / DPD (%)'], [
          ['Uniform clock time (main)', '×1.00', '×1.00', '×1.00', '93.54 / 98.97'],
          ['EAGLE-I onset-hour weighting', '×1.08', '×1.14', '×1.13', '93.53 / 98.97'],
          ['TVA top-10% load-hour weighting', '×1.20', '×1.33', '×1.31', '93.52 / 98.97'],
          ['α = 0.8', '×0.80', '×0.80', '×0.80', 'unchanged'],
          ['α = 1.25', '×1.25', '×1.25', '×1.25', 'unchanged'],
          ['α → 0 (shortfall absorbed by reserves or imports)', '→0', '→0', '→0', 'no impact to avoid'],
      ], widths=[5.6, 2.2, 2.2, 2.2, 4.0],
      note='Factors refer to the PR scenario; SPD and DPD factors differ by less than 0.02. *E*_{loss}, *T*_{loss} '
           'reductions equal the ENS reductions in all cases.')

TABLE('**Table A7.** Interrupted activity per affected person-hour by population group in the PR failure (expected values).',
      ['Group', 'Population 15+', 'Diaries', 'Minutes per affected person-hour', 'Ratio to age 15–64 (90% CI)'], [
          ['Overall', '724,691', '176', '21.4', '1.06 (1.02–1.12)'],
          ['Age 15–64', '588,641', '110', '20.2', '1.00'],
          ['Age 65+', '136,050', '66', '26.5', '1.31 (1.10–1.55)'],
          ['Living alone', '134,237', '55', '26.9', '1.34 (1.09–1.57)'],
          ['High solitude (alone ≥8 h)', '199,853', '68', '32.2', '1.60 (1.40–1.82)'],
          ['Disability^{a}', '20,319', '10', '36.8', '1.82 (1.46–2.26)'],
      ], widths=[4.4, 2.6, 1.8, 3.4, 3.8], size=9.5,
      note='Minutes are means over 24 hourly warning times. Ratios are computed on the 5-min clock grid, with replicate-level '
           '90% bootstrap intervals. ^{a} Descriptive only.')
TABLE('**Table A8.** Robustness of the PR impact to activity weighting.',
      ['Scheme', '*T*_{w} (person-h)', 'Share of equal-weight value (%)', 'Most / least harmful warning time (ratio)', 'Rank correlation with equal-weight profile'], [
          ['W0 Equal weights (main)', '11,203', '100', '19:45 / 01:50 (91)', '1.00'],
          ['W1 Time value × electricity dependence', '4,272', '38', '19:20 / 02:05 (76)', '0.97'],
          ['W2 Basic-needs priority', '5,717', '51', '17:15 / 01:45 (99)', '0.95'],
          ['W3 Daylight-conditioned lighting', '9,583', '86', '19:50 / 01:50 (90)', '0.96'],
          ['W4 Screen and work only', '5,964', '53', '20:10 / 02:40 (73)', '0.94'],
      ], widths=[5.0, 2.4, 2.6, 3.4, 2.6], size=9,
      note='Expected values over 288 warning times; worst/best warning times at 5-min resolution; Spearman rank correlation. '
           'Weights for personal care, cooking, housework, screen-based leisure, work or study and other light-using '
           'activities: W1 0.25, 0.49, 0.28, 0.45, 0.80, 0.15; W2 1, 1, 0.3, 0.4, 1, 0.3; W3 1 for all classes except '
           'other light-using activities, weighted by the share of dark days; W4 0, 0, 0, 1, 1, 0.')
# Table A9 is built directly from outputs/robustness_south (script 10c)
s1 = pd.read_csv(SOU / 'S1_sample_summary.csv').set_index('variant')
s2 = pd.read_csv(SOU / 'S2_metrics_compare.csv').set_index('metric')
s3 = pd.read_csv(SOU / 'S3_group_compare.csv').set_index('group_id')
VAR = ['MSA_baseline', 'Memphis_CBSA', 'East_South_Central', 'South']


def _f(v, fmt):
    try:
        return format(float(v), fmt)
    except ValueError:
        return str(v)


A3 = [['Diaries (*n*) / effective sample size'] + [f"{int(s1.loc[v, 'n']):,} / {s1.loc[v, 'n_eff']:,.0f}" for v in VAR]]
for key, lab, fmt in [('Core-layer use, kWh/person·day', 'Core-layer energy (kWh person^{−1} day^{−1})', '.2f'),
                      ('Weekday morning peak (05–09 h), hourly mean W/person', 'Weekday morning peak, hourly mean (W person^{−1})', ',.0f'),
                      ('Weekday evening peak (16–23 h), hourly mean W/person', 'Weekday evening peak, hourly mean (W person^{−1})', ',.0f'),
                      ('T_loss PR, person-h', '*T*_{loss} PR (person-h)', ',.0f'),
                      ('H_int PR, persons', '*H*_{int} PR (persons)', ',.0f'),
                      ('H_int SPD', '*H*_{int} SPD (persons)', ',.0f'),
                      ('H_int DPD', '*H*_{int} DPD (persons)', ',.0f'),
                      ('D PR, min/person', '*D* PR (min)', '.2f'),
                      ('H reduction SPD vs PR, %', '*R*_{H} SPD (%)', '.2f'),
                      ('H reduction DPD vs PR, %', '*R*_{H} DPD (%)', '.2f'),
                      ('PR worst warning clock', 'Most / least harmful warning time (PR)', ''),
                      ('PR worst/best ratio', 'Ratio most / least harmful (PR)', '.0f'),
                      ('PR P90/P10 ratio', 'P90/P10 across warning times (PR)', '.1f'),
                      ('Pearson r of PR clock curve with MSA baseline', 'Correlation of PR clock-time profile with main', '.3f')]:
    if key == 'PR worst warning clock':
        A3.append([lab] + [f"{s2.loc[key, v]} / {s2.loc['PR best warning clock', v]}" for v in VAR])
    else:
        A3.append([lab] + [_f(s2.loc[key, v], fmt) for v in VAR])
for gid, lab in [('age3_65+|65+岁', 'Ratio to age 15–64: age 65+'), ('vuln_single_hh|独居单人户', 'Ratio to age 15–64: living alone'),
                 ('vuln_high_alone|高独处(独处≥8h)', 'Ratio to age 15–64: high solitude'),
                 ('vuln_disabled|残障(TUDIS=1)', 'Ratio to age 15–64: disability'),
                 ('sex_Female|女性', 'Ratio to age 15–64: women'), ('sex_Male|男性', 'Ratio to age 15–64: men')]:
    A3.append([lab] + [f"{s3.loc[gid, v + '_ratio']:.2f} ({int(s3.loc[gid, v + '_n']):,})" for v in VAR])
TABLE('**Table A9.** Robustness of the behaviour model and impact metrics to the diary sample (all samples raked to Shelby County margins; per-minute energy intensities and coupling unchanged).',
      ['Metric', 'Memphis MSA, main (176)', 'Memphis CBSA, roster ages', 'East South Central', 'South region'], A3,
      widths=[5.6, 2.6, 2.6, 2.6, 2.6], size=8.5,
      note='Expected values over 288 warning times; α = 1. *T*_{loss} and ENS reductions are 98.70% (SPD) and 99.83% (DPD) in '
           'all samples by construction. Group ratios refer to PR; diaries per group in parentheses. East South Central = '
           'Alabama, Kentucky, Mississippi, Tennessee (Census division 6).')

# ====================================================================== References
PAGEBREAK()
Hd('References', 1)
REFS = [
    'McCall, J., Macknick, J., Hillman, D., 2016. Water-Related Power Plant Curtailments: An Overview of Incidents and Contributing Factors. NREL/TP-6A20-67084. National Renewable Energy Laboratory, Golden, CO. https://doi.org/10.2172/1338176',
    'GAO (U.S. Government Accountability Office), 2023. Tennessee Valley Authority: Additional Steps Are Needed to Better Manage Climate-Related Risks. GAO-23-105375. Washington, DC. https://www.gao.gov/products/gao-23-105375',
    'Parag, Y., Ainspan, M., Zemah Shamir, S., 2026. Why current resilience metrics fall short in the energy transition: A system-level review of gaps and needs. *Energy Strategy Reviews* 63, 102023. https://doi.org/10.1016/j.esr.2025.102023',
    'Clark, S.S., Peterson, S.K.E., Shelly, M.A., Jeffers, R.F., 2023. Developing an equity-focused metric for quantifying the social burden of infrastructure disruptions. *Sustainable and Resilient Infrastructure* 8 (sup1), 356–369. https://doi.org/10.1080/23789689.2022.2157116',
    'de Nooij, M., Koopmans, C., Bijvoet, C., 2007. The value of supply security: The costs of power interruptions: Economic input for damage reduction and investment in networks. *Energy Economics* 29 (2), 277–295. https://doi.org/10.1016/j.eneco.2006.05.022',
    'IEEE, 2022. IEEE Guide for Electric Power Distribution Reliability Indices. IEEE Std 1366-2022 (Revision of IEEE Std 1366-2012). IEEE, New York.',
    'EPRI (Electric Power Research Institute), 2013. Power Plant Cooling System Overview for Researchers and Technology Developers. Report 3002001915, EPRI, Palo Alto, CA.',
    'Rangrazjeddi, A., 2022. Shelby County data [dataset]. Figshare. https://doi.org/10.6084/m9.figshare.20060948.v1.',
    'Carmichael, J.K., Kingsbury, J.A., Larsen, D., Schoefernacker, S., 2018. Preliminary evaluation of the hydrogeology and groundwater quality of the Mississippi River Valley alluvial aquifer and Memphis aquifer at the Tennessee Valley Authority Allen Power Plants, Memphis, Shelby County, Tennessee. U.S. Geological Survey Open-File Report 2018–1097. https://doi.org/10.3133/ofr20181097',
    'IEM (Iowa Environmental Mesonet), 2026. NWS watch, warning and advisory (VTEC) event archive for Shelby County, Tennessee (TNC157, TNZ088). Iowa State University. https://mesonet.agron.iastate.edu/vtec/ (accessed November 2026).',
    'Kimmell, T.A., Veil, J.A., 2009. Impact of Drought on U.S. Steam Electric Power Plant Cooling Water Intakes and Related Water Resource Management Issues. Argonne National Laboratory, ANL/EVS/R-09/2, Argonne, IL.',
    'NOAA NCEI (National Centers for Environmental Information), 2021. U.S. Climate Normals 1991–2020: Memphis International Airport, TN (USW00013893). Asheville, NC.',
    'Brelsford, C., Tennille, S., Myers, A., Chinthavali, S., Tansakul, V., Denman, M., et al., 2024. A dataset of recorded electricity outages by United States county 2014–2022. *Scientific Data* 11, 271. https://doi.org/10.1038/s41597-024-03095-5',
    'Busby, J.W., Baker, K., Bazilian, M.D., Gilbert, A.Q., Grubert, E., Rai, V., Rhodes, J.D., Shidore, S., Smith, C.A., Webber, M.E., 2021. Cascading risks: Understanding the 2021 winter blackout in Texas. *Energy Research & Social Science* 77, 102106. https://doi.org/10.1016/j.erss.2021.102106',
    'Casey, J.A., Fukurai, M., Hernández, D., Balsari, S., Kiang, M.V., 2020. Power outages and community health: a narrative review. *Current Environmental Health Reports* 7, 371–383. https://doi.org/10.1007/s40572-020-00295-0',
    'Chen, Y., Fuchs, H., Schein, J., Franco, V., Stratton, H., Dunham, C., 2020. Calculating average hot water mixes of residential plumbing fittings: Using the ANSI 301-2019 hot water draw model and national residential data to estimate hot water use in showerheads and lavatory faucets. Lawrence Berkeley National Laboratory, Berkeley, CA. https://www.osti.gov/servlets/purl/1619186',
    'Clark, S.S., Shelly, M.A., Tangirala, A.C., Peterson, S.K.E., 2026. Investigating the determinants of household capabilities burden during power outages: the case of Winter Storm Uri. *International Journal of Disaster Risk Reduction* 142, 106240. https://doi.org/10.1016/j.ijdrr.2026.106240',
    'DeOreo, W.B., Mayer, P., Dziegielewski, B., Kiefer, J., 2016. Residential End Uses of Water, Version 2. Water Research Foundation, Denver, CO.',
    'Deville, J.-C., Särndal, C.-E., 1992. Calibration estimators in survey sampling. *Journal of the American Statistical Association* 87 (418), 376–382.',
    'Do, V., McBrien, H., Flores, N.M., Northrop, A.J., Schlegelmilch, J., Kiang, M.V., Casey, J.A., 2023. Spatiotemporal distribution of power outages with climate events and social vulnerability in the USA. *Nature Communications* 14, 2470. https://doi.org/10.1038/s41467-023-38084-6',
    'EIA (U.S. Energy Information Administration), 2023. 2020 Residential Energy Consumption Survey (RECS): Microdata and technical documentation. Washington, DC. https://www.eia.gov/consumption/residential/',
    'EIA (U.S. Energy Information Administration), 2026. 2024 Residential Energy Consumption Survey: Housing characteristics tables; Hourly Electric Grid Monitor (Form EIA-930). Washington, DC. https://www.eia.gov/ (accessed November 2026).',
    'FERC, NERC and Regional Entity Staff, 2023. Inquiry into Bulk-Power System Operations During December 2022 Winter Storm Elliott. Federal Energy Regulatory Commission and North American Electric Reliability Corporation, Washington, DC.',
    'Flores, N.M., McBrien, H., Do, V., Kiang, M.V., Schlegelmilch, J., Casey, J.A., 2023. The 2021 Texas Power Crisis: distribution, duration, and disparities. *Journal of Exposure Science & Environmental Epidemiology* 33, 21–31. https://doi.org/10.1038/s41370-022-00462-5',
    'Ganz, S.C., Duan, C., Ji, C., 2023. Socioeconomic vulnerability and differential impact of severe weather-induced power outages. *PNAS Nexus* 2 (10), pgad295. https://doi.org/10.1093/pnasnexus/pgad295',
    'Larsen, P.H., Carney, K., Eto, J.H., Jiang, G., Joshi, D., LaCommare, K.H., Peterson, R., Ramee, C., Smith, A.-E., 2026. ICE Calculator 2: Final Report for Phase 1 and 2 of the National Initiative to Update the Interruption Cost Estimate (ICE) Calculator. Lawrence Berkeley National Laboratory, Berkeley, CA. https://escholarship.org/uc/item/3s61v105',
    'Judkins, D.R., 1990. Fay\'s method for variance estimation. *Journal of Official Statistics* 6 (3), 223–239.',
    'Miara, A., Macknick, J.E., Vörösmarty, C.J., Tidwell, V.C., Newmark, R., Fekete, B., 2017. Climate and water resource change impacts and adaptation potential for US power supply. *Nature Climate Change* 7, 793–798. https://doi.org/10.1038/nclimate3417',
    'MLGW (Memphis Light, Gas and Water), 2026. 2026 utility bill comparisons. Memphis, TN. https://www.mlgw.com/ (accessed November 2026).',
    'Muratori, M., Roberts, M.C., Sioshansi, R., Marano, V., Rizzoni, G., 2013. A highly resolved modeling technique to simulate residential power demand. *Applied Energy* 107, 465–473. https://doi.org/10.1016/j.apenergy.2013.02.057',
    'Peterson, S.K.E., Clark, S.S., Shelly, M.A., Horn, S.E.M., 2024. Assessing the household burdens of infrastructure disruptions in Texas during Winter Storm Uri. *Natural Hazards* 120 (8), 7065–7104. https://doi.org/10.1007/s11069-024-06480-w',
    'Praktiknjo, A.J., Hähnel, A., Erdmann, G., 2011. Assessing energy supply security: Outage costs in private households. *Energy Policy* 39 (12), 7825–7833. https://doi.org/10.1016/j.enpol.2011.09.028',
    'Reichl, J., Schmidthaler, M., Schneider, F., 2013. The value of supply security: The costs of power outages to Austrian households, firms and the public sector. *Energy Economics* 36, 256–261. https://doi.org/10.1016/j.eneco.2012.08.044',
    'Richardson, I., Thomson, M., Infield, D., 2008. A high-resolution domestic building occupancy model for energy demand simulations. *Energy and Buildings* 40 (8), 1560–1566. https://doi.org/10.1016/j.enbuild.2008.02.006',
    'Richardson, I., Thomson, M., Infield, D., Clifford, C., 2010. Domestic electricity use: A high-resolution energy demand model. *Energy and Buildings* 42 (10), 1878–1887. https://doi.org/10.1016/j.enbuild.2010.05.023',
    'Rubin, G.J., Rogers, M.B., 2019. Behavioural and psychological responses of the public during a major power outage: A literature review. *International Journal of Disaster Risk Reduction* 38, 101226. https://doi.org/10.1016/j.ijdrr.2019.101226',
    'Shivakumar, A., Welsch, M., Taliotis, C., Jakšić, D., Baričević, T., Howells, M., Gupta, S., Rogner, H., 2017. Valuing blackouts and lost leisure: Estimating electricity interruption costs for households across the European Union. *Energy Research & Social Science* 34, 39–48. https://doi.org/10.1016/j.erss.2017.05.010',
    'Stone, B., Jr., Gronlund, C.J., Mallen, E., Hondula, D., O\'Neill, M.S., Rajput, M., et al., 2023. How blackouts during heat waves amplify mortality and morbidity risk. *Environmental Science & Technology* 57 (22), 8245–8255. https://doi.org/10.1021/acs.est.2c09588',
    'Sullivan, M.J., Schellenberg, J., Blundell, M., 2015. Updated Value of Service Reliability Estimates for Electric Utility Customers in the United States. LBNL-6941E. Lawrence Berkeley National Laboratory, Berkeley, CA.',
    'Torriti, J., 2014. A review of time use models of residential electricity demand. *Renewable and Sustainable Energy Reviews* 37, 265–272. https://doi.org/10.1016/j.rser.2014.05.034',
    'U.S. Bureau of Labor Statistics (BLS), 2026. American Time Use Survey: multi-year microdata files and 2025 summary tables. Washington, DC. https://www.bls.gov/tus/ (accessed November 2026).',
    'U.S. Census Bureau, 2025. American Community Survey 2020–2024 5-year estimates, tables B01001, B09021, B11016, B18101, B23025, B25010, B25040 and B25117. Washington, DC.',
    'U.S. Census Bureau, 2024. 2023 Cartographic Boundary Files: states and counties, 1:20,000,000. Washington, DC. https://www.census.gov/geographies/mapping-files/time-series/geo/cartographic-boundary.html',
    'USDOT (U.S. Department of Transportation), 2016. The Value of Travel Time Savings: Departmental Guidance for Conducting Economic Evaluations, Revision 2 (2016 Update). Office of the Secretary of Transportation, Washington, DC.',
    'van Vliet, M.T.H., Yearsley, J.R., Ludwig, F., Vögele, S., Lettenmaier, D.P., Kabat, P., 2012. Vulnerability of US and European electricity supply to climate change. *Nature Climate Change* 2, 676–681. https://doi.org/10.1038/nclimate1546',
    'van Vliet, M.T.H., Wiberg, D., Leduc, S., Riahi, K., 2016. Power-generation system vulnerability and adaptation to changes in climate and water resources. *Nature Climate Change* 6, 375–380. https://doi.org/10.1038/nclimate2903',
    'Wang, Z., Hong, T., Li, H., 2021. Informing the planning of rotating power outages in heat waves through data analytics of connected smart thermostats for residential buildings. *Environmental Research Letters* 16 (7), 074003. https://doi.org/10.1088/1748-9326/ac092f',
    'Widén, J., Lundh, M., Vassileva, I., Dahlquist, E., Ellegård, K., Wäckelgård, E., 2009. Constructing load profiles for household electricity and hot water from time-use data—Modelling approach and validation. *Energy and Buildings* 41 (7), 753–768. https://doi.org/10.1016/j.enbuild.2009.02.013',
    'Widén, J., Wäckelgård, E., 2010. A high-resolution stochastic model of domestic activity patterns and electricity demand. *Applied Energy* 87 (6), 1880–1892. https://doi.org/10.1016/j.apenergy.2009.11.006',
    'Zhang, R., Zhou, T., Ye, H., Darkwa, J., 2024. Introducing a novel method for simulating stochastic movement and occupancy in residential spaces using time-use survey data. *Energy and Buildings* 304, 113854. https://doi.org/10.1016/j.enbuild.2023.113854',
    'Zhang, R., 2025. An Investigation of Individual Energy-Related Behaviours and Urban Residential Energy Modelling Based on Time Use Surveys. PhD thesis, University of Nottingham Ningbo China.',
]
REFS = sorted(REFS, key=lambda r: r.lower())
for ref in REFS:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.left_indent = Cm(0.75)
    p.paragraph_format.first_line_indent = Cm(-0.75)
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.space_after = Pt(4)
    runs(p, ref, size=11)


OUT.parent.mkdir(parents=True, exist_ok=True)
doc.save(OUT)
print('saved', OUT)
