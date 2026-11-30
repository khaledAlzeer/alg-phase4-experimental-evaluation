# Algorithms Project | Phase 4 — Expanded Experimental Evaluation

**Task Scheduling with a Genetic Algorithm and Greedy Feasibility Repair**  
Al-Zaytoonah University of Jordan | Algorithms course | Dr. Katrina  
Team: Khaled Alzeer, Heba Alshawish, Mohammad Jaber

**Phase 4 Streamlit:** https://alg-phase4-evaluation.streamlit.app/  
**Phase 4 GitHub:** https://github.com/khaledAlzeer/alg-phase4-experimental-evaluation  
**Phase 3 source and synthetic scaling dataset:** https://github.com/khaledAlzeer/task-scheduling-ga-greedy (scaling commit `5c1b2d8`)  
**Phase 3 app (separate):** https://alg-task-scheduling-ga.streamlit.app/

## Expanded design, and the distinction between planned versus measured

The expanded experiment protocol comprises **26 fixed benchmark cases**: three overlap profiles at each size **25, 60, 111, 200, 400, 800 and 1000**, **four extended datasets** (200/400/800/1000) and the original 111-task PTSP interval extract. There are 30 seeds per case and three methods, yielding **2,340 measured final records from the completed Windows run** (780 records per method). A separate parameter study on two *tuning-only* 40-/80-task cases remains **540 runs** (3 populations × 3 mutations × 30 seeds × 2 cases).

**Current verified data status (30 November 2026):** The expanded experiments have been completed on the student's Windows machine: **26 cases, 2,340 final measurements, and 540 tuning runs**. All 20 unit tests passed without skips, and all 19 independent audit checks passed. Eight figures and all three PDF guides/reports have been regenerated from the new results. The previous 10-case / 900-record evaluation remains preserved in `../ALG_Phase4_Backup_Before_Scaling` and Git branch `backup/phase4-original-before-scaling`.

## Data and research integrity

The ONLY original source is the **111-job interval extract** from Mathprog-ORlib PTSP `ptask.zip`, member `Data_10_51_111_66.dat`. The 200/400/800/1000 cases are **synthetic deterministic extensions of those intervals**, not additional independent PTSP benchmarks or actual field observations. Overlap scenarios named *best*, *average* and *worst* mean low/moderate/high task overlap, **not** theoretical algorithmic best/average/worst runtime complexity. `data/PHASE3_SCALING_MANIFEST.json` stores Phase 3 source SHA-256, all 16 new file fingerprints, row counts and exact greedy optima; `data/PHASE4_DATA_MANIFEST.json` inventories the Phase 4 test cases. Original source SHA-256: `25848b86502b11a434eef4c661ff560a3c30e398ecb05f5674b369b753856b63`.

**Mathematical model:** Maximize the number of feasible unweighted, pairwise non-overlapping intervals on one resource. A task may start exactly when the preceding selected task finishes. The *earliest-finish exact Greedy* is mathematically optimal for this simplified Activity Selection problem. We do not claim the GA beats this exact reference or solves the original complete PTSP staffing problem.

Methods: (1) the **unchanged Phase 3 binary GA** using tournament selection, crossover, per-bit mutation, elitism and Greedy feasibility repair; (2) **exact earliest-finish Greedy**, with 30 timing repetitions per instance, NOT independent randomized solutions; and (3) **Random-Repaired Search**, with candidate evaluation counts paired to GA per instance and seed index. Equal evaluation counts do NOT imply equal elapsed-time budgets.

Default GA: population 30, up to 100 generations, crossover 0.80, per-bit mutation 0.05, initialization probability 0.5, tournament 3, elite 1. Final seeds 1001–1030; tuning seeds 5001–5030. Tuning-only settings: population {20,30,60} × mutation {0.01,0.05,0.10}. Tuned settings are NOT retrospectively applied to the default final results.

Reported statistics: best, mean, sample SD, worst, t-based 95% CI, mean measured wall time, feasible rate, gap relative to exact optimum, paired one-sided GA-versus-random Wilcoxon signed-rank tests, rank-biserial effect size and **Bonferroni adjustment across 26 comparisons** (with all-zero comparisons reported as not testable).

## Windows setup / reproducibility

From the local `ALG_Phase4_Project` directory in VS Code / Git Bash:

```bash
python -m venv .venv
source .venv/Scripts/activate
python -m pip install -r requirements.txt
python -m unittest -v test_alg test_phase4
```

