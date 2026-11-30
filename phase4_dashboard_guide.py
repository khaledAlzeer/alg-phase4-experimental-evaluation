"""Rebuild the Phase 4 dashboard guide from ACTUAL expanded run CSVs and figures.

Use only AFTER Windows full 26-case run, independent audit and plot generation:
    python phase4_dashboard_guide.py
Existing PDF is not changed if expanded measurements have not been generated.
"""
from __future__ import annotations

from pathlib import Path
import json
import os
from xml.sax.saxutils import escape

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak, HRFlowable

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / 'results'
FIGURES = ROOT / 'figures'
DEST = ROOT / 'Phase4_Dashboard_Complete_Guide.pdf'
navy = colors.HexColor('#17314a')
teal = colors.HexColor('#167d90')
muted = colors.HexColor('#57677a')
pale = colors.HexColor('#eff4f8')

font_reg = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
font_bold = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
if not (Path(font_reg).is_file() and Path(font_bold).is_file()):
    # Matplotlib bundles DejaVu across Windows, Linux and macOS installations.
    try:
        from matplotlib import get_data_path
        fallback = Path(get_data_path()) / 'fonts' / 'ttf'
        font_reg = str(fallback / 'DejaVuSans.ttf')
        font_bold = str(fallback / 'DejaVuSans-Bold.ttf')
    except ImportError:
        pass
if Path(font_reg).is_file() and Path(font_bold).is_file():
    pdfmetrics.registerFont(TTFont('DV', font_reg))
    pdfmetrics.registerFont(TTFont('DV-Bold', font_bold))
    reg, bold = 'DV', 'DV-Bold'
else:
    reg, bold = 'Helvetica', 'Helvetica-Bold'

styles = {
    'hero': ParagraphStyle('hero', fontName=bold, fontSize=21, leading=28, textColor=navy, spaceAfter=18),
    'sub': ParagraphStyle('sub', fontName=bold, fontSize=12.5, leading=18, textColor=teal, spaceBefore=12, spaceAfter=7),
    'body': ParagraphStyle('body', fontName=reg, fontSize=9, leading=14.5, textColor=navy, spaceAfter=8),
    'small': ParagraphStyle('small', fontName=reg, fontSize=8, leading=11.5, textColor=muted, spaceAfter=6),
    'head': ParagraphStyle('head', fontName=bold, fontSize=8, leading=10.5, textColor=colors.white),
    'cell': ParagraphStyle('cell', fontName=reg, fontSize=7.6, leading=11, textColor=navy),
}


def p(text, kind='body'):
    return Paragraph(text, styles[kind])


def text(t, kind='body'):
    story.append(p(t, kind))


def heading(t):
    text(escape(t), 'sub')


def table(columns, rows, widths):
    data = [[p(escape(str(c)), 'head') for c in columns]]
    data.extend([[p(escape(str(v)), 'cell') for v in row] for row in rows])
    t = Table(data, colWidths=widths, repeatRows=1, hAlign='LEFT')
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0),(-1,0),navy),
        ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,pale]),
        ('VALIGN',(0,0),(-1,-1),'TOP'),
        ('LEFTPADDING',(0,0),(-1,-1),8),
        ('RIGHTPADDING',(0,0),(-1,-1),7),
        ('TOPPADDING',(0,0),(-1,-1),8),
        ('BOTTOMPADDING',(0,0),(-1,-1),8),
    ]))
    story.append(t)
    story.append(Spacer(1,9))


def footer(canvas, doc):
    canvas.saveState()
    width, height = A4
    canvas.setStrokeColor(teal)
    canvas.line(40,height-33,width-40,height-33)
    canvas.setFont(reg,7.5)
    canvas.setFillColor(muted)
    canvas.drawString(40,25,'ALG | Phase 4 dashboard guide | expanded Windows experimental evaluation')
    canvas.drawRightString(width-40,25,str(doc.page))
    canvas.restoreState()


def figure(filename, explanation):
    f = FIGURES / filename
    if not f.is_file():
        raise SystemExit(f'Missing new figure {filename}: run phase4_plots.py first')
    from PIL import Image as PILImage
    with PILImage.open(f) as img:
        iw, ih = img.size
    width = min(500, 245*iw/ih)
    height = width*ih/iw
    story.append(Image(str(f), width=width, height=height, hAlign='CENTER'))
    text(escape(explanation), 'small')


raw_file = RESULTS / 'phase4_run_level.csv'
raw = pd.read_csv(raw_file)
summary = pd.read_csv(RESULTS / 'phase4_summary.csv')
tuning = pd.read_csv(RESULTS / 'phase4_tuning_runs.csv')
stats = pd.read_csv(RESULTS / 'phase4_statistics.csv')
checks = json.loads((RESULTS / 'phase4_verification.json').read_text(encoding='utf-8'))
if (len(raw), raw.instance.nunique(), len(summary), len(tuning), len(stats)) != (2340,26,78,540,26):
    raise SystemExit('Expanded 26-case/2340-record Windows results not found. Do not regenerate the PDF yet.')
