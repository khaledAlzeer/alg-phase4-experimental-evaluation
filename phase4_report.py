"""Regenerate an English Phase 4 PDF using ONLY recorded results/ CSV and figures/ files.
The report is based on measured CSV files; team contribution assignments require confirmation.
"""
from pathlib import Path
import json, math
import xml.sax.saxutils as sx
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak, KeepTogether, HRFlowable

ROOT=Path(__file__).resolve().parent
RES=ROOT/'results';FIG=ROOT/'figures'
DEST=ROOT/'Phase4_Experimental_Evaluation_Report.pdf'
font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
if Path(font).exists():
    pdfmetrics.registerFont(TTFont('DV',font));pdfmetrics.registerFont(TTFont('DV-Bold',bold))
    REG='DV';BOLD='DV-Bold'
else: REG='Helvetica';BOLD='Helvetica-Bold'
NAVY=colors.HexColor('#17314a');TEAL=colors.HexColor('#167d90');MUTED=colors.HexColor('#627389');ORANGE=colors.HexColor('#c78a42');PALE=colors.HexColor('#eef4f7')
PS={
    'title':ParagraphStyle('title',fontName=BOLD,fontSize=23,leading=31,textColor=NAVY,spaceAfter=17),
    'subtitle':ParagraphStyle('subtitle',fontName=REG,fontSize=11,leading=16,textColor=TEAL,spaceAfter=16),
    'h1':ParagraphStyle('h1',fontName=BOLD,fontSize=15.5,leading=21,textColor=NAVY,spaceBefore=15,spaceAfter=9),
    'h2':ParagraphStyle('h2',fontName=BOLD,fontSize=11.7,leading=16,textColor=TEAL,spaceBefore=11,spaceAfter=7),
    'body':ParagraphStyle('body',fontName=REG,fontSize=8.65,leading=13.4,spaceAfter=7,textColor=NAVY),
    'small':ParagraphStyle('small',fontName=REG,fontSize=7.4,leading=10.6,spaceAfter=6,textColor=NAVY),
    'note':ParagraphStyle('note',fontName=REG,fontSize=8.0,leading=12.4,spaceAfter=8,textColor=MUTED),
    'table':ParagraphStyle('table',fontName=REG,fontSize=6.7,leading=9,textColor=NAVY),
    'tablehead':ParagraphStyle('tablehead',fontName=BOLD,fontSize=6.7,leading=9,textColor=colors.white),
    'caption':ParagraphStyle('caption',fontName=REG,fontSize=7.5,leading=11,spaceAfter=9,textColor=MUTED),
}

def P(txt,style='body'):return Paragraph(txt,PS[style])
def section(t): story.append(P(sx.escape(t),'h1'))
def sub(t): story.append(P(sx.escape(t),'h2'))
def para(t): story.append(P(t,'body'))
def note(t): story.append(P(t,'note'))
def page():story.append(PageBreak())

def table(head,body,widths=None,style='table'):
    data=[[P(sx.escape(str(x)),'tablehead') for x in head]]+[[P(sx.escape(str(x)),style) for x in row] for row in body]
    t=Table(data,colWidths=widths,repeatRows=1,hAlign='LEFT')
    t.setStyle(TableStyle([
        ('BACKGROUND',(0,0),(-1,0),NAVY),('VALIGN',(0,0),(-1,-1),'TOP'),('BOTTOMPADDING',(0,0),(-1,0),9),('TOPPADDING',(0,0),(-1,0),9),
        ('TOPPADDING',(0,1),(-1,-1),5),('BOTTOMPADDING',(0,1),(-1,-1),5),
        ('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),6),
        ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,PALE]),
        ('LINEBELOW',(0,-1),(-1,-1),.35,colors.HexColor('#c7d4dd'))]))
    story.append(t);story.append(Spacer(1,9))

