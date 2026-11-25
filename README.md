# Algorithms Project — Phase 4: Experimental Evaluation

**Task Scheduling using a Genetic Algorithm with Greedy Feasibility Repair**  
**Phase 4 live dashboard:** Not deployed yet — the verified Streamlit Community Cloud URL will be inserted here after deployment.  
**Phase 3 app (different project):** https://alg-task-scheduling-ga.streamlit.app/  
**Original Phase 3 source:** https://github.com/khaledAlzeer/task-scheduling-ga-greedy (branch `main`, reference commit `265f7a3`)

**Team:** Khaled Alzeer (202310298), Heba Alshawish (202310102), Mohammad Jaber (202312665)  
**Course:** Algorithms, Dr. Katrina — Al-Zaytoonah University of Jordan

## Important: this is a SEPARATE Phase 4 folder

This project is a **standalone Phase 4 copy**; do not overwrite Phase 3. The original `alg.py`, `data_io.py`, and `test_alg.py` were copied unchanged from the team's GitHub source. Their Git blob SHAs were verified. This package extends the existing code with experiments; it does not alter the published Streamlit website, `app.py`, or the GitHub repository.

### Verified source checksums

| File | Git blob SHA-1 / SHA-256 |
|---|---|
| `alg.py` (original GitHub module) | Git blob `c8faa873d831f51a8a6345135dd087f1054f9ec5` |
| `data_io.py` (original GitHub module) | Git blob `f1a8b4b1e0608c32b9edc8ee22b956e9943fae18` |
| `test_alg.py` (original GitHub tests) | Git blob `0acc889701b7663e5970677e8da1430893c5b72e` |
| `data/Khaled_Activity_Selection_Dataset_111.csv` | SHA-256 `25848b86502b11a434eef4c661ff560a3c30e398ecb05f5674b369b753856b63` |

The source academic benchmark is the synthetic Mathprog-ORlib PTSP, `ptask.zip`, member `Data_10_51_111_66.dat`. We use ONLY the original `Jobs = 111` interval pairs. The nine derived profiles are deterministic transformations and are NOT published PTSP benchmark instances or formal algorithmic best/average/worst runtime cases. See `data/PHASE4_DATA_MANIFEST.json`.

## Real measurements — no invented statistics

A complete run of `phase4_experiments.py` was actually executed on **2026-11-25**. The result files come from real Python executions, not illustrative values:

- **300** stochastic GA runs: 10 final benchmark instances × 30 seeds (1001 through 1030).
- **300** Random-Repaired Search runs using matched per-seed candidate evaluation budgets.
- **300** repeated executions of exact Greedy for timing (deterministic algorithm; objective identical each time).
- **540** GA parameter-sensitivity runs on **two tuning-only instances** (40 and 80 tasks), 3 population values × 3 mutation values × 30 seeds (5001–5030).
- All **900** final schedules were **feasible**. All 12 original Phase 3 tests and 7 new Phase 4 tests passed.

**Measured platform (verified from the uploaded Windows archive):** Windows 11 Pro, Intel Core i7-13620H, installed RAM 15.73 GB, Python 3.13.6 with VS Code / Git Bash. These are measured student-machine results, not the original Linux pre-release numbers. CPU/RAM appear in `results/phase4_windows_hardware.txt` (Windows PowerShell UTF-16). Original run timestamps, seeds and library versions are preserved in `results/phase4_environment.json` and `results/phase4_windows_packages.txt`. The report is generated from these Windows CSV measurements. One genuine 19-test screenshot is included; additional experiment and figure screenshots and team contribution statements remain to be confirmed before formal submission.

## 1. Windows VS Code / Git Bash setup

Copy/extract this **whole folder** to your separate `Phase4/` directory. From inside `ALG_Phase4_Project`:

```bash
python -m venv .venv
source .venv/Scripts/activate
python -m pip install -r requirements.txt
python -m unittest -v test_alg test_phase4
```

The full experiments take more time than Phase 3 because they genuinely repeat runs 30 times. First, for a quick smoke check (stores files as `quick_*` and does **not** overwrite the full measurements):

```bash
python phase4_experiments.py --quick
```

## 2. Reproduce all actual 30-seed measurements

```bash
python phase4_experiments.py
python phase4_plots.py
python phase4_report.py
python phase4_audit.py
python phase4_file_guide.py
python phase4_package.py
```

