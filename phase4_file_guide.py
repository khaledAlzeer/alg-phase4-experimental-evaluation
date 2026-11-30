"""Regenerate Phase4_Project_File_Guide.pdf from the actual Phase 4 folder.

No fabricated screenshots, results, team assignments or benchmark numbers.
All file inventories are generated from Path.rglob() at execution time.
"""
from __future__ import annotations
from pathlib import Path
from datetime import datetime, timezone
import json, re, xml.sax.saxutils as escapeutil
import pandas as pd
from PIL import Image as PILImage
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, LongTable, TableStyle, Image, PageBreak, KeepTogether, HRFlowable

ROOT=Path(__file__).resolve().parent
DEST=ROOT/'Phase4_Project_File_Guide.pdf'
NAVY=colors.HexColor('#172e45'); TEAL=colors.HexColor('#147d90'); GREY=colors.HexColor('#617386'); BG=colors.HexColor('#edf4f7')
font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'; bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
if Path(font).exists():
    pdfmetrics.registerFont(TTFont('DVG',font));pdfmetrics.registerFont(TTFont('DVG-Bold',bold))
    REG='DVG';BOLD='DVG-Bold'
else:REG='Helvetica';BOLD='Helvetica-Bold'
PS={
 'hero':ParagraphStyle('hero',fontName=BOLD,fontSize=25,leading=32,textColor=NAVY,spaceAfter=16),
 'sub':ParagraphStyle('sub',fontName=BOLD,fontSize=12,leading=18,textColor=TEAL,spaceAfter=11),
 'h1':ParagraphStyle('h1',fontName=BOLD,fontSize=15,leading=21,textColor=NAVY,spaceBefore=10,spaceAfter=10,keepWithNext=True),
 'h2':ParagraphStyle('h2',fontName=BOLD,fontSize=10.5,leading=15,textColor=TEAL,spaceBefore=9,spaceAfter=6,keepWithNext=True),
 'body':ParagraphStyle('body',fontName=REG,fontSize=8.7,leading=13,textColor=NAVY,spaceAfter=9),
 'note':ParagraphStyle('note',fontName=REG,fontSize=7.8,leading=11.5,textColor=GREY,spaceAfter=8),
 'tiny':ParagraphStyle('tiny',fontName=REG,fontSize=7.15,leading=10.0,textColor=NAVY),
 'tinyB':ParagraphStyle('tinyB',fontName=BOLD,fontSize=7.15,leading=10.0,textColor=colors.white),
 'caption':ParagraphStyle('caption',fontName=REG,fontSize=7.8,leading=11.4,textColor=GREY,spaceAfter=5),
}
story=[]
def clean(x):return escapeutil.escape(str(x))
def P(txt,kind='body'):return Paragraph(txt,PS[kind])
def h1(t):story.append(P(clean(t),'h1'))
def h2(t):story.append(P(clean(t),'h2'))
def para(t):story.append(P(t))
def note(t):story.append(P(t,'note'))
def pg():story.append(PageBreak())
def make_table(head,body,widths):
    items=[[P(clean(x),'tinyB') for x in head]]+[[P(clean(x),'tiny') for x in rr] for rr in body]
    t=LongTable(items,colWidths=widths,repeatRows=1,hAlign='LEFT')
    t.setStyle(TableStyle([
        ('BACKGROUND',(0,0),(-1,0),NAVY),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,BG]),
        ('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5),
        ('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),
        ('LINEBELOW',(0,-1),(-1,-1),.4,colors.HexColor('#d2dce2')),
    ]));story.append(t);story.append(Spacer(1,10))
def pic(path,maxw=500,maxh=210):
    with PILImage.open(path) as im:w,h=im.size
    scale=min(maxw/w,maxh/h)
    return Image(str(path),width=w*scale,height=h*scale,hAlign='CENTER')