if not checks.get('passed') or not raw.feasible.astype(bool).all():
    raise SystemExit('Expanded experiment verification/feasibility failed.')
if not all((FIGURES / f'fig{i:02d}_{name}.png').exists() for i,name in enumerate([
    'convergence','objective_comparison','execution_time','fitness_boxplot','best_schedule',
    'parameter_heatmap','mutation_sensitivity','gap_by_size'],1)):
    raise SystemExit('One or more updated plots are missing.')
if min((FIGURES / f'fig{i:02d}_{name}.png').stat().st_mtime_ns for i,name in enumerate([
    'convergence','objective_comparison','execution_time','fitness_boxplot','best_schedule',
    'parameter_heatmap','mutation_sensitivity','gap_by_size'],1)) < raw_file.stat().st_mtime_ns:
    raise SystemExit('At least one figure predates new run-level CSV. Regenerate plots first.')

story=[]
text('PHASE 4 | DASHBOARD', 'sub')
text('Complete Functional Guide — Expanded 26-Case Evaluation', 'hero')
story.append(HRFlowable(width='100%',thickness=3,color=teal,spaceAfter=14))
text('<b>University:</b> Al-Zaytoonah University of Jordan | Algorithms course | Dr. Katrina')
text('<b>Project:</b> Task Scheduling using a Genetic Algorithm with Greedy Feasibility Repair')
text('<b>Team:</b> Khaled Alzeer, Heba Alshawish, Mohammad Jaber')
text('<b>Dashboard:</b> https://alg-phase4-evaluation.streamlit.app/ | <b>Entry point:</b> phase4_dashboard.py')
text('<b>Evidence source:</b> recorded full run-level CSVs and regenerated PNG figures in this same repository; no benchmark is executed by the dashboard.')
heading('Verified experiment inventory')
table(['Quantity','Recorded value'],[
    ('Final benchmark cases','26 = 9 original overlap profiles + original 111 PTSP interval extract + 16 Phase 3 synthetic scaling cases'),
    ('Measured method/case records','2,340 = 26 × 3 methods × 30 observations'),
    ('GA and random-search observations','780 GA, 780 Random-Repaired Search'),
    ('Exact Greedy timing repetitions','780 (deterministic quality; independently timed executions)'),
    ('Separate GA parameter study','540 = 2 tuning-only sizes × 3 populations × 3 mutations × 30 seeds'),
    ('Paired comparison statistics','26 matched-seed GA-versus-random tests; Bonferroni across 26 cases'),
],[200,306])
text('<b>Scientific caveat:</b> 200, 400, 800 and 1000-task CSVs are synthetic, deterministic extensions of one original 111-task benchmark extract. They are not newly acquired PTSP benchmarks. The exact earliest-finish Greedy solution is optimal for unweighted single-resource activity selection, not the complete PTSP staffing model.', 'small')
story.append(PageBreak())

heading('Purpose, source and navigation')
text('The Streamlit interface is a <b>read-only evidence viewer</b>. Navigating tabs, filtering sizes, selecting an instance or exporting tables does not recompute GA runs or alter the CSVs. The experimental pipeline is: verified Phase 3 inputs → phase4_experiments.py → results/phase4_*.csv and JSON → phase4_audit.py → phase4_plots.py → figures/ → PDF generators and this dashboard.')
heading('The five dashboard tabs')
table(['Tab','How to use it / what it shows'],[
    ('Overview','Select one of 26 instances, inspect exact optimum, GA mean, optimality gap and feasible rate. Filter grouped GA-versus-exact bars by task count: 25/60/111/200/400/800/1000. The bars are SIDE-BY-SIDE, never stacked.'),
    ('All 8 figures','Open each of the eight actual Matplotlib plots: convergence, objective comparison, runtime, variability, 1000-extended feasible schedule, two tuning charts and GA gap by task count.'),
    ('Individual runs','Filter to GA / Exact Greedy / Random-Repaired Search; browse each recorded seed, fitness, wall time, exact optimum, generation and evaluation count, plus one-sided paired Wilcoxon tests with adjusted p-values.'),
    ('Parameter analysis','Compare 40- and 80-task tuning-only instances. Separate settings grid: populations 20/30/60 and mutation rates 0.01/0.05/0.10; 540 measured records. These findings are not retrospectively applied to final default configuration.'),
    ('Evidence & reproducibility','Check complete-case counts, 30-run groups, feasibility, environment metadata, verification JSON, historical/genuine screenshots, and code commands for independent reproduction.'),
],[125,381])
heading('What the top four metric cards mean')
text('Exact optimum = earliest-finish Greedy maximum feasible task count. GA mean fitness = mean selected tasks across 30 seeds. GA gap (%) = 100 × (exact optimum − GA mean) / exact optimum. Feasible solutions (%) = percentage of non-overlapping schedules in that selected dataset.')
text('Higher fitness is better; lower gap and measured runtime are better. Exact Greedy is not a stochastic method, so its 30 records are timing repetitions, not 30 different randomized solutions.', 'small')
story.append(PageBreak())

