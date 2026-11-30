"""Audit the saved final Phase 4 Windows measurements without rerunning experiments.

Run: python phase4_audit.py
Only compares persisted raw CSVs and derived summaries (no invented measurements).
"""
from __future__ import annotations
from pathlib import Path
import hashlib
import json
import math
import pandas as pd

ROOT=Path(__file__).resolve().parent
RES=ROOT/'results'
EXPECTED_CSV_SHA='25848b86502b11a434eef4c661ff560a3c30e398ecb05f5674b369b753856b63'
EXPECTED_GIT_BLOB='c8faa873d831f51a8a6345135dd087f1054f9ec5'

def git_blob(path):
    b=path.read_bytes();return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()

def audit():
    raw=pd.read_csv(RES/'phase4_run_level.csv')
    summary=pd.read_csv(RES/'phase4_summary.csv')
    tuning=pd.read_csv(RES/'phase4_tuning_runs.csv')
    paired=pd.read_csv(RES/'phase4_paired_runs.csv')
    checks={
        'final_records_exactly_2340':len(raw)==26*30*3,
        'tuning_records_exactly_540':len(tuning)==540,
        'paired_records_exactly_780':len(paired)==26*30,
        'twenty_six_final_cases':raw.instance.nunique()==26,
        'three_baselines':set(raw.algorithm)=={'GA','Exact Greedy','Random-Repaired Search'},
        'every_method_case_30_observations':raw.groupby(['instance','algorithm']).size().eq(30).all(),
        'ga_seeds_1001_through_1030':set(raw.loc[raw.algorithm=='GA','seed'])==set(range(1001,1031)),
        'every_tuning_configuration_30_observations':tuning.groupby(['tuning_instance','population_size','mutation_rate']).size().eq(30).all(),
        'all_final_feasible':raw.feasible.astype(bool).all(),
        'all_tuning_feasible':tuning.feasible.astype(bool).all(),
        'no_fitness_above_exact_optimum':(raw.fitness<=raw.exact_optimum).all(),
        'no_negative_fitness':(raw.fitness>=0).all(),
        'sixteen_phase3_scaling_files_verified': all(
            (lambda name, info: (
                (ROOT/'data'/name).is_file()
                and hashlib.sha256((ROOT/'data'/name).read_bytes()).hexdigest() == info['sha256']
                and len(pd.read_csv(ROOT/'data'/name)) == info['rows']
            ))(name, json.loads((ROOT/'data/PHASE3_SCALING_MANIFEST.json').read_text(encoding='utf-8'))['files'][name])
            for n in (200,400,800,1000)
            for name in ([f'Khaled_Phase3_extended_{n}.csv'] +
                         [f'Khaled_Phase3_{n}_{p}.csv' for p in ('best','average','worst')])
        ),
        'original_dataset_fingerprint':hashlib.sha256((ROOT/'data/Khaled_Activity_Selection_Dataset_111.csv').read_bytes()).hexdigest()==EXPECTED_CSV_SHA,
        'original_github_alg_blob_fingerprint':git_blob(ROOT/'alg.py')==EXPECTED_GIT_BLOB,
    }
    summary_means=True;summary_deviations=True;summary_times=True;summary_gaps=True
    for (instance,algorithm), g in raw.groupby(['instance','algorithm']):
        row=summary[(summary.instance==instance)&(summary.algorithm==algorithm)]
        if len(row)!=1:
            summary_means=False;summary_deviations=False;summary_times=False;summary_gaps=False
            continue
        row=row.iloc[0]
        summary_means &= math.isclose(row['mean'],g.fitness.mean(),abs_tol=1e-6)
        summary_deviations &= math.isclose(row['sd'],g.fitness.std(ddof=1),abs_tol=1e-6)
        summary_times &= math.isclose(row['time_mean_seconds'],g.elapsed_seconds.mean(),abs_tol=1e-6)
        summary_gaps &= math.isclose(row['mean_gap_percent'],g.gap_percent.mean(),abs_tol=1e-6)
    checks['summary_means_recomputed_from_raw']=summary_means
    checks['summary_sample_sds_recomputed_from_raw']=summary_deviations
    checks['summary_times_recomputed_from_raw']=summary_times
    checks['summary_gaps_recomputed_from_raw']=summary_gaps
    checks={k:bool(v) for k,v in checks.items()}
    output={'overall_passed':all(checks.values()),'checks':checks,
            'provenance':'Recalculated from included CSVs; does not claim a fresh CPU benchmark execution.',
            'source':'Windows-run CSVs and SHA-256/git blob fingerprints within this standalone Phase 4 project.'}
    (RES/'phase4_independent_audit.json').write_text(json.dumps(output,indent=2),encoding='utf-8')
    print('PHASE4 INDEPENDENT AUDIT:', 'PASSED' if output['overall_passed'] else 'FAILED')
    for name,val in checks.items():print(('PASS' if val else 'FAIL'),name)
    if not output['overall_passed']:raise SystemExit(1)

if __name__=='__main__':audit()