def header_footer(c,doc):
    c.saveState();w,h=A4;c.setStrokeColor(TEAL);c.setLineWidth(1)
    c.line(40,h-37,w-40,h-37);c.line(40,37,w-40,37)
    c.setFillColor(GREY);c.setFont(REG,7.5)
    c.drawString(40,h-29,'AL-ZAYTOONAH UNIVERSITY  |  ALGORITHMS PROJECT  |  PHASE 4')
    c.drawString(40,26,'Instructor file guide | Read directly against the included project tree')
    c.drawRightString(w-40,26,str(doc.page));c.restoreState()

raw=pd.read_csv(ROOT/'results/phase4_run_level.csv')
summ=pd.read_csv(ROOT/'results/phase4_summary.csv')
tun=pd.read_csv(ROOT/'results/phase4_tuning_runs.csv')
env=json.loads((ROOT/'results/phase4_environment.json').read_text())
checks=json.loads((ROOT/'results/phase4_verification.json').read_text())
assert len(raw)==2340 and raw.instance.nunique()==26 and len(tun)==540 and raw.feasible.astype(bool).all() and checks['passed'], 'Expanded Windows results must exist before PDF generation.'

figure_info=[
 ('fig01_convergence.png','Figure 1: GA convergence','X: generation (0 to 100; runs ending early are padded flat). Y: mean best-so-far feasible task count (maximize).','Four GA curves for 111-average, 400-average, 1000-average and 1000-best; faint bands show 2.5th-97.5th run percentiles. A rising curve means improved solutions; a flat line shows stagnation or early completion. Data: phase4_convergence_history.csv.'),
 ('fig02_objective_comparison.png','Figure 2: quality across methods','X: 26 benchmark instances. Y: mean number of scheduled tasks across 30 observations (maximize).','Three side-by-side bars per instance: GA, Random-Repaired Search, and exact Greedy. Exact Greedy is the proven optimum for the simplified unweighted one-resource model. Higher bars are better. Data: phase4_summary.csv.'),
 ('fig03_execution_time.png','Figure 3: runtime comparison','X: 26 benchmark instances. Y: mean elapsed seconds multiplied by 1000, shown as milliseconds on a LOGARITHMIC scale (lower is better).','Compares actual Windows per-run wall-clock times for GA, random search and exact Greedy. Values are hardware-dependent; very small Greedy timings are particularly sensitive to timer noise. Data: phase4_summary.csv.'),
 ('fig04_fitness_boxplot.png','Figure 4: repeated-run variability','X: six representative average-overlap benchmark instances including 200-1000 tasks, with GA and Random-Repaired Search side-by-side for each. Y: fitness as percent of exact optimum (100% is optimal; higher is better).','Shows medians, quartiles, whiskers and outliers from 30 seeds per stochastic method. Zero-variability/full-overlap cases were omitted to keep the plot readable. Data: phase4_run_level.csv.'),
 ('fig05_best_schedule.png','Figure 5: selected interval schedule','X: benchmark numeric start/finish times (NOT seconds of CPU runtime or clock time). Y: selected task IDs for the best recorded GA run on 1000-extended.','Each horizontal bar begins at the task start and ends at its finish. Bars do not overlap. This visual supports feasibility; it is not a runtime graph. Data: phase4_best_solutions.json.'),
 ('fig06_parameter_heatmap.png','Figure 6: population/mutation heatmap','X: per-bit mutation rate (0.01, 0.05, 0.10). Y: population size (20, 30, 60). Cell color/annotation: mean relative gap in %, LOWER is better.','Uses 80-task tuning-only data; each cell aggregates 30 GA runs. It evaluates parameter sensitivity, not final test-set improvements. Data: phase4_tuning_summary.csv.'),
 ('fig07_mutation_sensitivity.png','Figure 7: mutation-rate sensitivity','X: per-bit mutation rate. Y: mean relative optimality gap (%) on tuning-only 80-task instance; LOWER is better.','Separate lines for populations 20, 30 and 60; graph shows whether larger mutation changes solution quality under each population size. Data: phase4_tuning_summary.csv.'),
 ('fig08_gap_by_size.png','Figure 8: relative gap by size','X: number of tasks (25, 60, 111, 200, 400, 800, 1000). Y: GA mean relative gap (%) against proven exact Greedy optimum; LOWER is better.','Lines are best/average/worst OVERLAP PROFILES (not theoretical best/average/worst computational complexity). Shows size and overlap sensitivity of the default GA configuration. Data: phase4_summary.csv.'),
]
fig_by_name={n:(title,axes,meaning) for n,title,axes,meaning in figure_info}