def plot(fname,caption,height=245):
    from PIL import Image as PILImage
    f=FIG/fname
    with PILImage.open(f) as im:w,h=im.size
    maxw=510
    width=min(maxw,height*w/h)
    actualh=height if width==height*w/h else maxw*h/w
    story.append(Image(str(f),width=width,height=actualh,hAlign='CENTER'))
    story.append(P(sx.escape(caption),'caption'))

def header_footer(canvas,doc):
    canvas.saveState();w,h=A4
    canvas.setStrokeColor(TEAL);canvas.setLineWidth(1.1);canvas.line(39,h-35,w-39,h-35)
    canvas.setFont(REG,7.5);canvas.setFillColor(MUTED)
    canvas.drawString(40,h-27,'AL-ZAYTOONAH UNIVERSITY | ALGORITHMS PROJECT | PHASE 4')
    canvas.line(39,36,w-39,36)
    canvas.drawString(40,25,'Source: recorded Windows run-level measurements | Phase 4')
    canvas.drawRightString(w-40,25,f'{doc.page}')
    canvas.restoreState()

raw=pd.read_csv(RES/'phase4_run_level.csv')
summary=pd.read_csv(RES/'phase4_summary.csv')
stats=pd.read_csv(RES/'phase4_statistics.csv')
tuning=pd.read_csv(RES/'phase4_tuning_summary.csv')
env=json.loads((RES/'phase4_environment.json').read_text())
selected=json.loads((RES/'phase4_tuning_selection.json').read_text())
checks=json.loads((RES/'phase4_verification.json').read_text())
assert len(raw)==2340 and raw.instance.nunique()==26 and checks['passed'] and len(pd.read_csv(RES/'phase4_tuning_runs.csv'))==540, 'Run and verify the expanded 26-case experiment before recreating this PDF.'
assert raw.groupby(['instance','algorithm']).size().eq(30).all()
assert raw['feasible'].astype(bool).all()
for _,g in raw.groupby(['instance','algorithm']):
    srow=summary[(summary.instance==g.instance.iloc[0])&(summary.algorithm==g.algorithm.iloc[0])].iloc[0]
    assert abs(g.fitness.mean()-srow['mean'])<1e-6
    assert abs(g.elapsed_seconds.mean()-srow['time_mean_seconds'])<1e-6
story=[]

doc=SimpleDocTemplate(str(DEST),pagesize=A4,topMargin=51,bottomMargin=52,leftMargin=39,rightMargin=39,title='ALG Phase 4 - Measured Experimental Evaluation',author='Algorithms project team: Khaled Alzeer, Heba Alshawish, Mohammad Jaber')

story.append(Spacer(1,40));story.append(P('PHASE 4 | EXPERIMENTAL EVALUATION','subtitle'))
story.append(P('Task Scheduling<br/>with a Genetic Algorithm<br/>and Greedy Feasibility Repair','title'))
story.append(HRFlowable(width='100%',thickness=3,color=TEAL,spaceAfter=20))
para('<b>Algorithms Course Project - Al-Zaytoonah University of Jordan</b>')
para('<b>Instructor:</b> Dr. Katrina')
para('<b>Team:</b> Khaled Alzeer (202310298); Heba Alshawish (202310102); Mohammad Jaber (202312665).')
para('<b>Version:</b> Phase 4 evaluation built from the existing Phase 3 GitHub source. Source branch <b>main</b>; unchanged GA core based on original reference commit <b>265f7a3</b>, scaling dataset source <b>5c1b2d8</b>.')
para('<b>Measured:</b> '+sx.escape(env['utc_timestamp'])+' on the recorded execution environment.')
story.append(Spacer(1,22))
para('<b>Evidence statement.</b> This report is generated programmatically from the bundled 2,340 final run-level records, 540 independent parameter-tuning runs, and their measured times. The values are <b>not illustrative or fabricated</b>. They apply to the environment reported here, not automatically to another computer.')
story.append(Spacer(1,13))
para('<b>Submission note:</b> Windows measurements and a genuine 19-test VS Code screenshot are included. The team must still confirm its individual contribution statements; additional genuine experiment/figure screenshots are recommended before submission.')
page()

