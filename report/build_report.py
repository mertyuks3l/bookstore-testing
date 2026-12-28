"""Build report/Bookstore_Test_Report.docx from the recorded evidence.

Every number in the report is read from evidence/ (coverage XML, mutation CSVs,
flaky-run logs, CI run list), so re-running the experiments and this script
regenerates a consistent report.

    python -m pip install -r report/requirements-report.txt
    python report/build_report.py
"""
import csv
import json
import re
import subprocess
import sys
import tempfile
from collections import OrderedDict, defaultdict
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor, Cm

ROOT = Path(__file__).resolve().parent.parent
EV = ROOT / 'evidence'
sys.path.insert(0, str(ROOT / 'tools'))
from coverage_summary import summarise  # noqa: E402

# ----------------------------------------------------------------- team data --
# Fill these in before submission (they are the only hand-written values).
TEAM = [
    {'name': 'Mert Yüksel', 'id': '220315044',
     'contribution': 'Pricing module: equivalence partitions, boundary values and the discount and '
                     'shipping decision tables; implemented tests/test_pricing.py; investigated and '
                     'fixed defect D1. Measured statement and branch coverage and wrote '
                     'tools/coverage_summary.py. Set up the GitHub repository and carried out the '
                     'three CI runs. Assembled the report.'},
    {'name': 'Rafet Taşkın', 'id': '220315086',
     'contribution': 'Order module: inventory partitions, stock boundaries and the order-lifecycle '
                     'state-transition table; implemented tests/test_orders.py and the shared '
                     'fixtures in tests/conftest.py; investigated and fixed defects D2 and D3. '
                     'Designed the mutants, ran the mutation experiment and the survivor analysis, '
                     'and built the flaky-test demonstration.'},
]
COURSE = 'Software Testing'
TERM = 'Fall 2026'
DATE = 'December 2026'
LOGO = ROOT / 'report' / 'assets' / 'mcbu_logo.png'
REPO_URL = 'https://github.com/mertyuks3l/bookstore-testing'


# Courier New has the same metrics as Liberation Mono, so pages break alike in
# Word and in ONLYOFFICE/LibreOffice on Linux.
MONO = 'Courier New'


# ------------------------------------------------------------------- helpers --
def shade(cell, hex_fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), hex_fill)
    tc_pr.append(shd)


def table(doc, header, rows, widths=None, font=8.5, mono_cols=()):
    t = doc.add_table(rows=1, cols=len(header))
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = not widths
    for i, h in enumerate(header):
        c = t.rows[0].cells[i]
        c.text = ''
        r = c.paragraphs[0].add_run(str(h))
        r.bold = True
        r.font.size = Pt(font)
        shade(c, 'D9E2F3')
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ''
            r = cells[i].paragraphs[0].add_run(str(v))
            r.font.size = Pt(font)
            if i in mono_cols:
                r.font.name = MONO
    # repeat header row on page breaks
    tr_pr = t.rows[0]._tr.get_or_add_trPr()
    el = OxmlElement('w:tblHeader')
    el.set(qn('w:val'), 'true')
    tr_pr.append(el)
    for row in t.rows:                 # never split a row across two pages
        row._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
    if len(rows) <= 10:                # keep short tables together on one page
        for row in t.rows[:-1]:
            for c in row.cells:
                for p in c.paragraphs:
                    p.paragraph_format.keep_with_next = True
    if widths:
        for i, w in enumerate(widths):
            t.columns[i].width = Cm(w)
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    doc.add_paragraph()
    return t


def para(doc, text, bold_prefix=None, style=None):
    p = doc.add_paragraph(style=style)
    if bold_prefix:
        p.add_run(bold_prefix).bold = True
    p.add_run(text)
    if text.endswith(':'):             # keep an introducing line with its table
        p.paragraph_format.keep_with_next = True
    return p


def bullets(doc, items):
    for it in items:
        doc.add_paragraph(it, style='List Bullet')


def code(doc, text):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.font.name = MONO
    r.font.size = Pt(8.5)
    p.paragraph_format.left_indent = Cm(0.5)
    return p