root_desc={
 '.gitignore':'Git exclusions for .venv, cache and secret files; protects clean version control.',
 'alg.py':'UNCHANGED Phase 3 genetic algorithm, exact earliest-finish Greedy, feasibility repair and validation. Core source reference.',
 'data_io.py':'UNCHANGED Phase 3 import/validation utilities for original .dat, CSV, Excel, text input.',
 'phase4_experiments.py':'Main measured experiment runner: 2340 final records, 540 tuning runs, statistical calculations, reproducible seeds and checks.',
 'phase4_plots.py':'Creates the eight scientific PNG figures from saved experimental CSVs.',
 'phase4_report.py':'Regenerates Phase4_Experimental_Evaluation_Report.pdf from Windows CSV measurements, figures and hardware file.',
 'phase4_file_guide.py':'Regenerates this file-by-file and figure-by-figure instructor guide; scans the current project folder.',
 'phase4_dashboard.py':'Read-only Streamlit UI loading local measured CSV and PNG files; uses side-by-side quality bars.',
 'phase4_audit.py':'Independently recomputes 18 data-quality checks from saved final CSVs and source fingerprints.',
 'phase4_package.py':'Regenerates SHA-256 ARCHIVE_MANIFEST.json and the distributable standalone ZIP, verifying archive CRC and digests.',
 'test_alg.py':'Unmodified Phase 3 unittest suite: 12 tests of tasks, repair, GA and input parsing.',
 'test_phase4.py':'Seven new Phase 4 tests: dataset/source hashes, baselines, repeated-run counts and consistency.',
 'requirements.txt':'Allowed Python dependency ranges for installation on a clean virtual environment.',
 'README.md':'Project summary, methods, exact commands to reproduce, data provenance and submission caveats.',
 'SUBMISSION_CHECKLIST.md':'Honest task completion checklist for instructor submission.',
 'ARCHIVE_MANIFEST.json':'SHA-256 inventory of included source and experimental files; automatically refreshed when packaging.',
 'Phase4_Experimental_Evaluation_Report.pdf':'Scientific evaluation report with Parts 1-6, Windows run metrics, statistical tests and eight figures.',
 'Phase4_Project_File_Guide.pdf':'THIS English file guide: every file, folder, figure axis, screenshot and reproducibility flow.',
}
result_desc={
 'phase4_run_level.csv':'PRIMARY: 2340 individual runs; instance, algorithm, seed, fitness, proven optimum, gap, elapsed seconds, feasibility, evaluations, selected task IDs.',
 'phase4_summary.csv':'PRIMARY: 78 result groups (26 cases x 3 methods); best, mean, sample SD, worst, 95% confidence limits, mean time and feasible %.',
 'phase4_statistics.csv':'PRIMARY: per-instance paired Wilcoxon GA-vs-random results, p-values, rank-biserial effect size and adjusted p-values.',
 'phase4_paired_runs.csv':'780 seed-index GA/random pairs with matched number of objective evaluations and objective differences.',
 'phase4_convergence_history.csv':'Best-so-far GA fitness at every generation for all 780 GA runs.',
 'phase4_best_solutions.json':'Best observed GA chromosome/schedule per instance, selected jobs and coordinates for Figure 5.',
 'phase4_tuning_runs.csv':'PRIMARY: 540 individual GA tuning runs on 40-/80-task separate cases; parameters, seed, gap, time.',
 'phase4_tuning_summary.csv':'18 groups (2 tuning cases x 9 settings), mean fitness, SD, gap, time and 95% confidence limits.',
 'phase4_tuning_histories.csv':'Best-so-far GA fitness by generation across all 540 tuning runs.',
 'phase4_tuning_selection.json':'Descriptive choice of population/mutation using tuning-only data; NOT a tested final performance gain.',
 'phase4_environment.json':'Exact run timestamp, Windows OS/Python/library metadata, 30 seeds, GA settings, random-baseline budget and source hashes.',
 'phase4_verification.json':'Assertions that 2340/540 counts, all-feasible outputs, source hashes, deterministic replay checks passed.',
 'phase4_independent_audit.json':'Independent verification record: recomputed means, sample SDs, runtime, gap, seeds, feasibility and source digests.',
 'phase4_windows_scaled_full_run_log.txt':'NEW expanded Windows 26-case full run terminal log: 2340 final + 540 tuning records, captured from the student machine.',
 'phase4_windows_scaled_tests_log.txt':'NEW genuine test output from the expanded 26-case project.',
 'phase4_windows_scaled_plots_log.txt':'NEW figure-generation log after expanded CSV collection.',
 'phase4_windows_full_run_log.txt':'HISTORICAL 2026-11-25 Windows terminal log: 900 final + 540 tuning measurements, BEFORE scaling.',
 'phase4_windows_hardware.txt':'REAL Windows PowerShell evidence: i7-13620H, 15.73 GB RAM, Windows 11 Pro. Text encoded UTF-16.',
 'phase4_windows_packages.txt':'Recorded package versions from the historical 2026-11-25 Windows environment; refresh if dependencies change.',
 'phase4_windows_plots_log.txt':'HISTORICAL pre-expansion plot generation log for the old eight PNGs.',
 'quick_smoke_check_3_seeds.zip':'OPTIONAL archive of twelve quick_* smoke-check files (3 seeds per case); NOT 30-run submission findings.',
}