section('Executive summary and research scope')
para('The goal is to maximize the number of non-overlapping, unweighted intervals executed on one resource. A task is defined by an ID and numeric start and finish times. Adjacent intervals are allowed when the next task starts at the previous task finish. This is the standard maximum-cardinality Activity Selection problem, NOT the full personnel staffing optimization encoded by the original PTSP benchmark.')
para('The proposed stochastic method is the unchanged Phase 3 binary genetic algorithm (GA) with tournament selection, one-point crossover, bit mutation, elitism and greedy feasibility repair. It is compared against a proven exact earliest-finish Greedy algorithm and a simple stochastic Random-Repaired Search baseline. For this particular simple model, exact Greedy is mathematically optimal; we do not claim GA is superior to it.')
sub('Research questions')
para('<b>RQ1.</b> How do GA quality, feasibility and runtime compare against the exact Greedy optimum and a randomized repaired-search heuristic on the same tasks?')
para('<b>RQ2.</b> How do GA population size and mutation rate influence feasible task count, convergence and running time on separate tuning-only instances?')
sub('Measured run inventory')
table(['Component','Actual evaluations / outputs'],[
    ('Final benchmark instances','26 (25/60/111 baseline profiles + original 111 extract, and 16 synthetic Phase 3 scaling cases at 200/400/800/1000)'),
    ('Stochastic GA final runs','30 seeds per instance = 780 GA runs'),
    ('Random heuristic final runs','30 seed-index matched trials per instance = 780 runs'),
    ('Exact Greedy observations','30 repeated deterministic timing observations per instance = 780 records'),
    ('Parameter-tuning runs','2 separate instances x 3 population sizes x 3 mutation rates x 30 seeds = 540 runs'),
    ('Feasibility','All 2,340 final schedules feasible; repeatability checks passed'),
],[151,355])
note('All raw runs, per-seed fitness, timing, GA evaluation counts, seeds and full GA convergence histories are provided in the ZIP; the figures on later pages are generated from those files.')

section('Part 1 - Experimental setup and questions')
sub('Problem and data identification')
para('Source: Mathprog-ORlib Personnel Task Scheduling Problem (PTSP), archive ptask.zip, file Data_10_51_111_66.dat (Jobs = 111). The original benchmark is synthetic and also contains staff qualifications and other information. Only its 111 job time intervals are used. The exact original-derived CSV has SHA-256 '+env['benchmark_original_csv_sha256']+'.')
para('The Phase 3 generation rules are reused without changes: <b>best</b> = all jobs placed consecutively with no overlap; <b>average</b> = seeded partial overlap (seed 42); <b>worst</b> = all jobs start at zero. These names refer to overlap density, not formal best/worst runtime complexity. Every derived CSV has a recorded SHA-256 in the data manifest.')
sub('Computation and randomization')
para('Initial GA values: population 30, maximum 100 generations, crossover rate 0.80, mutation rate 0.05 per bit, initial-one probability 0.50, tournament size 3, elite 1. Stop at exact optimum or generation limit; no exact solution is inserted into the population. Final independent seeds are integers 1001-1030; tuning seeds are integers 5001-5030. All fitness values are integer numbers of selected jobs to <b>maximize</b>.')
para('For maximization, relative optimality gap (%) = 100 x (f* - f_algorithm) / f*, where f* is the proven optimal task count; thus 0% indicates optimal and larger gaps are worse. Time uses perf_counter wall seconds. Baseline random search receives exactly the GA number of fitness/repair evaluations for each paired seed-index trial (variable due to GA early stopping).')
sub('Measured execution environment - student Windows laptop')
# PowerShell Tee-Object writes UTF-16 on some Windows installations. Read the
# actual recorded hardware text rather than guessing RAM from unavailable JSON fields.
def hardware_values():
    p = RES/'phase4_windows_hardware.txt'
    if not p.exists():
        return {}
    raw = p.read_bytes()
    codec = 'utf-16' if raw.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig'
    return {k.strip():v.strip() for line in raw.decode(codec).splitlines()
            if ':' in line for k,v in [line.split(':',1)]}