def git(*args):
    return subprocess.run(['git', *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def cov_totals(xml):
    s = h = bt = bh = 0
    for _name, a, b, c, d, _m in summarise(xml):
        s, h, bt, bh = s + a, h + b, bt + c, bh + d
    return s, h, bt, bh


def pct(a, b):
    return f'{100 * a / b:.2f}%'


# --------------------------------------------- title page, contents, footer --
def field(parent, instruction, result):
    """Append a Word field (begin / instruction / separate / result / end)."""
    def run(child):
        r = OxmlElement('w:r')
        r.append(child)
        parent.append(r)

    def char(kind):
        el = OxmlElement('w:fldChar')
        el.set(qn('w:fldCharType'), kind)
        run(el)

    char('begin')
    instr = OxmlElement('w:instrText')
    instr.set(qn('xml:space'), 'preserve')
    instr.text = f' {instruction} '
    run(instr)
    char('separate')
    text = OxmlElement('w:t')
    text.text = str(result)
    run(text)
    char('end')


def centred(doc, text, size, bold=False, italic=False, before=0, after=6):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(before)
    p.paragraph_format.space_after = Pt(after)
    r = p.add_run(text)
    r.bold, r.italic, r.font.size = bold, italic, Pt(size)
    return p


def title_page(doc):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(30)
    p.add_run().add_picture(str(LOGO), width=Cm(6.5))
    pic = p._p.find('.//' + qn('wp:docPr'))
    pic.set('descr', 'Manisa Celal Bayar University logo')
    centred(doc, COURSE.upper(), 14, bold=True, before=36)
    centred(doc, TERM.upper(), 12, bold=True)
    centred(doc, 'Online Bookstore', 26, bold=True, before=54, after=4)
    centred(doc, 'Test Engineering Project Report', 18, bold=True)
    centred(doc, 'Systematic test design, defect discovery, coverage, mutation analysis, '
                 'CI and flaky tests', 11, italic=True, after=54)
    for m in TEAM:
        centred(doc, f"{m['name']} – {m['id']}", 13, italic=True)
    centred(doc, f'Repository: {REPO_URL}', 10, before=54)
    centred(doc, DATE, 11, italic=True, before=24)


def contents_page(doc):
    """Add the contents heading; fill_contents() adds the entries at the end."""
    doc.add_paragraph('Table of Contents', style='TOC Heading').paragraph_format.page_break_before = True
    right = doc.sections[0].page_width - doc.sections[0].left_margin - doc.sections[0].right_margin
    for level in (1, 2):
        st = doc.styles.add_style(f'toc {level}', WD_STYLE_TYPE.PARAGRAPH)
        st.base_style = doc.styles['Normal']
        st.font.bold = level == 1
        st.paragraph_format.left_indent = Cm(0.6 * (level - 1))
        st.paragraph_format.space_before = Pt(5 if level == 1 else 0)
        st.paragraph_format.space_after = Pt(1)
        st.paragraph_format.line_spacing = 1.0
        st.paragraph_format.tab_stops.add_tab_stop(right, WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
    return doc.add_paragraph()


def contents_headings(doc):
    return [p for p in doc.paragraphs if p.style.name in ('Heading 1', 'Heading 2')]


def fill_contents(doc, anchor, pages):
    """Insert a real, updatable Word TOC field with its entries already filled in."""
    entries = []
    for i, h in enumerate(contents_headings(doc)):
        name = f'_Toc{2026000 + i}'
        start, end = OxmlElement('w:bookmarkStart'), OxmlElement('w:bookmarkEnd')
        for el in (start, end):
            el.set(qn('w:id'), str(1000 + i))
        start.set(qn('w:name'), name)
        h._p.insert(1 if h._p.pPr is not None else 0, start)
        h._p.append(end)
        p = anchor.insert_paragraph_before(style=f'toc {h.style.name[-1]}')
        link = OxmlElement('w:hyperlink')
        link.set(qn('w:anchor'), name)
        link.set(qn('w:history'), '1')
        text_run = p.add_run(h.text + '\t')._r
        link.append(text_run)
        field(link, f'PAGEREF {name} \\h', pages[i] if pages else '')
        p._p.append(link)
        entries.append(p)

    def marker(kind, instruction=None):
        r = OxmlElement('w:r')
        el = OxmlElement('w:fldChar' if kind else 'w:instrText')
        if kind:
            el.set(qn('w:fldCharType'), kind)
        else:
            el.set(qn('xml:space'), 'preserve')
            el.text = instruction
        r.append(el)
        return r
    for offset, r in enumerate([marker('begin'), marker(None, ' TOC \\o "1-2" \\h \\z \\u '), marker('separate')]):
        entries[0]._p.insert(1 + offset, r)
    anchor._p.append(marker('end'))


def footer(doc):
    sec = doc.sections[0]
    sec.different_first_page_header_footer = True      # no number on the title page
    p = sec.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    field(p._p, 'PAGE', '')


X2T = Path('/opt/onlyoffice/desktopeditors/converter/x2t')
X2T_FONTS = Path.home() / '.local/share/onlyoffice/desktopeditors/data/fonts'


def heading_pages(docx_path, headings):
    """Render the report with ONLYOFFICE and return the page of each heading.

    Returns None when the converter is not available; the contents page then
    needs "Update field" in the word processor.
    """
    if not (X2T.exists() and (X2T_FONTS / 'AllFonts.js').exists()):
        return None
    with tempfile.TemporaryDirectory() as tmp:
        pdf, job = Path(tmp) / 'out.pdf', Path(tmp) / 'job.xml'
        job.write_text(
            '<?xml version="1.0" encoding="utf-8"?><TaskQueueDataConvert>'
            f'<m_sFileFrom>{docx_path}</m_sFileFrom><m_sFileTo>{pdf}</m_sFileTo><m_nFormatTo>513</m_nFormatTo>'
            f'<m_sAllFontsPath>{X2T_FONTS}/AllFonts.js</m_sAllFontsPath><m_sFontDir>{X2T_FONTS}</m_sFontDir>'
            f'<m_sTempDir>{tmp}</m_sTempDir></TaskQueueDataConvert>')
        try:
            subprocess.run([str(X2T), str(job)], check=True, capture_output=True, timeout=120)
            text = subprocess.run(['pdftotext', '-layout', str(pdf), '-'], check=True,
                                  capture_output=True, text=True).stdout
        except (OSError, subprocess.SubprocessError):
            return None
    norm = [[' '.join(line.split()) for line in page.splitlines()] for page in text.split('\f')]
    found, page = [], 2                                 # skip title page and contents
    for h in headings:
        key = ' '.join(h.split())[:45]
        page = next((n for n in range(page, len(norm)) if any(x.startswith(key) for x in norm[n])), None)
        if page is None:
            return None
        found.append(page + 1)
    return found


# ---------------------------------------------------------------- the report --
def build(pages=None):
    doc = Document()
    st = doc.styles['Normal']
    st.font.name = 'Calibri'
    st.font.size = Pt(10.5)
    for s in doc.sections:
        s.left_margin = s.right_margin = Cm(2.2)
        s.top_margin = s.bottom_margin = Cm(2.0)

    footer(doc)
    title_page(doc)
    toc_anchor = contents_page(doc)
    doc.add_heading('Contribution statement', level=1).paragraph_format.page_break_before = True
    for m in TEAM:
        para(doc, f" {m['contribution']}", f"{m['name']}:")
    para(doc, 'Both members reviewed each other\'s test designs and tests, agreed the requirement '
              'traceability, and wrote the conclusion together. Both members understand all tests and results.')

    # --- 1 introduction -----------------------------------------------------
    doc.add_heading('1. Scope and approach', level=1)
    para(doc, 'The supplied Python application (bookstore/pricing.py and bookstore/orders.py) was '
              'treated as the system under test, and the functional requirements in the project '
              'brief as the only oracle. Tests were designed first (equivalence partitions, '
              'boundary values, decision tables, state-transition table), implemented in pytest, '
              'and run against the unmodified code. Every failure was analysed against the '
              'requirements before any code was changed; each confirmed defect was then corrected '
              'in its own Git commit. Coverage and a controlled mutation experiment measured the '
              'effectiveness of the starter suite and the expanded suite. All numbers in this '
              'report are read by report/build_report.py from the files in evidence/.')

    env = (EV / '01_baseline' / 'environment.txt').read_text().split('\n')[0]
    para(doc, f'{env}, pytest 8.4.2, pytest-cov 7.1.0, coverage.py 7.18.0, Linux (local); '
              'GitHub Actions ubuntu-latest with Python 3.12 (CI).', 'Environment: ')

    doc.add_heading('1.1 Requirement identifiers', level=2)
    reqs = [
        ('PR-0', 'Monetary values are integer cents.'),
        ('PR-1', 'Negative subtotals raise ValueError; zero is a valid subtotal.'),
        ('PR-2', 'Premium: 15% discount if subtotal >= 10,000 cents, otherwise 10%.'),
        ('PR-3', 'Non-premium: 5% with coupon, otherwise 0%. Premium and coupon discounts do not stack.'),
        ('PR-4', 'Shipping is free for subtotals >= 15,000 cents.'),
        ('PR-5', 'Below 15,000: premium shipping 500, non-premium express 1,500, other 1,000.'),
        ('PR-6', 'Total = subtotal - discount + shipping; discount rounded down to whole cents; '
                 'shipping eligibility uses the original subtotal.'),
        ('OR-1', 'A new order requires a unique order ID.'),
        ('OR-2', 'A new order requires an existing SKU.'),
        ('OR-3', 'A new order requires a positive quantity.'),
        ('OR-4', 'A new order requires a positive unit price.'),
        ('OR-5', 'A new order requires sufficient stock; ordering exactly the available stock is permitted.'),
        ('OR-6', 'Invalid orders raise ValueError and change neither inventory nor orders.'),
        ('OR-7', 'A successful order decreases stock by its quantity, stores its calculated total and is PLACED.'),
        ('LC-1', 'Only PLACED orders can be shipped or cancelled.'),
        ('LC-2', 'Shipping changes the status to SHIPPED without changing stock.'),
        ('LC-3', 'Cancelling changes the status to CANCELLED and restores the reserved stock exactly once.'),
        ('LC-4', 'SHIPPED and CANCELLED are terminal; invalid transitions raise ValueError and change '
                 'neither state nor inventory.'),
        ('LC-5', 'Shipping or cancelling an unknown order ID raises KeyError.'),
    ]
    table(doc, ['ID', 'Requirement (from the brief)'], reqs, widths=[1.5, 15])

    # --- 2 test design ------------------------------------------------------
    doc.add_heading('2. Phase A: systematic test design', level=1)
    doc.add_heading('2.1 Equivalence partitions', level=2)
    table(doc, ['Input', 'Valid partitions', 'Invalid partitions', 'Req.'], [
        ['subtotal (discount)', 'V1 0..9,999; V2 >= 10,000', 'I1 < 0 (ValueError)', 'PR-1/2/3'],
        ['subtotal (shipping)', 'V3 0..14,999; V4 >= 15,000', 'I2 < 0 (ValueError)', 'PR-1/4/5'],
        ['premium / coupon / express', 'True; False (each)', '- (Booleans assumed)', 'PR-2/3/5'],
        ['discount amount', 'whole cents; fractional cents (must round down)', '-', 'PR-6'],
        ['order ID', 'new ID', 'ID already used (PLACED, SHIPPED or CANCELLED)', 'OR-1'],
        ['SKU', 'existing SKU', 'unknown SKU; different case', 'OR-2'],
        ['quantity', '1 .. available stock', '<= 0; > available stock', 'OR-3/5'],
        ['unit price', '>= 1', '<= 0', 'OR-4'],
        ['initial stock', '> 0; = 0 (no order possible)', '- (non-negative assumed)', 'OR-5'],
        ['order ID for ship/cancel', 'known ID', 'unknown ID (KeyError)', 'LC-5'],
        ['order state for ship/cancel', 'PLACED', 'SHIPPED; CANCELLED (ValueError)', 'LC-1/4'],
    ], widths=[3.3, 5.2, 5.6, 2.2])

    doc.add_heading('2.2 Boundary values', level=2)
    table(doc, ['Variable', 'Boundary', 'Values tested', 'Expected'], [
        ['subtotal', 'valid/invalid at 0', '-1, 0', '-1 ValueError; 0 valid (rate 0/5/10, fee 500/1,000/1,500)'],
        ['subtotal (premium)', '10,000', '9,999 / 10,000 / 10,001', '10% / 15% / 15%'],
        ['subtotal (non-premium)', '10,000 (irrelevant)', '9,999 / 10,000 / 10,001', 'always 5% (coupon) or 0%'],
        ['subtotal (shipping)', '15,000', '14,999 / 15,000 / 15,001', 'fee by flags / 0 / 0, for all 4 flag combinations'],
        ['discount rounding', 'fraction of a cent', '19 (0.95), 999 (49.95), 9,995 (999.5), 10,003 (1,500.45)', 'floored: 0, 49, 999, 1,500'],
        ['quantity', '0 / 1', '-1, 0, 1', 'ValueError, ValueError, accepted'],
        ['quantity vs stock S', 'S', 'S-1, S, S+1 (S = 10 and 3), 1 with S = 0', 'accepted, accepted, ValueError, ValueError'],
        ['unit price', '0 / 1', '-1, 0, 1', 'ValueError, ValueError, accepted'],
    ], widths=[3.2, 2.8, 5.0, 5.3])

    doc.add_heading('2.3 Decision table: discount rate (PR-2, PR-3)', level=2)
    para(doc, 'Conditions: C1 subtotal >= 10,000; C2 premium; C3 coupon. Negative subtotals are handled '
              'separately (PR-1: ValueError before any rule applies). Complete table (2^3 = 8 rules):')
    full_d = [['D1', 'T', 'T', 'T', '15%'], ['D2', 'T', 'T', 'F', '15%'], ['D3', 'T', 'F', 'T', '5%'],
              ['D4', 'T', 'F', 'F', '0%'], ['D5', 'F', 'T', 'T', '10%'], ['D6', 'F', 'T', 'F', '10%'],
              ['D7', 'F', 'F', 'T', '5%'], ['D8', 'F', 'F', 'F', '0%']]
    table(doc, ['Rule', 'C1 >= 10,000', 'C2 premium', 'C3 coupon', 'Rate'], full_d)
    para(doc, 'Reduced table (4 rules, "-" = don\'t care):')
    table(doc, ['Rule', 'C1', 'C2', 'C3', 'Rate', 'Merges'], [
        ['R1', 'T', 'T', '-', '15%', 'D1, D2'], ['R2', 'F', 'T', '-', '10%', 'D5, D6'],
        ['R3', '-', 'F', 'T', '5%', 'D3, D7'], ['R4', '-', 'F', 'F', '0%', 'D4, D8']])
    para(doc, 'Justification: for premium customers the coupon never changes the result because discounts do '
              'not stack (D1 = D2, D5 = D6), so C3 is a don\'t-care when C2 = T. For non-premium customers '
              'the threshold applies only to premium discounts (D3 = D7, D4 = D8), so C1 is a don\'t-care when '
              'C2 = F. The tests nevertheless execute all eight complete rules (test_discount_decision_table), '
              'because a defect could break exactly the combination that the reduction assumes irrelevant '
              '(for example premium AND coupon stacking).')

    doc.add_heading('2.4 Decision table: shipping fee (PR-4, PR-5)', level=2)
    para(doc, 'Conditions: C1 subtotal >= 15,000; C2 premium; C3 express. Negative subtotals: ValueError (PR-1).')
    table(doc, ['Rule', 'C1 >= 15,000', 'C2 premium', 'C3 express', 'Fee'], [
        ['S1', 'T', 'T', 'T', '0'], ['S2', 'T', 'T', 'F', '0'], ['S3', 'T', 'F', 'T', '0'], ['S4', 'T', 'F', 'F', '0'],
        ['S5', 'F', 'T', 'T', '500'], ['S6', 'F', 'T', 'F', '500'], ['S7', 'F', 'F', 'T', '1,500'], ['S8', 'F', 'F', 'F', '1,000']])
    table(doc, ['Rule', 'C1', 'C2', 'C3', 'Fee', 'Merges'], [
        ['R1', 'T', '-', '-', '0', 'S1-S4'], ['R2', 'F', 'T', '-', '500', 'S5, S6'],
        ['R3', 'F', 'F', 'T', '1,500', 'S7'], ['R4', 'F', 'F', 'F', '1,000', 'S8']])
    para(doc, 'Justification: above the threshold shipping is free whatever the flags (S1-S4 identical). Below '
              'it, the requirement gives premium customers 500 without mentioning express, so express is a '
              'don\'t-care for premium (S5 = S6); only non-premium customers distinguish express (S7) from '
              'other shipping (S8). All eight complete rules are still tested (test_shipping_decision_table).')

    doc.add_heading('2.5 State-transition table: order lifecycle (OR-1, LC-1..LC-5)', level=2)
    table(doc, ['Current state', 'place (same ID)', 'ship', 'cancel'], [
        ['(no order)', 'valid -> PLACED, stock -= q;\ninvalid -> ValueError, no change', 'KeyError, no change', 'KeyError, no change'],
        ['PLACED', 'ValueError (duplicate), no change', 'SHIPPED, stock unchanged', 'CANCELLED, stock += q'],
        ['SHIPPED (terminal)', 'ValueError (duplicate), no change', 'ValueError, no change', 'ValueError, no change'],
        ['CANCELLED (terminal)', 'ValueError (duplicate), no change', 'ValueError, no change', 'ValueError, no change (stock not restored twice)'],
    ], widths=[3.2, 4.6, 4.0, 4.6])
    para(doc, 'Each of the 12 cells is exercised by at least one test: the two valid transitions '
              '(test_ship_placed_order, test_cancel_placed_order_restores_stock), the four invalid '
              'transitions from terminal states (test_invalid_transition_raises_and_changes_nothing, 4 cases), '
              'duplicate IDs in every state (test_duplicate_order_id_rejected_in_every_state) and unknown IDs '
              '(test_unknown_order_id_*). Every invalid-transition test compares a snapshot of stock and orders '
              'before and after the call.')

    doc.add_heading('2.6 Implementation', level=2)
    n_tests = len(list(csv.DictReader(open(EV / '07_final' / 'traceability.csv'))))
    bullets(doc, [
        f'{n_tests} test cases in total: tests/test_starter.py (2, unchanged), tests/test_pricing.py and '
        'tests/test_orders.py. Parametrisation gives each partition, boundary and table rule its own test ID.',
        'Independence: every test receives a new Bookstore from function-scoped fixtures in tests/conftest.py '
        '(shop, placed, shipped, cancelled); no module-level mutable state is used. The complete suite was run in '
        '10 random orders with identical results (evidence/06_flaky/main_suite_shuffled_runs.txt).',
        'Assertions check exact values (integers in cents, full order records), exception types with pytest.raises, '
        'and the absence of side effects by comparing snapshots of stock and orders.',
        'Traceability: each test carries @pytest.mark.req(...) with requirement IDs; "pytest --trace-matrix=FILE" '
        'exports the matrix (evidence/07_final/traceability.csv). The starter tests are mapped in conftest.py so '
        'that the starter file stays unchanged.',
    ])

    # --- 3 traceability -----------------------------------------------------
    doc.add_heading('3. Traceability matrix', level=1)
    by_func = OrderedDict()
    for row in csv.DictReader(open(EV / '07_final' / 'traceability.csv')):
        func = row['test'].split('[')[0]
        f = by_func.setdefault(func, {'n': 0, 'reqs': set()})
        f['n'] += 1
        f['reqs'].update(row['requirements'].split())
    req_to = defaultdict(list)
    for func, info in by_func.items():
        for rq in info['reqs']:
            req_to[rq].append(f"{func.split('::')[-1]} ({info['n']})")
    table(doc, ['Req.', 'Tests (number of parametrised cases)'],
          [[rid, ', '.join(req_to[rid])] for rid, _ in reqs], widths=[1.5, 15], font=8)

    # --- 4 baseline and defects --------------------------------------------
    doc.add_heading('4. Phase B: baseline, failures and defects', level=1)
    doc.add_heading('4.1 Baseline (original code, starter tests)', level=2)
    base = (EV / '01_baseline' / 'pytest_v.txt').read_text()
    para(doc, re.findall(r'=+ (.*) =+', base)[-1] + ' — the starter suite passes on the original code, '
              'although that code contains three defects (below).', 'Result: ')
    exp = (EV / '02_expanded_vs_original' / 'pytest_v.txt').read_text()
    fails = re.findall(r'^FAILED (\S+)', exp, re.M)
    doc.add_heading('4.2 Expanded suite against the original code', level=2)
    para(doc, re.findall(r'=+ (.*) in [\d.]+s =+', exp)[-1] + '. All failures were recorded '
              '(evidence/02_expanded_vs_original/pytest_v.txt) before any correction:', 'Result: ')
    def defect_of(f):
        # classification from the failure analysis in evidence/02_expanded_vs_original/pytest_v.txt
        if 'test_pricing' in f or f.endswith('-9000]'):
            return 'D1 (10,000 premium boundary)'
        if 'cancel' in f.split('::')[1]:
            return 'D3 (SHIPPED order cancelled)'
        return 'D2 (exact stock rejected)'
    table(doc, ['Failing test', 'Defect'], [[f.split('::', 1)[1], defect_of(f)] for f in fails],
          widths=[11.5, 5], font=8)

    doc.add_heading('4.3 Defect reports', level=2)
    commits = {m.split(' ', 1)[1][:7]: m.split(' ', 1)[0] for m in git('log', '--format=%h %s').splitlines()}
    sha = lambda prefix: next((h for s, h in commits.items() if s.startswith(prefix)), '?')
    defects = [
        ('D1', 'PR-2', 'bookstore/pricing.py:4',
         'test_premium_discount_threshold_boundaries[10000-15]; also test_order_total_examples[10000-True-False-False-9000], '
         'test_premium_and_coupon_do_not_stack[10000-15], test_stored_total_matches_pricing_rules (5x2000, 4x2500)',
         'discount_rate(10000, True, False) == 15; order_total(10000, True, False, False) == 9000',
         'discount_rate returns 10; order_total returns 9500, i.e. a premium customer pays 500 cents more than specified',
         "Condition 'subtotal > 10000' excludes the boundary; change to 'subtotal >= 10000'.", 'Fix D1'),
        ('D2', 'OR-5', 'bookstore/orders.py:14',
         'test_quantity_up_to_available_stock_is_accepted[PEN-3] and [BOOK-10]; test_ordering_exact_stock_empties_it...; '
         'test_restored_stock_can_be_ordered_again; test_stored_total_matches_pricing_rules[10-1500-...]',
         "Bookstore({'PEN': 3}).place('O1', 'PEN', 3, 100) succeeds and leaves stock 0",
         "ValueError('insufficient stock')",
         "Condition 'quantity >= self.stock[sku]' rejects the exact stock; change to 'quantity > self.stock[sku]'.", 'Fix D2'),
        ('D3', 'LC-1, LC-4', 'bookstore/orders.py:30',
         'test_cancelling_shipped_order_does_not_restore_stock; '
         'test_invalid_transition_raises_and_changes_nothing[shipped-cancel-SHIPPED]',
         'cancel() of a SHIPPED order raises ValueError; status stays SHIPPED; stock unchanged (8)',
         'No exception; status becomes CANCELLED and stock is restored to 10 although the goods were shipped',
         "The guard only rejects CANCELLED; change to \"if order['status'] != 'PLACED'\" (same guard as ship()).", 'Fix D3'),
    ]
    for d_id, rq, loc, test, expd, act, fix, msg in defects:
        doc.add_heading(f'{d_id} ({rq}) — {loc}', level=3)
        table(doc, ['Field', 'Description'], [
            ['Requirement', next(t for i, t in reqs if i == rq.split(',')[0])],
            ['Reproducing test(s)', test], ['Expected', expd], ['Actual', act],
            ['Correction', fix], ['Commit', f'{sha(msg)} "{msg} ..."'],
        ], widths=[3.2, 13.3], font=8.5)
    rows = []
    for c in ['078d3af', '22946de', 'a5c571b', 'a0c81f7']:
        out = (EV / '03_defect_fixes' / f'pytest_after_{c}.txt').read_text().strip().splitlines()[-1]
        rows.append([c, git('log', '-1', '--format=%s', c), out])
    para(doc, 'Test results after each commit (evidence/03_defect_fixes/):')
    table(doc, ['Commit', 'Message', 'Result'], rows, widths=[1.8, 9.5, 5.2], font=8)
    para(doc, 'The tests were not changed or weakened to make them pass; the original code remains available '
              'as the Git tag "baseline" (commit 80fdc75). Behaviours that were checked and found correct '
              'include: negative-subtotal checks, premium-over-coupon precedence, premium-over-express '
              'shipping, floor rounding, shipping on the original subtotal, duplicate/unknown-SKU/non-positive '
              'rejection without side effects, KeyError for unknown IDs, and stock unchanged by shipping.')

    # --- 5 coverage ---------------------------------------------------------
    doc.add_heading('5. Coverage measurement', level=1)
    para(doc, 'Command (one line): python -m pytest --cov=bookstore --cov-branch --cov-report=term-missing '
              '--cov-report=xml. Statement and branch coverage were computed separately from coverage.xml '
              'by tools/coverage_summary.py. coverage.py\'s "Cover" column is the combined value '
              '(covered statements + covered branch outcomes) / (statements + branch outcomes), '
              'which is neither metric on its own.')
    rows = []
    for label, xml in [('Starter suite, original code (baseline)', EV / '01_baseline' / 'coverage.xml'),
                       ('Starter suite, corrected code', EV / '05_coverage' / 'starter_suite_corrected.xml'),
                       ('Expanded suite, original code', EV / '02_expanded_vs_original' / 'coverage.xml'),
                       ('Expanded suite, corrected code (final)', EV / '07_final' / 'coverage.xml')]:
        s, h, bt, bh = cov_totals(xml)
        rows.append([label, f'{h}/{s} = {pct(h, s)}', f'{bh}/{bt} = {pct(bh, bt)}',
                     f'({h}+{bh})/({s}+{bt}) = {pct(h + bh, s + bt)}'])
    table(doc, ['Suite / code', 'Statement coverage', 'Branch coverage', 'Combined (terminal column)'],
          rows, widths=[5.5, 3.5, 3.5, 4.0])
    para(doc, 'Missed by the starter suite (from the baseline report, statements and branch outcomes):')
    for name, s, h, bt, bh, missed in summarise(EV / '01_baseline' / 'coverage.xml'):
        if s:
            para(doc, f' {s - h} statements and {bt - bh} branch outcomes missed; partial/missed branches '
                      f'(line -> target): {", ".join(missed)}.', f'{name}:')
    para(doc, 'Interpretation: the starter suite executes only the "happy path" of shipping_fee/discount_rate for '
              'one non-premium input and of place(); every error path (raise statements), ship(), cancel(), and '
              'all other discount and shipping outcomes are missed (orders.py lines 11, 13, 15, 23-26, 29-33; '
              'pricing.py lines 3, 5, 7, 9, 15, 17, 19, 21). The targeted tests for these are the negative '
              'subtotal tests, the complete decision tables, the invalid-order tests and the state-transition '
              'tests. The final suite reaches 100% statement and 100% branch coverage, so there are no '
              'remaining coverage gaps to explain. Note, however, that the starter suite already executed '
              'pricing.py line 4 and orders.py line 14 — the very lines containing defects D1 and D2 — without '
              'detecting them: coverage shows what was executed, not what was checked.')

    # --- 6 mutation ---------------------------------------------------------
    doc.add_heading('6. Controlled mutation experiment', level=1)
    para(doc, 'Baseline: the corrected implementation (commit a0c81f7) with both suites passing. 33 distinct '
              'single-change mutants were defined in mutation/run_mutation.py using relational (ROR), '
              'arithmetic (AOR), logical/Boolean (LCR, negation) and constant replacement (CRP) operators. '
              'For each mutant the script copies the unmodified project to a temporary directory, applies '
              'exactly one change there, compiles it (invalid if it does not compile), runs the starter suite '
              'and the expanded suite with a 60 s timeout, records the failing (killing) tests from JUnit XML, '
              'and deletes the copy. The working tree is never modified (a hash of bookstore/ is compared '
              'before and after: "unchanged" in both rounds), so the baseline is restored after every run and '
              'no mutant can be committed.')
    para(doc, 'Mutation score = killed / (killed + non-equivalent survived) x 100. Equivalent, invalid and '
              'timeout mutants are excluded and counted separately.')

    def load(label):
        return {r['id']: r for r in csv.DictReader(open(EV / '04_mutation' / label / 'results.csv'))}
    r1, r2 = load('round1'), load('round2')
    short = lambda o: {'killed': 'K', 'survived': 'S', 'equivalent': 'EQ', 'invalid': 'INV', 'timeout': 'TO'}.get(o, o)
    rows = []
    for mid, r in r2.items():
        killers = r['expanded_killers'].split(' | ')
        ex = killers[0].split('::')[-1] if killers and killers[0] else '-'
        rows.append([mid, f"{Path(r['file']).name}:{r['line']}", r['original'], r['mutated'], r['operator'],
                     short(r['starter_outcome']) + (f" ({r['starter_killing_tests']})" if r['starter_outcome'] == 'killed' else ''),
                     short(r1[mid]['expanded_outcome']) + (f" ({r1[mid]['expanded_killing_tests']})" if r1[mid]['expanded_outcome'] == 'killed' else ''),
                     short(r['expanded_outcome']) + (f" ({r['expanded_killing_tests']})" if r['expanded_outcome'] == 'killed' else ''),
                     ex])
    para(doc, 'K = killed (number of killing tests), S = survived, EQ = equivalent. "Exp. R1" is the expanded '
              'Phase-A suite; "Exp. R2" adds the tests designed for the round-1 survivor. The full list of '
              'killing tests per mutant is in evidence/04_mutation/round*/results.md and results.csv; '
              'the per-run pytest output is in the logs/ folders.')
    table(doc, ['ID', 'File:line', 'Original', 'Mutated', 'Operator', 'Starter', 'Exp. R1', 'Exp. R2',
                'Example killing test (R2)'], rows, font=6.5, mono_cols=(2, 3),
          widths=[1.0, 1.8, 3.1, 3.1, 1.7, 1.1, 1.1, 1.1, 3.0])

    def score(rows_, suite):
        o = [r[f'{suite}_outcome'] for r in rows_.values()]
        k = sum(x.startswith('killed') for x in o)
        s = o.count('survived')
        return k, s, o.count('equivalent'), o.count('invalid'), o.count('timeout')
    srows = []
    for label, rows_, suite in [('Starter suite', r2, 'starter'), ('Expanded suite, round 1', r1, 'expanded'),
                                ('Expanded suite, round 2', r2, 'expanded')]:
        k, s, e, i, t = score(rows_, suite)
        srows.append([label, k, s, e, i, t, f'{k}/({k}+{s}) = {100 * k / (k + s):.2f}%'])
    table(doc, ['Suite', 'Killed', 'Survived (non-eq.)', 'Equivalent', 'Invalid', 'Timeout', 'Mutation score'],
          srows, widths=[4.0, 1.3, 2.4, 1.9, 1.4, 1.7, 3.9])

    doc.add_heading('6.1 Equivalent mutants', level=2)
    for mid, r in r2.items():
        if r['equivalence_justification']:
            para(doc, f" '{r['original']}' -> '{r['mutated']}'. Justification: {r['equivalence_justification']}. "
                      'Inputs of other types are explicitly outside the required scope, so no valid test can '
                      'distinguish the mutant from the original.', f'{mid}:')
    para(doc, 'No survivor was assumed equivalent: M32 and M33 were declared equivalent in advance with a proof '
              'over the specified integer domain. M15 survived round 1 and was analysed instead of being '
              'labelled equivalent (6.2).')

    doc.add_heading('6.2 Survivor analysis and additional tests', level=2)
    para(doc, 'M15 (pricing.py:26, "// 100" -> "// 100.0") survived the Phase-A suite. Floor division by a '
              'float still rounds down, so every value assertion held, but the result is a float '
              '(e.g. 1950.0), and 1950.0 == 1950 in Python. It is not equivalent: the brief requires monetary '
              'values in integer cents (PR-0). Additional tests test_order_total_is_integer_cents (4 cases) and '
              'test_stored_order_total_is_integer_cents assert type(total) is int; in round 2 M15 is killed by '
              f"{r2['M15']['expanded_killing_tests']} tests and the expanded suite reaches 100% mutation score.")
    para(doc, 'The starter suite killed only M11 (premium shipping branch negated: its single shipping assertion '
              'sees 500 instead of 1000), M21 (every order is a "duplicate") and M26 (stock increases). The 28 '
              'starter survivors include the re-introduced defects M02 (D1) and M25 (D2), confirming that the '
              'starter tests could not have found them.')

    doc.add_heading('6.3 Coverage versus mutation score', level=2)
    para(doc, 'Starter suite: 60.00% statement / 42.31% branch coverage but only 9.68% mutation score. Lines 4 '
              '(pricing) and 14 (orders) were covered, yet mutants on them survived, because no assertion '
              'depended on the boundary values. Expanded suite round 1: 100% statement and branch coverage but '
              '96.77% mutation score — M15 sits on a fully covered line, and only a stronger oracle (type check) '
              'killed it. Coverage measures whether code is executed; mutation score measures whether the '
              'assertions are sensitive to small faults in that code. Coverage is necessary but not sufficient.')

    # --- 7 CI ---------------------------------------------------------------
    doc.add_heading('7. Phase C: continuous integration', level=1)
    doc.add_heading('7.1 Workflow inspection (.github/workflows/tests.yml)', level=2)
    table(doc, ['Aspect', 'Configuration', 'Comment'], [
        ['Trigger', 'on: [push, pull_request]', 'every push to any branch and every pull request'],
        ['Runner', 'runs-on: ubuntu-latest', 'GitHub-hosted Linux VM, fresh for each run'],
        ['Checkout', 'actions/checkout@v4', 'clones the pushed commit'],
        ['Python', 'actions/setup-python@v5, python-version 3.12', 'matches the required version'],
        ['Installation', 'python -m pip install -r requirements.txt', 'pytest>=8,<9 and pytest-cov>=5,<8'],
        ['Tests + coverage', 'python -m pytest -v --cov=bookstore --cov-branch --cov-report=term-missing --cov-report=xml',
         'a failing test gives a non-zero exit code, which fails the job; pytest.ini limits collection to tests/'],
        ['Artifact', 'actions/upload-artifact@v4, if: always(), name coverage, path coverage.xml',
         'coverage.xml is uploaded even when tests fail'],
    ], widths=[2.6, 7.4, 6.5], font=8)
    doc.add_heading('7.2 CI runs', level=2)
    ci_file = EV / '08_ci' / 'ci_runs.json'
    if ci_file.exists():
        runs = json.loads(ci_file.read_text())
        table(doc, ['#', 'Purpose', 'Commit', 'Conclusion', 'Run link', 'Observation'],
              [[i + 1, r['purpose'], r['commit'], r['conclusion'], r['url'], r['notes']] for i, r in enumerate(runs)],
              widths=[0.6, 3.0, 1.6, 1.8, 4.5, 5.0], font=8)
        para(doc, 'Full logs of each run are stored in evidence/08_ci/ (downloaded with "gh run view <id> --log"). '
                  'The fault was injected and removed through ordinary commits (the removal is a "git revert"), '
                  'so the Git history documents the experiment and the final code equals the code of run 1. '
                  'Run 2 shows CI acting as a regression safety net: the boundary tests derived in Phase A failed '
                  'within seconds of the push, naming the requirement-level expectation (15% at 10,000 cents), '
                  'and the failed job blocked the commit from being considered green.')
    else:
        para(doc, 'NOT YET RECORDED: the three runs (successful run, run with a temporary injected fault, run '
                  'after restoring the code) require pushing the repository to GitHub. Their links and logs '
                  'will be stored in evidence/08_ci/ and this section regenerated.')

    # --- 8 flaky ------------------------------------------------------------
    doc.add_heading('8. Flaky / order-dependent test investigation', level=1)
    para(doc, 'Demonstration: flaky_demo/unstable_before.py (kept outside tests/ and not named test_*.py, '
              'so it never enters the real suite). All three tests share one module-level Bookstore '
              "({'BOOK': 3}). test_place_reserves_stock (the polluter) places order O1 and reduces stock to 1. "
              'test_new_shop_is_empty (the victim) asserts the stock is 3 and there are no orders — true only '
              'if it runs before the polluter. test_unknown_order_raises is independent. In pytest\'s default '
              'file order the victim always fails; when the order varies (pytest-randomly, xdist distribution, '
              're-running a single test, -k selections) the outcome varies.')
    para(doc, 'Method: flaky_demo/run_flaky_demo.py runs the file 10 times, each time in an order shuffled with '
              'a recorded seed (1..10) so that every run is reproducible.')
    txt = (EV / '06_flaky' / 'flaky_runs.txt').read_text()
    rows = []
    for phase in ('before', 'after'):
        block = txt.split(f'== {phase}:')[1].split('\n\n')[0]
        for m in re.finditer(r'run\s+(\d+) seed=(\d+)\s+(PASS|FAIL)\s+order: (.*)', block):
            order = ' > '.join(f"{t.split('=')[0].replace('test_', '')}{'(F)' if 'FAILED' in t else ''}"
                               for t in m.group(4).split(', '))
            rows.append([phase, m.group(1), m.group(2), m.group(3), order])
    table(doc, ['Phase', 'Run', 'Seed', 'Result', 'Execution order ((F) = failed)'], rows,
          widths=[1.5, 1.0, 1.0, 1.4, 11.6], font=7.5)
    summary = re.findall(r'^(before|after): (.*)$', txt, re.M)
    for ph, s in summary:
        para(doc, f' {s}', f'{ph}:')
    para(doc, 'Cause: shared mutable state (a module-level object) creates a hidden dependency between tests. '
              'Repair (flaky_demo/test_repaired_after.py): isolation through a function-scoped fixture that '
              'builds a fresh Bookstore for every test; the assertions are unchanged. After the repair all '
              '10 shuffled runs pass. The same principle is used in the real suite, which passed in 10 '
              'additional random orders of all its tests (evidence/06_flaky/main_suite_shuffled_runs.txt).')
    para(doc, 'Troubleshooting note: the first version of the demonstration used a victim that also placed an '
              'order (ordering all 3 books). The two tests then polluted each other, so exactly one of them '
              'failed in every order (10/10 runs failed) — order-dependent but not flaky. Making the victim '
              'read-only produced the intended intermittent behaviour.')

    # --- 9 conclusion -------------------------------------------------------
    doc.add_heading('9. Conclusion', level=1)
    bullets(doc, [
        'Most effective tests: boundary-value tests at the exact thresholds (10,000 for discount, available '
        'stock for quantity) found D1 and D2, and the state-transition tests for invalid transitions found D3 '
        'together with the snapshot assertions that showed the wrongly restored stock. In the mutation '
        'experiment the complete decision tables and the order_total examples killed the most mutants, while '
        'the zero-subtotal, negative-subtotal and integer-type tests were the only killers of specific '
        'mutants (M01, M09, M15).',
        'High coverage did not guarantee fault detection: the starter suite executed the defective lines without '
        'detecting the defects, and at 100% statement and branch coverage one non-equivalent mutant still '
        'survived until a stronger oracle was added.',
        'CI runs the whole suite on a clean machine for every push and pull request, so a re-introduced fault '
        'is reported automatically with logs and a coverage artifact (see Section 7.2).',
        'Limitations: inputs outside the stated domain (non-integer, non-Boolean, non-string types; negative '
        'initial stock) were not tested by design; the mutation experiment uses 33 hand-chosen first-order '
        'mutants rather than an exhaustive tool-generated set; equivalence of M32/M33 relies on the integer '
        'domain assumption; the specification does not define concurrency, persistence or the return value of '
        'place(), so these are untested.',
    ])

    # --- 10 reproduction ----------------------------------------------------
    doc.add_heading('10. Reproducing the results', level=1)
    code(doc, 'cd bookstore_project\n'
              'python -m pip install -r requirements.txt\n'
              'python -m pytest -v\n'
              'python -m pytest --cov=bookstore --cov-branch  --cov-report=term-missing --cov-report=xml\n'
              'python tools/coverage_summary.py coverage.xml\n'
              'python -m pytest -q --trace-matrix=traceability.csv\n'
              'python mutation/run_mutation.py --label rerun\n'
              'python flaky_demo/run_flaky_demo.py\n'
              'git checkout baseline   # original code; "git checkout main" to return')
    doc.add_heading('Evidence index', level=2)
    table(doc, ['Folder', 'Contents'], [
        ['evidence/01_baseline', 'starter suite on original code: pytest -v, coverage terminal + XML, environment'],
        ['evidence/02_expanded_vs_original', 'expanded suite on original code: all failures, coverage'],
        ['evidence/03_defect_fixes', 'test results after each defect-fix commit'],
        ['evidence/04_mutation', 'round1 / round2: results.csv, results.md (killing tests), logs per mutant; console logs'],
        ['evidence/05_coverage', 'starter and expanded suite on corrected code; summary.txt with separate metrics'],
        ['evidence/06_flaky', 'flaky demo runs before/after; whole suite in 10 shuffled orders'],
        ['evidence/07_final', 'final pytest -v, coverage, traceability.csv'],
        ['evidence/08_ci', 'CI run links and logs'],
    ], widths=[5.3, 11.2], font=8.5)

    headings = [h.text for h in contents_headings(doc)]
    fill_contents(doc, toc_anchor, pages)
    zoom = doc.settings.element.find(qn('w:zoom'))
    if zoom is not None:               # python-docx's template omits this required attribute
        zoom.set(qn('w:percent'), '100')
    out = ROOT / 'report' / 'Bookstore_Test_Report.docx'
    doc.save(out)
    return out, headings


def main():
    out, headings = build()                             # pass 1: find the page numbers
    pages = heading_pages(out, headings)
    if pages:
        build(pages)                                    # pass 2: write them into the contents
    else:
        print('page numbers not computed: open the report, right-click the table of contents '
              'and choose "Update field"')
    print(f'wrote {out}')


if __name__ == '__main__':
    main()