def desc_path(rel):
    path=Path(rel); name=path.name
    if rel in root_desc:return root_desc[rel]
    if rel.startswith('data/'):
        if name=='Data_10_51_111_66.dat':return 'Original Mathprog-ORlib PTSP .dat source; Jobs=111 extraction, not the full staffing problem solved here.'
        if name=='Khaled_Activity_Selection_Dataset_111.csv':return 'Original-derived 111 intervals, with task IDs; source checksum verified; 3 columns.'
        if name in ('PHASE4_DATA_MANIFEST.json','PHASE3_SCALING_MANIFEST.json'):return 'Verified data provenance, 111-task source, synthetic extension rules, SHA-256 fingerprints and exact optima.'
        if name.startswith('Khaled_Phase3_extended_'):return 'Synthetic repeat-and-time-shift interval extension from the 111-task source; independently fingerprinted, not an original published PTSP instance.'
        if name.startswith('tuning-'):return 'Separate synthetic non-overlapping tuning-only job intervals; held out from the 26 final instances.'
        m=re.fullmatch(r'Khaled_Phase3_(25|60|111|200|400|800|1000)_(best|average|worst)\.csv',name)
        if m:return f'{m.group(1)}-task {m.group(2)}-overlap derived instance; same Phase 3 deterministic generation rule and SHA-256.'
    if rel.startswith('figures/') and name in fig_by_name:return fig_by_name[name][0]+'; actual measured graph generated by phase4_plots.py.'
    if rel.startswith('results/'):return result_desc.get(name,'Auxiliary saved result or log file; inspect the raw content before interpretation.')
    if rel.startswith('screenshots/'):
        if name=='01_unit_tests_windows.png':return 'Genuine student-captured Windows VS Code/Git Bash screenshot of the original 19 unit tests passing.'
        if name=='SCREENSHOT_README.md':return 'Evidence status and truthful list of desktop screenshots still to capture.'
        return 'Screenshot provided in the project; confirm source and purpose before submission.'
    if rel.startswith('reference/'):
        return 'Original university Phase 4 assignment PDF used as the source for requirements.'
    return 'Supplementary project artifact.'