hardware=hardware_values()
measured_on_windows='windows' in env['operating_system'].lower()
if measured_on_windows:
    env_rows=[
        ('Operating system',hardware.get('OS','Windows')+'; '+hardware.get('OS Version','')),
        ('CPU (Windows WMI)',hardware.get('CPU',env['cpu_model'])),
        ('Installed RAM',hardware.get('RAM','Not provided')),
        ('Logical CPU count',env['cpu_logical_count']),
        ('Python version',env['python_version']),
        ('Pandas / NumPy',f"{env['pandas']} / {env['numpy']}"),
        ('Matplotlib / SciPy',f"{env['matplotlib']} / {env['scipy']}"),
        ('IDE / terminal','VS Code; Git Bash; activated Python .venv on Windows'),
        ('Runtime clocks','time.perf_counter(), elapsed seconds on this Windows computer'),
    ]
else:
    env_rows=[
        ('Operating system',env['operating_system']),
        ('CPU reported',env['cpu_model']),
        ('Python version',env['python_version']),
        ('Pandas / NumPy',f"{env['pandas']} / {env['numpy']}"),
        ('Matplotlib / SciPy',f"{env['matplotlib']} / {env['scipy']}"),
        ('Execution environment','Measurements belong to this recorded platform; do not label them as Windows'),
    ]
table(['Field','Recorded value'],env_rows,[147,359])

section('Part 2 - Baselines and fair comparison')
para('<b>Proposed GA.</b> The identical Phase 3 implementation is preserved in alg.py. Its Git blob SHA is '+env['phase3_github_alg_blob_sha']+'. The original module is independent of the UI. Each result contains the chromosome, number of generations, evaluated chromosomes and actual time.')
para('<b>Baseline 1: Exact earliest-finish Greedy.</b> Sort intervals by increasing finish time and select each one whose start is no earlier than the finish of the previous selected interval. It is deterministic and provably optimal for unweighted one-resource interval scheduling. It needs no random seeds; its execution time is independently measured 30 times on each instance to estimate tiny runtime magnitudes, NOT as 30 independent solutions.')
para('<b>Baseline 2: Random-Repaired Search.</b> Under the same feasibility repair as GA, randomly sample independent bitmasks and retain the highest feasible task count. No selection, crossover or elitism is used. For each instance/seed index, it evaluates exactly as many chromosomes as GA actually evaluated. This controls the count of repair/fitness evaluations; runtime still reflects algorithmic overhead differences. Its RNG is independently initialized with a documented seed offset.')
para('<b>Fairness boundaries.</b> All methods receive identical fixed intervals, task counts, validation, objective and compatibility constraint. Comparisons are by quality, time and evaluation counts; do not claim equal wall-time budget. Using the exact optimum as GA early-stop target may grant knowledge unavailable in other optimization problems; here the exact reference is efficient and explicitly available.')
sub('Source preservation and verification')
para('Core Python files alg.py, data_io.py and test_alg.py are identical to the GitHub Phase 3 versions (matching Git blob SHA values). Generated Phase 3 dataset checksums match the original documented transformations, and the original PTSP .dat job intervals match the 111-row CSV. The prior 19-test Windows screenshot in screenshots/01_unit_tests_windows.png documents the pre-expansion version; rerun and capture the updated test suite for the expanded version.')