heading('Figures 1–2: Convergence and objective quality')
figure('fig01_convergence.png','Figure 1. Generation index on X; average best-so-far selected task count on Y. Four series: 111-average, 400-average, 1000-average, and 1000-best. Each series aggregates 30 seeds; completed trajectories are padded flat to 100 generations.')
figure('fig02_objective_comparison.png','Figure 2. X = all 26 verified cases; Y = mean feasible tasks across 30 runs. Each cluster compares GA, Random-Repaired Search, and exact Greedy. Open the PNG at native resolution to inspect 26 labels.')
story.append(PageBreak())
heading('Figures 3–4: Wall time and stochastic variation')
figure('fig03_execution_time.png','Figure 3. X = 26 benchmark cases; Y = mean Windows wall time (milliseconds, log scale), three methods. Sub-millisecond exact Greedy times can be measurement-sensitive.')
figure('fig04_fitness_boxplot.png','Figure 4. X = six representative average-overlap cases (60, 111, 200, 400, 800, 1000); Y = achieved fitness as a percentage of exact optimum (higher better). Boxes summarize GA and random repaired search over 30 seeds.')
story.append(PageBreak())
heading('Figures 5–6: Valid interval selection and tuning heatmap')
figure('fig05_best_schedule.png','Figure 5. Feasible task intervals from the recorded best GA run on the synthetic 1000-extended case. X = numeric benchmark task time (NOT execution time); Y = selected task IDs. Adjacent intervals may meet at endpoints.')
figure('fig06_parameter_heatmap.png','Figure 6. X = bit mutation probability, Y = population count; cell color and label = mean gap (%) on the separate 80-task tuning-only case, lower is better.')
story.append(PageBreak())
heading('Figures 7–8: Mutation sensitivity and size scaling')
figure('fig07_mutation_sensitivity.png','Figure 7. X = mutation rate, Y = mean relative gap (%) on the tuning-only 80-task case; independent curves show populations 20, 30 and 60.')
figure('fig08_gap_by_size.png','Figure 8. X = task count 25, 60, 111, 200, 400, 800, 1000; Y = GA mean gap (%) from exact Greedy. Lines show best/average/worst OVERLAP patterns, not theoretical runtime complexity.')
story.append(PageBreak())
heading('Reproduction and publication checks')
table(['Order','Command'],[
    ('1. Unit tests','python -m unittest -v test_alg test_phase4'),
    ('2. Full Windows measurements','python -u phase4_experiments.py 2>&1 | tee results/phase4_windows_scaled_full_run_log.txt'),
    ('3. Independent saved-data audit','python phase4_audit.py'),
    ('4. Regenerate all 8 real figures','python phase4_plots.py'),
    ('5. Scientific PDF','python phase4_report.py'),
    ('6. Instructor file guide','python phase4_file_guide.py'),
    ('7. This dashboard guide','python phase4_dashboard_guide.py'),
    ('8. Local UI','python -m streamlit run phase4_dashboard.py'),
],[183,323])
text('The old screenshot `screenshots/01_unit_tests_windows.png` documents the historical 19-test run before Phase 4 scaling. It is not evidence that new 26-case tests or expanded experiments passed. Capture a new genuine Windows terminal screenshot and a browser screenshot of the revised live dashboard before final submission.')
text('Keep the original 900-run historical results in the external backup; do not mix their timing columns with the fresh 2,340-run Windows results. Regenerate the scientific PDF and this guide only after the complete new run, independent audit and plots. Do not claim team member roles without confirmation.')
heading('Links')
text('Phase 4 dashboard: https://alg-phase4-evaluation.streamlit.app/')
text('Phase 4 source: https://github.com/khaledAlzeer/alg-phase4-experimental-evaluation')
text('Phase 3 source and scaling: https://github.com/khaledAlzeer/task-scheduling-ga-greedy (commit 5c1b2d8)')
text('Original Mathprog-ORlib PTSP archive information: https://andreas-ernst.github.io/Mathprog-ORlib/info/readmePTSP.html')

if __name__ == '__main__':
    doc=SimpleDocTemplate(str(DEST),pagesize=A4,topMargin=51,bottomMargin=49,
        leftMargin=40,rightMargin=40,title='Phase 4 Dashboard Complete Functional Guide — Expanded Evaluation',
        author='Algorithms project team')
    doc.build(story,onFirstPage=footer,onLaterPages=footer)
    print('Generated',DEST,'from validated expanded saved results and regenerated figures')