files=sorted(p for p in ROOT.rglob('*') if p.is_file() and not any(x in p.parts for x in ['.venv','__pycache__','.git']))
listed={str(p.relative_to(ROOT)) for p in files}
# This PDF is created at the end of document generation; count its future presence.
listed.add(DEST.name)
path_groups={k:sorted(p for p in listed if (p.split('/')[0] if '/' in p else '(root)')==k) for k in ['(root)','data','results','figures','screenshots','reference']}

story.append(Spacer(1,38));story.append(P('PHASE 4 / INSTRUCTOR FILE GUIDE','sub'))
story.append(P('What Each Folder, File<br/>and Figure Means','hero'))
story.append(HRFlowable(width='100%',thickness=3,color=TEAL,spaceAfter=22))
para('<b>Task Scheduling using a Genetic Algorithm with Greedy Feasibility Repair</b>')
para('This companion document provides a transparent map of the ACTUAL supplied Phase 4 project. Every graph and recorded metric comes from the bundled code and datasets; no imaginary desktop screenshots are presented.')
para('<b>Environment used for final measurements:</b> Windows 11 Pro, 13th Gen Intel Core i7-13620H, 15.73 GB RAM, Python 3.13.6, VS Code and Git Bash (from student-provided Windows WMI and environment logs).')
make_table(['Verified fact','Evidence'],[
 ('Final evaluation','2340 saved rows = 780 GA + 780 Random-Repaired + 780 Greedy timing repetitions'),
 ('Parameter experiments','540 GA runs = 2 sizes x 9 configurations x 30 independent random seeds'),
 ('Feasibility','100% of final schedules feasible in run-level CSV'),
 ('Tests','Historical 19-test screenshot archived; rerun expanded suite and capture new genuine screenshot'),
 ('Scientific figures','8 PNGs from stored CSV/JSON; see detailed axis descriptions in this guide'),
 ('Important outstanding items','Actual group member contribution descriptions; additional true Windows screenshot evidence'),
],[160,346])
note('Report status: calculated experimental results have been checked, but formal hand-in still requires group contribution verification and any remaining instructor-requested real screenshots.')
pg()

h1('1. Folder structure and reading order')
make_table(['Folder','Contents and purpose'],[
 ('Project root','Runnable Python scripts, dependency list, PDF report, instructor guide, README/checklist and archive manifest.'),
 ('data/','One PTSP source extract, 9 baseline overlap profiles, 16 verified Phase 3 synthetic scaling cases (200-1000), two tuning-only CSVs and provenance manifests.'),
 ('results/','Primary 2340/540 run CSVs, summary statistics, convergence histories, Windows environment details, validation and terminal evidence. Three-seed quick-test outputs are archived separately.'),
 ('figures/','Eight final Matplotlib PNG graphs automatically generated from stored numerical results, not manually drawn.'),
 ('screenshots/','Genuine captured Windows screens. Present: a historical pre-expansion 19-test terminal screenshot; other captures are listed as outstanding.'),
 ('reference/','Original course Phase 4 instructions.'),
 ('Local .venv/ (excluded)','Python virtual environment lives only on the student computer; deliberately not shipped or deployed.'),
],[148,358])
h2('Data-to-report pipeline')
para('<b>data/*.csv</b> + <b>alg.py</b> -> <b>phase4_experiments.py</b> -> <b>results/phase4_*.csv</b> -> <b>phase4_plots.py</b> -> <b>figures/*.png</b> -> <b>phase4_report.py</b> -> <b>Phase4_Experimental_Evaluation_Report.pdf</b>. Separately, <b>phase4_dashboard.py</b> reads existing results and figures without changing them.')
h2('What numbers mean')
make_table(['Metric / direction','Meaning and units'],[
 ('Fitness (MAXIMIZE)','Number of non-overlapping tasks in a feasible schedule; not a monetary value or TSP distance.'),
 ('Exact optimum','Earliest-finish Greedy solution count, proven optimal for the simplified unweighted interval-selection problem.'),
 ('Mean, SD, best, worst','Calculated across 30 independent seeded observations per stochastic method and benchmark.'),
 ('Relative gap % (MINIMIZE)','100 x (proven optimum - observed fitness) / proven optimum. 0% means optimum reached.'),
 ('Elapsed seconds (MINIMIZE)','Measured wall time per run on this specific Windows system. Graph 3 converts it to ms (x1000) with log scale.'),
 ('Feasible % (MAXIMIZE)','Share of runs with non-overlapping chosen tasks. 100% in all saved final records.'),
 ('95% confidence interval','Student t-based interval for average fitness across repeated runs; not a promise of solution optimality.'),
 ('Wilcoxon p-value','Paired seed-index GA vs Random-Repaired Search comparison; not a test claiming GA beats Exact Greedy.'),
],[147,359])
pg()