section('Part 3 - Repeated experiments and performance metrics')
para('Table 1 shows actual measured values for <b>each</b> algorithm and all 26 benchmark datasets. Each row aggregates 30 entries (deterministic Greedy has repeat timings, same exact fitness). Mean and sample SD use n-1; higher task count and lower gap are better; shorter time is better. Feasible rate is 100% for every displayed row.')
rows=[]
for _,r in summary.iterrows():
    name=r['instance'];algo={'Random-Repaired Search':'Random','Exact Greedy':'Greedy'}.get(r['algorithm'],r['algorithm'])
    rows.append([name,algo,str(int(r['best'])),f"{r['mean']:.2f} +/- {r['sd']:.2f}",f"{r['mean_gap_percent']:.2f}",f"{r['time_mean_seconds']*1e3:.4f}",f"{r['feasible_percent']:.0f}"])
table(['Instance','Method','Best','Mean +/- SD','Gap %','Time ms','Feas. %'],rows,[92,73,35,100,55,81,53])
note('Table 1. Objective direction: MAXIMIZE selected task count. Relative gap and time direction: MINIMIZE. Feasibility: 100% in these measured runs. Full-resolution values and 95% t-confidence limits are in results/phase4_summary.csv.')

section('Part 4 - Parameter sensitivity and convergence')
para('A separate tuning-only set was built from the original source as 40-job and 80-job no-overlap schedules. These are NOT any of the 26 final test instances. Population sizes were 20, 30 and 60; mutation rates were 0.01, 0.05 and 0.10; all other settings remained at the Phase 3 defaults (max 100 generations, crossover 0.80, tournament 3 and elite 1). Each of the nine configurations was run 30 times on each tuning instance.')
tr=[]
for pop in [20,30,60]:
    for mut in [.01,.05,.10]:
        a=tuning[(tuning.population_size==pop)&(tuning.mutation_rate.round(2)==mut)&(tuning.tuning_instance=='tuning-40-nonoverlap')].iloc[0]
        b=tuning[(tuning.population_size==pop)&(tuning.mutation_rate.round(2)==mut)&(tuning.tuning_instance=='tuning-80-nonoverlap')].iloc[0]
        tr.append([str(pop),f'{mut:.2f}',f"{a['mean_gap_percent']:.2f}%",f"{b['mean_gap_percent']:.2f}%",f"{b['time_mean_seconds']*1e3:.2f}"])
table(['Population','Mutation','Gap at 40','Gap at 80','Time at 80 (ms)'],tr,[100,95,99,99,113])
para(f"<b>Descriptive tuning selection:</b> Population {selected['population_size']} and mutation {selected['mutation_rate']:.2f}, chosen on the two tuning-only instances by lowest average relative gap, then runtime. This setting is <b>not</b> substituted after the fact in final tests, which strictly retain the Phase 3 defaults. The tuning figure demonstrates that settings producing weak selection or poor diversity can stagnate; search budget (evaluations) scales with population.")

section('Part 5 - Figures and visualization')
plot('fig01_convergence.png','Figure 1. Mean best-so-far GA task count for 30 seeds; shaded bands indicate the empirical 2.5th-97.5th percentile. A completed run is padded flat after early stopping for visual aggregation.',height=237)
plot('fig02_objective_comparison.png','Figure 2. Mean selected tasks across 30 observations for the 26 verified evaluation cases, including the Phase 3 scaling instances (higher is better). Exact Greedy defines the optimum.',height=215)
page()
plot('fig03_execution_time.png','Figure 3. Measured mean wall time in milliseconds on a logarithmic axis; times are from the recorded Windows 11 student laptop; short Greedy times are measurement-sensitive.',height=245)
plot('fig04_fitness_boxplot.png','Figure 4. Distribution of per-seed fitness as percent of exact optimum for GA and matched-budget Random-Repaired Search. Only six representative average-overlap instances are displayed for readability.',height=220)
page()
plot('fig05_best_schedule.png','Figure 5. Selected task intervals for the strongest recorded 1000-extended GA run. Bars do not overlap and task times are benchmark numerical units.',height=254)
plot('fig06_parameter_heatmap.png','Figure 6. Mean relative optimality gap (%) on separate 80-task tuning-only instance (lower is better); all nine GA configurations use 30 independent seeds.',height=235)
page()
plot('fig07_mutation_sensitivity.png','Figure 7. Mutation rate / fitness trade-off on the 80-task tuning instance for three population sizes.',height=245)
plot('fig08_gap_by_size.png','Figure 8. Baseline-setting GA mean relative gap across 25, 60, 111, 200, 400, 800, and 1000 tasks; the profiles represent overlap conditions, not theoretical runtime cases.',height=225)
page()