Then verify:

```bash
python -m unittest -v test_alg test_phase4
```

**Note:** `python phase4_experiments.py` overwrites the **full** `results/phase4_*.csv` data with **new actual measurements on your machine**. This is intentional and scientifically correct. Before rerunning, save a copy of the original recorded results if you want to preserve both environments. `python phase4_plots.py` and `python phase4_report.py` regenerate the figures and PDF **from those current CSVs**, with no hardcoded outcome numbers.

You may capture screenshots in VS Code of the real test output and full run output, as well as the generated `figures/` files. Add your genuine screenshots to `screenshots/` and use the README checklist for submission.

## 3. Methods and reproducibility

### Objective and constraints

Maximize the number of unweighted jobs on **one resource**, where intervals `[start, finish)` are non-overlapping. `start_time < finish_time`; consecutive jobs sharing an endpoint are allowed. All candidate solutions are checked for compatibility. Direction: **higher fitness** is better; **smaller relative gap** is better.

For an exact nonzero optimum `f*` (from earliest-finish Greedy):

`relative_gap_percent = 100 * (f* - f_algorithm) / f*`

### Three compared methods

| Method | Description | Random? |
|---|---|---|
| **GA + Greedy Repair** | Phase 3 original binary GA (tournament, one-point crossover, mutation, elitism, feasibility repair) | Yes |
| **Exact earliest-finish Greedy** | Classical provably optimal rule for this single-resource, unweighted interval selection problem | No |
| **Random-Repaired Search** | Repeated independent random bitmasks, SAME Greedy feasibility repair, retain best; budget matched to GA candidate evaluations for that instance/seed | Yes |

The deterministic Greedy baseline is **not** beaten in quality for this simple problem. GA is compared to it to measure optimality gap and efficiency; no novel optimization algorithm is claimed. The random baseline is included for a meaningful stochastic comparison with paired seed-index trials. Note that equal *candidate evaluation counts* are not equal *wall-time budgets*.

### Default GA parameters

Population 30; generations up to 100; crossover 0.80; per-bit mutation 0.05; initialization probability 0.50; tournament 3; elite 1. Stop when exact optimum reached or 100 generations.

### Parameter tuning (separate from final testing)

**Tuning-only** datasets use 40 and 80 non-overlapping tasks (different sizes from final 25/60/111). Parameters: population `{20, 30, 60}` and mutation `{0.01, 0.05, 0.10}`. Other parameters remain at defaults. 30 seeds per configuration/instance. The descriptive setting selected from tuning is **not retroactively applied** to final benchmark results, preventing post-hoc reporting. More sophisticated tuning would require additional holdout studies.

## 4. Results and figures

Results saved as actual run-level data:

| Path | Meaning |
|---|---|
| `results/phase4_run_level.csv` | All 900 final observations with seed, method, fitness, exact optimum, gap, time, evaluation count, feasibility and selected IDs |
| `results/phase4_tuning_runs.csv` | All 540 tuning observations |
| `results/phase4_paired_runs.csv` | GA vs Random-Repaired Search paired seed-index fitness/evaluations |
| `results/phase4_convergence_history.csv` | Full best-so-far history per GA run |
| `results/phase4_tuning_histories.csv` | Per-generation histories for every tuning run |
| `results/phase4_summary.csv` | Best, mean, sample standard deviation, worst, 95% t confidence interval, relative gap, mean time and feasible rate |
| `results/phase4_statistics.csv` | Paired Wilcoxon one-sided tests (when possible), rank-biserial effect size, Bonferroni correction |
| `results/phase4_tuning_summary.csv` | Tuning means, confidence intervals, gaps and times |
| `results/phase4_environment.json` | Actual measured environment and experimental protocol |
| `results/phase4_verification.json` | Assertion-based consistency checks |
| `results/phase4_independent_audit.json` | Separately recomputed CSV aggregates/source fingerprints, output from phase4_audit.py |
| `results/quick_smoke_check_3_seeds.zip` | Archived preliminary 3-seed quick test (not final report findings) |
| `results/phase4_best_solutions.json` | Actual best GA solutions used for Gantt schedule |
| `results/phase4_windows_full_run_log.txt` | Actual captured Windows Python execution output |

Figures in `figures/`:

1. `fig01_convergence.png`: mean GA convergence over seeds
2. `fig02_objective_comparison.png`: objective value comparison
3. `fig03_execution_time.png`: measured time comparison
4. `fig04_fitness_boxplot.png`: boxplot across repeated runs
5. `fig05_best_schedule.png`: non-overlapping schedule visualization
6. `fig06_parameter_heatmap.png`: tuning heatmap
7. `fig07_mutation_sensitivity.png`: mutation sensitivity curves
8. `fig08_gap_by_size.png`: gap versus size and overlap profile

The PDF `Phase4_Experimental_Evaluation_Report.pdf` is generated from the same CSV/PNG files, **not manually transcribed findings**.

## 5. Statistics (what the script calculates)

- Best, mean, **sample SD**, worst over 30 seeds for each method/instance.
- Student t-based approximate **95% CI** for mean fitness (30 seeds).
- Feasible percentage; gap relative to exact Greedy optimum for maximization.
- Paired GA vs randomized baseline Wilcoxon signed-rank (alternative GA > random), excluding zero differences. If all pairs tie, mark `N/A`, not a fake p-value. Rank-biserial effect size and Bonferroni adjustment for 10 datasets are recorded.
- For exact Greedy, objective SD is exactly zero because the method is deterministic; 30 repeated times are NOT independent solution samples.

## 6. Final checks before official Phase 4 submission

1. Windows machine run is completed and fully verified; preserve the captured Windows CSVs and logs as evidence. Avoid mixing timings from different machines.
2. The original real screenshot of 19 passing unit tests is included. Capture **additional real screenshots** of full experiment output and graphs opened in VS Code / Windows, plus the corrected dashboard. Generated figures are NOT screenshots of a desktop application.
3. Update the **team contribution table** in the PDF with actual division of work; those contributions cannot be invented.
4. Keep one organized PDF report of Parts 1–6. Submit runnable `.py` files, baseline code, raw CSV, dataset provenance, and figures. This complete ZIP is packaged as a convenient bundle; the assignment PDF does not specifically require a ZIP extension.
5. Read and understand the full code and results; all team members should be able to explain the methods.

## Sources

- [Mathprog-ORlib PTSP benchmark and download details](https://andreas-ernst.github.io/Mathprog-ORlib/info/readmePTSP.html)
- [Original Phase 3 GitHub repository, `main` branch](https://github.com/khaledAlzeer/task-scheduling-ga-greedy)
- `Algorithms_Project_Phase_4.pdf` — Instructor's requirements (used to design this evaluation)

**Research integrity:** These conclusions are limited to the supplied scheduling formulation and synthetic derived datasets. Do not claim the GA is provably better than exact Greedy, or that this evaluation solves the full PTSP staffing problem.


## 7. Phase 4 dashboard and instructor file guide

Launch the read-only dashboard (it never changes experiment results):

```bash
python -m streamlit run phase4_dashboard.py
```

`phase4_dashboard.py` uses side-by-side bars (rather than a misleading stacked chart) for GA-versus-exact comparisons. The full file-by-file and figure-by-figure explanation is `Phase4_Project_File_Guide.pdf`. Rebuild it using `python phase4_file_guide.py`. Both PDF generators read the measurements and figure files already saved in this Phase 4 folder.

## 8. GitHub and Streamlit Community Cloud deployment

This Phase 4 project uses a **separate GitHub repository** from Phase 3. Its proposed repository name is `alg-phase4-experimental-evaluation`.

Once the GitHub repository exists, deploy the Streamlit app using these values:

| Setting | Value |
|---|---|
| Repository | `khaledAlzeer/alg-phase4-experimental-evaluation` (after creation) |
| Branch | `main` |
| Main file path | `phase4_dashboard.py` |
| Dependencies | `requirements.txt` |

The app **reads checked-in measured CSV/PNG artifacts**; it does not fabricate statistics, alter the datasets, or execute new GA experiments when visitors browse it. The dashboard does not need local Windows-specific paths to display results.

**After the Streamlit deployment is verified:** replace the *Phase 4 live dashboard* status at the very top with the real URL, then commit and push that README change. Never use the Phase 3 app URL as the Phase 4 demo link.

**Public-repository review:** before pushing, verify there are no secrets or personally sensitive paths in logs, and ensure team members agree to publish their names/IDs if those are included in the report.