h1('2. Root files - exact file-by-file inventory')
make_table(['File','What it is for'],[(p,desc_path(p)) for p in path_groups['(root)']],[198,308])
h2('Core baseline and proposal')
para('<b>alg.py</b> is the original Phase 3 source. The method proposed for this evaluation is GA with Greedy feasibility repair. <b>exact_greedy()</b> is a mathematically optimal baseline for this particular simplified activity-selection formulation; <b>Random-Repaired Search</b> is a second comparison implemented in phase4_experiments.py. The website built for Phase 3 is not changed by this independent folder.')
pg()

h1('3. data/ - benchmark files, one by one')
make_table(['File in data/','Source or scenario role'],[(p.split('/',1)[1],desc_path(p)) for p in path_groups['data']],[218,288])
para('<b>Provenance:</b> the original source is the Mathprog-ORlib PTSP archive ptask.zip, member Data_10_51_111_66.dat, Jobs=111. Only time intervals were extracted; staff qualification constraints of the original PTSP were NOT solved. All 25 constructed and synthetically extended scenarios originate in one 111-task extract; they are not independent externally published benchmarks.')
para('<b>Best / average / worst</b> refers to constructed interval overlap conditions: consecutive jobs / moderate seeded overlap / common start time. These labels do not describe theoretical time complexity. The 40/80 jobs are tuning-only, separate from the 25/60/111 final cases.')
pg()

h1('4. results/ - measured records and supporting evidence')
make_table(['File in results/','Exact purpose'],[(p.split('/',1)[1],desc_path(p)) for p in path_groups['results']],[208,298])
h2('Why some result files look similar')
para('<b>Run-level CSV</b> = one line per attempt; <b>summary CSV</b> = one line per algorithm/instance aggregate; <b>statistics CSV</b> = statistical test; <b>convergence history CSV</b> = many lines per evolving GA run. The 3-seed <b>quick_smoke_check_3_seeds.zip</b> is only a sanity-check archive and its values do NOT replace the official 30-seed evaluation.')
para('Source of truth for every plotted performance number: phase4_run_level.csv, phase4_summary.csv, phase4_tuning_runs.csv and phase4_tuning_summary.csv. Original elapsed-time columns are in seconds; Figure 3 displays the same durations multiplied by 1000.')
pg()

h1('5. figures/ - all eight plots and their precise axes')
note('All eight charts below are the real PNG outputs bundled in figures/. Titles, axis directions and provenance follow the plotting source phase4_plots.py.')
for i,(name,title,axes,meaning) in enumerate(figure_info,1):
    story.append(P(clean(title),'h2'))
    p=ROOT/'figures'/name
    if p.exists():story.append(pic(p,maxw=503,maxh=168))
    story.append(P('<b>Axes:</b> '+clean(axes),'caption'))
    story.append(P('<b>Interpretation / data:</b> '+clean(meaning),'caption'))
    if i%2==0 and i<8:pg()