section('Part 6 - Statistical analysis and discussion')
para('Means, sample standard deviations and 95% Student t confidence intervals are calculated from 30 seed-level observations per stochastic method and instance. The exact Greedy is deterministic and has no stochastic quality variability. Its measured tiny times are sensitive to interpreter scheduling and timer resolution, so should not be interpreted as stable universal speedup factors.')
para('For GA vs Random-Repaired Search, a one-sided paired Wilcoxon signed-rank test was planned on the 30 indexed seed pairs per instance (H0: paired median objective difference = 0; H1: GA advantage). The test excludes zero differences and uses a rank-biserial effect size. Bonferroni adjustment across 26 datasets is shown below. A row with all zero differences is marked not testable rather than receiving an invented p-value. Seeds index pairs, but randomness is independently generated by each method.')
srows=[]
for _,r in stats.iterrows():
    p='N/A' if pd.isna(r['p_one_sided']) else f"{r['p_one_sided']:.3g}"
    pa='N/A' if pd.isna(r['p_bonferroni_adjusted']) else f"{r['p_bonferroni_adjusted']:.3g}"
    eff='N/A' if pd.isna(r['rank_biserial']) else f"{r['rank_biserial']:+.2f}"
    srows.append([r['instance'],f"{int(r['wins_GA'])}/{int(r['ties'])}/{int(r['wins_random'])}",f"{r['mean_GA_minus_random']:.2f}",p,pa,eff])
table(['Instance','W / Tie / L','Mean diff','p one-sided','Adjusted p','Rank biserial'],srows,[125,92,64,78,80,78])
note('Table 3. W / Tie / L = GA wins, ties, random-baseline wins. Significant after Bonferroni only if adjusted p < 0.05. Wilcoxon is exploratory here; do not interpret it as GA beating the exact optimum.')
sub('Key observed trends')
for instance in ['111-average','200-average','400-average','800-average','1000-average','111-original-PTSP']:
    g=summary[(summary.instance==instance)&(summary.algorithm=='GA')].iloc[0]
    rr=summary[(summary.instance==instance)&(summary.algorithm=='Random-Repaired Search')].iloc[0]
    para(f"<b>{instance}:</b> GA {g['mean']:.2f} +/- {g['sd']:.2f} tasks (best {int(g['best'])}), exact optimum {int(g['exact_optimum'])}, random-search mean {rr['mean']:.2f}, GA mean gap {g['mean_gap_percent']:.2f}%.")
para('GA has zero relative gap on original PTSP and full-overlap cases across the 30 runs, primarily because the optimum is very small and easy to reach. On longer no-overlap cases the GA sometimes stops at the 100-generation ceiling without selecting every task. This is a quality limitation of the chosen GA settings, not a feasibility defect. The exact Greedy remains optimal in every instance.')
sub('Limitations and threats to validity')
para('The 25 derived and extended scenarios come from ONE academic benchmark (including copied-and-shifted task intervals), not 25 independent externally published instances. No claim is made about universal runtime behavior. The baseline evaluation budgets are matched in candidate repair/evaluation counts, not total CPU instructions or wall time. A synthetic extensions limited to n <= 1000, short time measurements, platform effects, early-stopping knowledge, and discrete, often tied objectives limit generalization of statistical findings. We implemented known GA and repair operations; no novel optimization algorithm is claimed.')