If an existing `.venv` is activated and dependencies installed, keep using it. To check the expanded dataset inventory without replacing measured results:

```bash
python - <<'PY_CHECK'
from phase4_experiments import prepare_datasets
cases, _ = prepare_datasets()
print('Verified Phase 4 cases:', len(cases))
assert len(cases) == 26
PY_CHECK
```

**Full measured experiment on the student's own Windows computer** (this replaces the old saved Phase 4 final run CSVs; the backup above retains the historical measurements):

```bash
python -u phase4_experiments.py 2>&1 | tee results/phase4_windows_scaled_full_run_log.txt
python -m unittest -v test_alg test_phase4 2>&1 | tee results/phase4_windows_scaled_tests_log.txt
python phase4_audit.py
python -u phase4_plots.py 2>&1 | tee results/phase4_windows_scaled_plots_log.txt
python phase4_report.py
python phase4_file_guide.py
python phase4_dashboard_guide.py
```

**Completed Windows evidence:** The full experiment was executed and verified, and its new execution log is `results/phase4_scaling_full_windows_log.txt`. The new plot-generation log is `results/phase4_scaling_plots_windows_log.txt`; the preliminary quick-test log is `results/phase4_scaling_quick_windows_log.txt`. The older `results/phase4_windows_full_run_log.txt` is retained as historical evidence. The expanded results, statistics, figures, and PDFs come from actual saved measurements, not illustrative or fabricated numbers.

Optional short test: `python phase4_experiments.py --quick` produces **quick_** files (3 seeds per instance) without overwriting full measured CSVs, but these are **not** publication/submission findings. The read-only Streamlit dashboard itself never executes experiments.

## Main outputs

| Artifact | Purpose |
|---|---|
| `results/phase4_run_level.csv` | 2,340 individual final measurements after the fresh full run |
| `results/phase4_paired_runs.csv` | 780 matched-seed-index GA versus Random-Repaired records |
| `results/phase4_summary.csv` | 78 case × method rows, computed from raw measurements |
| `results/phase4_statistics.csv` | 26 paired tests, adjusted p-values under `p_bonferroni_adjusted` |
| `results/phase4_tuning_runs.csv` | 540 separate tuning observations |
| `results/phase4_convergence_history.csv` | GA generation histories |
| `results/phase4_independent_audit.json` | Independently recomputed totals, quality checks, raw-summary agreement |
| `figures/fig01_*.png` ... `fig08_*.png` | Eight new figures, including expanded sizes and runtime scaling |
| `Phase4_Experimental_Evaluation_Report.pdf` | Scientific report rebuilt from new Windows CSVs and figures |
| `Phase4_Project_File_Guide.pdf` | Updated instructor inventory and figure guide |
| `Phase4_Dashboard_Complete_Guide.pdf` | Rebuilt read-only dashboard guide, from actual updated results |

**Regenerate the PDF files only after the expanded full run, unit tests, audit and new plot generation.** Old PDF screenshots are historical evidence only, not images of a new evaluation.

## Verify dashboard and deploy without renaming anything

```bash
python -m streamlit run phase4_dashboard.py
```

Open the current Phase 4 dashboard on localhost and verify its 26 options, scaling filters, charts, 2,340 records, 780 per method, 540 tuning runs and 26-case Bonferroni column. Only after local checks, commit and push to **the same** `main` branch in the existing Phase 4 repository. Streamlit Community Cloud will then redeploy the app at **https://alg-phase4-evaluation.streamlit.app/**; the Phase 3 app and its GitHub repository remain separate and unchanged.

The historical test screenshot showing 19 passed checks documents the old version only. Capture new genuine Windows screenshots of the updated tests, full run and published dashboard; do not mislabel old screen captures. Team members must verify their actual contributions before submission. Exclude `.venv`, `.git`, secrets and temporary caches from any final ZIP.

## Sources

- Mathprog-ORlib PTSP source: https://andreas-ernst.github.io/Mathprog-ORlib/info/readmePTSP.html
- Phase 3 verified source and scaling code: https://github.com/khaledAlzeer/task-scheduling-ga-greedy
- Phase 4 experimental evaluation repo: https://github.com/khaledAlzeer/alg-phase4-experimental-evaluation
- Original instructor Phase 4 requirements: `reference/Algorithms_Project_Phase_4_Instructor_Requirements.pdf`