pg()

h1('6. screenshots/ - real evidence, not figures')
make_table(['Actual file','What can correctly be claimed'],[(p.split('/',1)[1],desc_path(p)) for p in path_groups['screenshots']],[204,302])
if (ROOT/'screenshots/01_unit_tests_windows.png').exists():
    story.append(pic(ROOT/'screenshots/01_unit_tests_windows.png',maxw=506,maxh=258))
    story.append(P('Screenshot S1: direct Windows terminal capture, python -m unittest -v test_alg test_phase4; 19 tests passed before expansion (historical screenshot). Not generated synthetically.','caption'))
para('<b>Still needed before hand-in:</b> a genuine screen capture showing full 2340/540 run VERIFIED terminal output, a capture of a generated figure opened on Windows, and the corrected read-only Streamlit Dashboard showing GROUPED comparison bars. These are <b>not included</b> in the source archive and are not depicted as existing files.')
para('<b>Distinction:</b> figures/figNN_*.png is a chart output saved programmatically, while screenshots/ contains direct captures of what the student saw in VS Code, PowerShell or the browser. Logs are helpful reproducibility evidence but do not substitute for requested screenshots.')
pg()

h1('7. reference/ - original assignment')
make_table(['File in reference/','Purpose'],[(p.split('/',1)[1],desc_path(p)) for p in path_groups['reference']],[225,281])
h2('8. How the instructor can reproduce the evidence')
make_table(['Step','Command from ALG_Phase4_Project/'],[
 ('Create venv','python -m venv .venv'),
 ('Activate (Windows Git Bash)','source .venv/Scripts/activate'),
 ('Install exact project dependencies','python -m pip install -r requirements.txt'),
 ('Verify code/test behavior','python -m unittest -v test_alg test_phase4'),
 ('Repeat 2340 final + 540 tuning','python -u phase4_experiments.py'),
 ('Recreate eight PNG graphs','python -u phase4_plots.py'),
 ('Recreate scientific PDF','python phase4_report.py'),
 ('Verify saved measurements independently','python phase4_audit.py'),
 ('Recreate instructor guide','python phase4_file_guide.py'),
 ('Create verified ZIP bundle','python phase4_package.py'),
 ('Launch read-only visual dashboard','python -m streamlit run phase4_dashboard.py'),
],[189,317])
para('All regeneration tools are saved in the same standalone Phase 4 folder. The Streamlit UI is <b>read-only</b>; it does not execute or silently recompute benchmark runs. Rerunning phase4_experiments.py will generate fresh measured times for the machine on which it is run. Never mix timings from multiple devices in one unlabeled dataset.')
h2('9. Submission integrity notes')
para('<b>Real results:</b> 2340 final runs, 540 tuning observations and all associated descriptive figures have been inspected and reproduced from the archived Windows measurements. <b>Scientific limit:</b> the exact Greedy is optimal for this unweighted one-resource problem; GA should not claim to outperform it. <b>Team contribution table:</b> no individual role is invented; all three named members must confirm their own actual participation before the university submission.')
para('<b>Deployment plan:</b> GitHub and Streamlit deployment should take place after the user has approved the final files and evidence. The original Phase 3 live project is left unchanged.')

if __name__=='__main__':
    doc=SimpleDocTemplate(str(DEST),pagesize=A4,leftMargin=40,rightMargin=40,topMargin=53,bottomMargin=50,title='Phase 4 Project File and Figure Guide',author='ALG Project - supporting documentation')
    doc.build(story,onFirstPage=header_footer,onLaterPages=header_footer)
    print('Generated',DEST, 'with inventory',len(listed),'files')