section('Part 7 - Reproducibility and submission checklist')
para('The ZIP includes the exact original Phase 3 core modules, real 2,340-row final CSV, 540-row tuning CSV, per-seed pairing, complete convergence history, 95% confidence summary, test statistics, all 8 figures, generated data plus SHA-256 manifest, environment details, and this PDF generator. The user can rerun everything in the Phase 4 folder without changing Phase 3 or the live Streamlit app.')
sub('Reproduce in Windows Git Bash / VS Code')
para('<b>1.</b> Create a fresh .venv and install requirements.txt. <b>2.</b> Run <b>python -m unittest -v test_alg test_phase4</b> (updated test suite). <b>3.</b> Execute <b>python phase4_experiments.py</b> to regenerate 30-seed measurements. <b>4.</b> Run <b>python phase4_plots.py</b>, then <b>python phase4_report.py</b>. The separate Phase 3 repository and its deployed application remain unchanged by this evaluation.')
sub('Evidence to complete on the student computer before final submission')
para('<b>Historical screenshot:</b> screenshots/01_unit_tests_windows.png shows 19 passing tests in the 2026-11-25 pre-expansion version; provide a fresh screenshot of the updated test suite. The expanded run log is preserved in results/phase4_windows_scaled_full_run_log.txt; the previous phase4_windows_full_run_log.txt is historical (900 runs); hardware is preserved in the original PowerShell output results/phase4_windows_hardware.txt. Additional genuine desktop captures of the experiment run, charts opened in Windows, and the corrected dashboard should be added before official submission. A generated figures/ PNG is a scientific plot, not automatically a screenshot of VS Code.')
if (ROOT/'screenshots/01_unit_tests_windows.png').exists():
    plot_source=ROOT/'screenshots/01_unit_tests_windows.png'
    from PIL import Image as PILImage
    with PILImage.open(plot_source) as im: sw,sh=im.size
    display_width=506;display_height=506*sh/sw
    story.append(Image(str(plot_source),width=display_width,height=display_height,hAlign='CENTER'))
    story.append(P('Evidence S1 (historical). Windows terminal screenshot of 19 pre-expansion unit tests.','caption'))
sub('Team contribution table - confirm before submission')
table(['Student','Student ID','Verified individual Phase 4 contribution'],[
 ('Khaled Alzeer','202310298','TO CONFIRM with team (not assigned without evidence)'),
 ('Heba Alshawish','202310102','TO CONFIRM with team (not assigned without evidence)'),
 ('Mohammad Jaber','202312665','TO CONFIRM with team (not assigned without evidence)'),
],[116,90,300])
note('The role descriptions remain unverified until confirmed by the group; no contribution has been assigned without evidence.')
sub('Data provenance and references')
para('1. Mathprog-ORlib, Personnel Task Scheduling Problem (PTSP), original ptask.zip / Data_10_51_111_66.dat. https://andreas-ernst.github.io/Mathprog-ORlib/info/readmePTSP.html')
para('2. Source project GitHub repository, Khaled Alzeer et al., Task Scheduling GA + Greedy Repair, core reference 265f7a3, Phase 3 synthetic scaling source 5c1b2d8. https://github.com/khaledAlzeer/task-scheduling-ga-greedy')
para('3. Algorithms Course Project - Phase 4, Al-Zaytoonah University of Jordan, instructor assignment worksheet: Experimental Evaluation, Baseline Comparison, and Parameter Analysis (2026).')
para('4. The included code documents how Greedy, repair, GA, Random-Repaired Search, Student t intervals and paired Wilcoxon were implemented. No externally published performance figures are substituted for our measured CSV data.')

if __name__=='__main__':
    doc.build(story,onFirstPage=header_footer,onLaterPages=header_footer)
    print('Generated',DEST,'from raw CSV data and figure files')
