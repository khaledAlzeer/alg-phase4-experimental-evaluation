"""Read-only Phase 4 experimental evaluation dashboard.

All displayed results come from real run-level CSVs and figures already generated
by phase4_experiments.py and phase4_plots.py. It NEVER executes benchmarks,
changes seeds, or changes the measured CSV files.

Launch: python -m streamlit run phase4_dashboard.py
"""
from __future__ import annotations

from pathlib import Path
import json
import re
import numpy as np
import pandas as pd
import altair as alt
import streamlit as st

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"
FIGURES = ROOT / "figures"
SCREENSHOTS = ROOT / "screenshots"

st.set_page_config(
    page_title="ALG | Phase 4 Evaluation",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
.block-container {padding-top: 1.8rem; padding-bottom: 3rem;}
.block-container h1 {letter-spacing: -.04em;}
[data-testid="stMetric"] {background: rgba(128,128,128,.07); border: 1px solid rgba(128,128,128,.17); border-radius: .75rem; padding: .9rem 1rem;}
.small-note {color: #69737f; font-size: .89rem;}
</style>
""", unsafe_allow_html=True)

REQUIRED = {
    "raw": RESULTS / "phase4_run_level.csv",
    "summary": RESULTS / "phase4_summary.csv",
    "tuning": RESULTS / "phase4_tuning_summary.csv",
}
missing = [str(p.relative_to(ROOT)) for p in REQUIRED.values() if not p.exists()]
if missing:
    st.error("Missing experiment data: " + ", ".join(missing))
    st.info("Run `python phase4_experiments.py` from the project root first.")
    st.stop()

@st.cache_data(show_spinner=False)
def read_csv(filepath: str, modified_ns: int) -> pd.DataFrame:
    return pd.read_csv(filepath)

def load_csv(path: Path) -> pd.DataFrame:
    return read_csv(str(path), path.stat().st_mtime_ns)

def optional_csv(name: str) -> pd.DataFrame:
    p = RESULTS / name
    return load_csv(p) if p.exists() else pd.DataFrame()

def optional_json(name: str):
    p = RESULTS / name
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (ValueError, OSError) as exc:
        st.warning(f"Could not read {name}: {exc}")
        return None

def csv_download(df: pd.DataFrame, name: str, label: str) -> None:
    st.download_button(label, df.to_csv(index=False).encode("utf-8"),
                       file_name=name, mime="text/csv", on_click="ignore")

def human_name(s: str) -> str:
    return str(s).replace("Random-Repaired Search", "Random-Repaired")

raw = load_csv(REQUIRED["raw"])
summary = load_csv(REQUIRED["summary"])
tuning = load_csv(REQUIRED["tuning"])
stats = optional_csv("phase4_statistics.csv")
convergence = optional_csv("phase4_convergence_history.csv")
tuning_runs = optional_csv("phase4_tuning_runs.csv")
verification = optional_json("phase4_verification.json") or {}
environment = optional_json("phase4_environment.json") or {}
tune_selection = optional_json("phase4_tuning_selection.json") or {}

expected_raw = {"instance", "algorithm", "seed", "fitness", "exact_optimum", "elapsed_seconds", "feasible"}
expected_summary = {"instance", "algorithm", "best", "mean", "sd", "time_mean_seconds", "feasible_percent"}
if not expected_raw.issubset(raw.columns) or not expected_summary.issubset(summary.columns):
    st.error("CSV schemas do not match the Phase 4 experiment scripts. Restore the generated CSV files.")
    st.stop()

def instance_sort_key(name: str):
    match = re.match(r"^(\d+)-(.*)$", str(name))
    if not match:
        return (99999, 9, str(name))
    return (int(match.group(1)),
            {'best':0,'average':1,'worst':2,'extended':3,'original-PTSP':4}.get(match.group(2),8),
            str(name))

instances = sorted(raw.instance.unique().tolist(), key=instance_sort_key)
expected_instances = 26
expected_rows = expected_instances * 3 * 30
expected_per_method = expected_instances * 30
observed_instances = len(instances)
algorithms = [v for v in ["GA", "Random-Repaired Search", "Exact Greedy"] if v in raw.algorithm.unique()]

st.sidebar.header("Explore measured results")
selected_instance = st.sidebar.selectbox("Benchmark instance", instances,
                                        index=instances.index("111-average") if "111-average" in instances else 0)
st.sidebar.caption("All metrics below are loaded from this project's CSV files.")
st.sidebar.markdown("**Optimization goal:** maximize the number of non-overlapping tasks.")
st.sidebar.markdown("**Back-to-back tasks:** allowed (`start ≥ previous finish`).")
st.sidebar.divider()
st.sidebar.markdown("**Run audit**")
counts = raw.groupby(["instance", "algorithm"]).size()
completed = bool(len(raw) == expected_rows and observed_instances == expected_instances
                 and len(counts) == expected_instances * 3
                 and counts.eq(30).all()) if len(counts) else False
st.sidebar.write(f"Independent seeds per instance/method: **{'30' if completed else 'not consistently 30'}**")
st.sidebar.write(f"Raw evaluation records: **{len(raw):,}**")
st.sidebar.write(f"Tuning records: **{len(tuning_runs):,}**")
if not completed:
    st.sidebar.warning("Legacy/partial results detected. A complete expanded run requires 26 cases and 2,340 observations.")
st.sidebar.caption("Re-run the experiments on the student's computer to measure that computer's timing.")

st.title("Phase 4 | Experimental Evaluation")
st.caption("Activity Selection · Genetic Algorithm vs Exact Greedy vs Random-Repaired Search · Real measured data")
if not completed:
    st.warning(f"Historical or incomplete evaluation: {observed_instances}/26 cases, {len(raw):,}/2,340 final rows. "
               "Metrics and figures below describe the *saved* dataset, not completed expanded experiments. "
               "Run the updated experiments and plots on Windows before the revised submission.")
else:
    st.success("Verified expanded 26-case / 2,340-row evaluation loaded from saved CSV files.", icon="✅")

filtered_summary = summary.loc[summary.instance == selected_instance].copy()
filtered_raw = raw.loc[raw.instance == selected_instance].copy()
optimum = int(filtered_raw.exact_optimum.iloc[0])
ga = filtered_summary.loc[filtered_summary.algorithm == "GA"]
ga_mean = float(ga["mean"].iloc[0]) if len(ga) else float("nan")
ga_gap = 100 * (optimum - ga_mean) / optimum if optimum else 0.0

m1, m2, m3, m4 = st.columns(4)
m1.metric("Exact optimum", f"{optimum} tasks")
m2.metric("GA mean fitness", f"{ga_mean:.2f} tasks")
m3.metric("GA relative gap", f"{ga_gap:.2f}%")
m4.metric("Feasible solutions", f"{100*filtered_raw.feasible.astype(bool).mean():.1f}%")

p1, p2, p3, p4, p5 = st.tabs([
    "Overview", "All 8 figures", "Individual runs", "Parameter analysis", "Evidence & reproducibility"
])

with p1:
    st.subheader(f"Comparison for {selected_instance}")
    columns = [c for c in ["algorithm", "n_runs", "best", "mean", "sd", "worst",
                            "mean_gap_percent", "time_mean_seconds", "feasible_percent"] if c in filtered_summary]
    show = filtered_summary[columns].copy()
    show.rename(columns={"time_mean_seconds": "Mean time (s)", "mean_gap_percent": "Mean gap (%)",
                         "feasible_percent": "Feasible (%)", "sd": "Std. deviation"}, inplace=True)
    st.dataframe(show, use_container_width=True, hide_index=True)
    st.caption("Fitness is the number of selected tasks (higher is better). Gap and execution time are lower-is-better. "
               "Exact Greedy gives the proven optimum for this unweighted, one-resource interval scheduling model.")

    st.subheader("All instances: GA mean versus exact optimum")
    available_sizes = sorted({int(str(x).split('-')[0]) for x in instances if str(x).split('-')[0].isdigit()})
    chosen_sizes = st.multiselect("Filter chart by task count", available_sizes, default=available_sizes)
    chart_instances = [x for x in instances if str(x).split('-')[0].isdigit()
                       and int(str(x).split('-')[0]) in chosen_sizes]
    sub = summary[summary.algorithm.isin(["GA", "Exact Greedy"])].pivot_table(
        index="instance", columns="algorithm", values="mean", aggfunc="first")
    sub = sub.reindex([x for x in chart_instances if x in sub.index])
    # Explicit side-by-side bars: stacking fitness values would be scientifically misleading.
    sub_long = sub.reset_index().melt(
        id_vars="instance", value_vars=["GA", "Exact Greedy"],
        var_name="Algorithm", value_name="Mean selected tasks"
    )
    comparison = alt.Chart(sub_long).mark_bar().encode(
        x=alt.X("instance:N", sort=chart_instances,
                axis=alt.Axis(labelAngle=-35), title="Benchmark instance"),
        xOffset=alt.XOffset("Algorithm:N", sort=["GA", "Exact Greedy"]),
        y=alt.Y("Mean selected tasks:Q", title="Mean selected tasks (maximize)",
                scale=alt.Scale(zero=True)),
        color=alt.Color("Algorithm:N", sort=["GA", "Exact Greedy"]),
        tooltip=[alt.Tooltip("instance:N", title="Instance"),
                 alt.Tooltip("Algorithm:N"),
                 alt.Tooltip("Mean selected tasks:Q", format=".3f")],
    ).properties(height=390)
    st.altair_chart(comparison, use_container_width=True)
    st.caption("Bars are side by side (not stacked). GA mean and Exact Greedy optimum are independent values.")
    if ga.size:
        st.caption(f"{selected_instance}: across {len(filtered_raw[filtered_raw.algorithm=='GA'])} GA runs, "
                   f"mean={ga_mean:.4f}; proven optimum={optimum}. The GA is not claimed to outperform an exact algorithm.")
    csv_download(filtered_summary, f"{selected_instance}_summary.csv", "Download selected instance summary")

with p2:
    st.subheader("Figures generated from recorded results")
    st.caption("These PNGs are created by `phase4_plots.py` from raw experiment CSVs. They are not illustrative charts.")
    figure_descriptions = [
        ("fig01_convergence.png", "Fig. 1 — Mean GA convergence",
         "X: generation (early-stopped runs padded flat). Y: best-so-far task count, maximize. "
         "Lines: means over 30 seeds for 60-average, 111-average, 111-best; shaded regions: 2.5th–97.5th percentiles."),
        ("fig02_objective_comparison.png", "Fig. 2 — Objective-value comparison",
         "X: the benchmark instances shown in the expanded CSV. Y: mean selected tasks over 30 runs (higher is better). "
         "Compare GA, Random-Repaired Search, and Exact Greedy."),
        ("fig03_execution_time.png", "Fig. 3 — Execution-time comparison",
         "X: the benchmark instances shown in the expanded CSV. Y: mean measured wall time in milliseconds on a log scale (lower is better). "
         "Times reflect the machine used for the recorded run, and very short times are noisy."),
        ("fig04_fitness_boxplot.png", "Fig. 4 — Run-to-run fitness distribution",
         "X: six representative overlap instances including expanded sizes. Y: percent of exact optimum (100%=optimal). "
         "Each box summarizes 30 independent seeds, separately for GA and Random-Repaired Search."),
        ("fig05_best_schedule.png", "Fig. 5 — Best feasible schedule",
         "X: numeric benchmark time units (NOT wall-clock seconds). Y: selected task IDs. "
         "Bars show start, finish, and duration for a best GA run on the 1000-extended synthetic instance."),
        ("fig06_parameter_heatmap.png", "Fig. 6 — Parameter sensitivity heatmap",
         "X: per-bit mutation rate. Y: population size. Cell and color: mean relative gap (%) on the separate "
         "80-task tuning instance, lower is better."),
        ("fig07_mutation_sensitivity.png", "Fig. 7 — Mutation sensitivity",
         "X: mutation rate. Y: mean relative gap (%) on the separate 80-task tuning instance; "
         "each line is a different population size, lower is better."),
        ("fig08_gap_by_size.png", "Fig. 8 — Gap by benchmark size",
         "X: number of input tasks (25, 60, 111, 200, 400, 800, 1000). Y: mean GA relative gap to exact optimum (%), lower is better. "
         "Lines separate best, average, and worst overlap profiles (not runtime complexity classes)."),
    ]
    for filename, title, description in figure_descriptions:
        path = FIGURES / filename
        with st.expander(title, expanded=(filename == "fig02_objective_comparison.png")):
            if path.exists():
                st.image(str(path), use_container_width=True)
            else:
                st.warning(f"Missing: {path.relative_to(ROOT)}. Run `python phase4_plots.py`.")
            st.write(description)
            st.caption(f"Source file: figures/{filename}")

with p3:
    st.subheader(f"Run-level evidence: {selected_instance}")
    chosen = st.multiselect("Algorithm", algorithms, default=algorithms)
    runs = filtered_raw[filtered_raw.algorithm.isin(chosen)].copy()
    keep = [c for c in ["instance", "algorithm", "seed", "fitness", "exact_optimum",
                             "gap_percent", "elapsed_seconds", "feasible", "generations", "evaluations",
                             "stop_reason"] if c in runs]
    st.dataframe(runs[keep].sort_values(["algorithm", "seed"]), hide_index=True, use_container_width=True)
    if len(runs):
        csv_download(runs, f"phase4_{selected_instance}_runs.csv", "Download filtered raw runs")
    st.caption("Seeds identify independent stochastic restarts, not task IDs. Execution time is in seconds; "
               "feasible=True means the selected intervals do not overlap.")
    if not stats.empty:
        s = stats[stats.instance == selected_instance]
        if len(s):
            st.subheader("GA versus Random-Repaired: paired statistical results")
            cols = [x for x in ["test", "n_paired", "wins_GA", "ties", "wins_random", "mean_GA_minus_random",
                                 "p_one_sided", "bonferroni_num_comparisons", "p_bonferroni_adjusted", "rank_biserial", "status"] if x in s]
            st.dataframe(s[cols], hide_index=True, use_container_width=True)
            st.caption("The statistical test is for paired GA vs random baseline. Comparing a stochastic method "
                       "to the deterministic proven optimum does not require a paired stochastic test.")

with p4:
    st.subheader("Separate tuning instances — not the final test cases")
    st.caption("Parameter study uses the separate 40- and 80-task non-overlap instances. "
               "Default settings remain in the 26-instance expanded final evaluation; tuning results are reported separately.")
    if "tuning_instance" in tuning.columns:
        tune_inst = st.selectbox("Tuning instance", sorted(tuning.tuning_instance.unique()))
        t = tuning[tuning.tuning_instance == tune_inst]
    else:
        t = tuning
    tcols = [c for c in ["population_size", "mutation_rate", "n_runs", "mean_fitness",
                           "fitness_sd", "mean_gap_percent", "time_mean_seconds"] if c in t]
    st.dataframe(t[tcols].sort_values(["population_size", "mutation_rate"]),
                 hide_index=True, use_container_width=True)
    if {"population_size", "mutation_rate", "mean_gap_percent"}.issubset(t.columns):
        pivot = t.pivot(index="population_size", columns="mutation_rate", values="mean_gap_percent")
        st.write("Mean gap (%) by mutation rate and population size (lower is better)")
        st.dataframe(pivot.style.format("{:.3f}%"), use_container_width=True)
    if tune_selection:
        st.info(f"Tuning-only selection: population size **{tune_selection.get('population_size', '?')}**, "
                f"mutation rate **{tune_selection.get('mutation_rate', '?')}**. "
                "This has not been established as superior on the final test set.")
    csv_download(tuning, "phase4_tuning_summary.csv", "Download complete tuning summary")

with p5:
    st.subheader("Verification of real experiment files")
    check = {
        "26 final benchmark instances": observed_instances == 26,
        "2,340 full-evaluation records": len(raw) == 2340,
        "30 runs per instance and algorithm": completed,
        "GA 780 runs": len(raw[raw.algorithm == "GA"]) == 780,
        "Random baseline 780 runs": len(raw[raw.algorithm == "Random-Repaired Search"]) == 780,
        "Exact Greedy timing 780 runs": len(raw[raw.algorithm == "Exact Greedy"]) == 780,
        "540 tuning runs": len(tuning_runs) == 540,
        "Every recorded schedule feasible": raw.feasible.astype(str).str.lower().eq("true").all(),
        "Fitness never exceeds exact optimum": (raw.fitness <= raw.exact_optimum).all(),
    }
    for label, value in check.items():
        st.write(("✅" if value else "⚠️") + " " + label)
    if verification:
        with st.expander("Experiment script's verification record"):
            st.json(verification)
    st.subheader("Execution environment")
    if (RESULTS / "phase4_windows_hardware.txt").exists():
        st.markdown("**Windows hardware record supplied by the student's device**")
        st.code((RESULTS / "phase4_windows_hardware.txt").read_bytes().decode("utf-16" if (RESULTS / "phase4_windows_hardware.txt").read_bytes().startswith((b'\xff\xfe', b'\xfe\xff')) else "utf-8-sig", errors="replace"))
    else:
        st.info("No student Windows hardware record found. To measure on Windows, save results/phase4_windows_hardware.txt.")
    if environment:
        st.markdown("**Metadata saved by the experiment script**")
        keys = ["execution_environment", "python_version", "operating_system", "cpu_model", "pandas", "numpy", "matplotlib", "scipy"]
        shown = {k: environment[k] for k in keys if k in environment}
        st.json(shown)
    if (RESULTS / "phase4_windows_packages.txt").exists():
        with st.expander("Installed Python package versions on student's Windows environment"):
            st.code((RESULTS / "phase4_windows_packages.txt").read_text(encoding="utf-8", errors="replace"))
    st.subheader("Screenshots taken directly by the student")
    SCREENSHOTS.mkdir(exist_ok=True)
    shots = [p for p in sorted(SCREENSHOTS.iterdir()) if p.suffix.lower() in {".png", ".jpg", ".jpeg"}
             and "reconstructed" not in p.stem.lower()]
    if not shots:
        st.info("No original screen captures were detected yet. Place real VS Code/Terminal screenshots into screenshots/.")
    for path in shots:
        with st.expander(path.name):
            st.image(str(path), use_container_width=True)
            st.caption("Original screenshot file from screenshots/. Verify its visible command, timestamps, and result before submitting.")
    st.subheader("How the examiner can reproduce")
    st.code("python -m unittest -v test_alg test_phase4\npython phase4_experiments.py\npython phase4_plots.py\npython -m streamlit run phase4_dashboard.py", language="bash")
    st.caption("The dashboard is read-only: no benchmark computations are run when navigating tabs. "
               "Re-running experiments overwrites and refreshes the measured result CSVs.")

st.divider()
st.caption("ALG Phase 4 | Data source: local results/*.csv and figures/*.png | Exact optimum is valid "
           "only for unweighted single-resource interval scheduling, not the full personnel-staffing PTSP problem.")
