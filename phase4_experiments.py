"""Phase 4: real measured GA vs baseline experiments and parameter sensitivity.

Uses exact Phase 3 alg.py from github.com/khaledAlzeer/task-scheduling-ga-greedy
(c8faa873d831f51a8a6345135dd087f1054f9ec5).
No fabricated experiment measurements. CSV output includes every individual run.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import random
import statistics
import sys
import time
from datetime import datetime, timezone

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import t as student_t, wilcoxon, rankdata
from alg import Task, exact_greedy, finish_order, is_feasible, repair, run_genetic_algorithm
from data_io import read_input, infer_columns, make_tasks

ROOT=Path(__file__).resolve().parent
DATA=ROOT/'data'
RESULTS=ROOT/'results'
FIGURES=ROOT/'figures'
BASE=DATA/'Khaled_Activity_Selection_Dataset_111.csv'
SOURCE_SHA256='25848b86502b11a434eef4c661ff560a3c30e398ecb05f5674b369b753856b63'
EXPECTED_PHASE3_DERIVED_SHA256={
    'Khaled_Phase3_25_best.csv':'fb53519671d296657840c0516ad0964dca3bb6bc97b6d132480dec18c0b63a67',
    'Khaled_Phase3_25_average.csv':'bb17c1f26252bd44faf4d4244b26f53c6570daf9ea1314d990ce47f0b2582db7',
    'Khaled_Phase3_25_worst.csv':'a59c0dc9ca491b04b3396bb25b39d4e311d57dd14a652abab7748ac7f5aa659b',
    'Khaled_Phase3_60_best.csv':'446a11d1e613ebb218553cca5b5c08b1df6761ebf3f3ba18661fe8b00c5e0994',
    'Khaled_Phase3_60_average.csv':'14b78c3c485f887a0eb2b96500dbb5823a900486983dc4559e5dbf6ba07e4e0c',
    'Khaled_Phase3_60_worst.csv':'e4d507a3cfe0b5d290027a9476bdee30ab1b2d463272fe29fd350419b2e19f27',
    'Khaled_Phase3_111_best.csv':'fa913f3f00e0d9e28b228df29a830640f309e43798a6851bf115c5640c3b6862',
    'Khaled_Phase3_111_average.csv':'01871c96d28c1657bbb4a75f0859ad5e0d1181a2192814a02be9cc950cc2f9e2',
    'Khaled_Phase3_111_worst.csv':'a57b4e2020424c4a02a3401abceecf546b07a37ba37a58d6737be5a253718a7f',
}
PHASE3_BLOB_SHA='c8faa873d831f51a8a6345135dd087f1054f9ec5'
BASE_CFG={'population_size':30,'max_generations':100,'crossover_rate':0.80,'mutation_rate':0.05,'initial_probability':0.50,'tournament_size':3,'elite_count':1}
SEEDS=list(range(1001,1031))
TUNE_SEEDS=list(range(5001,5031))
POPULATIONS=[20,30,60]
MUTATIONS=[0.01,0.05,0.10]


def sha256(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def git_blob_sha(path):
    data=path.read_bytes()
    return hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()

def load(path):
    df,_=read_input(path.name,path.read_bytes())
    return make_tasks(df,infer_columns(df))

def write_jobs(path,jobs):
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f);w.writerow(['task_id','start_time','finish_time'])
        for j in jobs:w.writerow([j.task_id,f'{j.start:.8g}',f'{j.finish:.8g}'])


def phase3_profiles(original,n):
    """Precisely the Phase 3 deterministic transformation, generation seed 42."""
    ds=[j.finish-j.start for j in original[:n]]
    ids=[j.task_id for j in original[:n]]
    cursor=0.; best=[]
    for tid,d in zip(ids,ds):
        best.append(Task(tid,cursor,cursor+d));cursor+=d
    rng=random.Random(42);cursor=0.;avg=[]
    for i,(tid,d) in enumerate(zip(ids,ds)):
        if i:cursor+=max(1,math.ceil(ds[i-1]*rng.uniform(.45,.75)))
        avg.append(Task(tid,cursor,cursor+d))
    worst=[Task(tid,0.,d) for tid,d in zip(ids,ds)]
    return {'best':best,'average':avg,'worst':worst}


def prepare_datasets():
    if sha256(BASE)!=SOURCE_SHA256:raise RuntimeError('Original 111-job CSV fingerprint mismatch: stop.')
    if git_blob_sha(ROOT/'alg.py')!=PHASE3_BLOB_SHA:raise RuntimeError('alg.py differs from Phase 3 GitHub original: stop.')
    original=load(BASE)
    if len(original)!=111:raise RuntimeError('Expected exactly 111 original jobs.')
    dat=DATA/'Data_10_51_111_66.dat'
    if dat.exists():
        from_dat=load(dat)
        if [(t.task_id,t.start,t.finish) for t in from_dat]!=[(t.task_id,t.start,t.finish) for t in original]:
            raise RuntimeError('Original .dat and CSV Job interval extract differ.')
    cases={};manifest={'source_original_csv_sha256':SOURCE_SHA256,'source_github_alg_blob_sha':PHASE3_BLOB_SHA,'source_url':'https://andreas-ernst.github.io/Mathprog-ORlib/info/readmePTSP.html','original_ptsp_file':'Data_10_51_111_66.dat','derived_overlap_profiles':'best=back-to-back no overlap; average=seeded moderate overlap; worst=all start at zero; these are not theoretical complexity cases','generated_files':{}}
    for n in (25,60,111):
        for label,jobs in phase3_profiles(original,n).items():
            name=f'{n}-{label}'
            fname=f'Khaled_Phase3_{n}_{label}.csv'
            write_jobs(DATA/fname,jobs)
            if sha256(DATA/fname)!=EXPECTED_PHASE3_DERIVED_SHA256[fname]:raise RuntimeError(f'Phase 3 derived fingerprint mismatch for {fname}')
            cases[name]=jobs
            manifest['generated_files'][fname]={'instance':name,'sha256':sha256(DATA/fname),'rows':len(jobs),'exact_optimum':len(exact_greedy(jobs)),'derived':True}
    cases['111-original-PTSP']=original
    # Verified synthetic scaling datasets imported from Phase 3.
    scaling = json.loads(
        (DATA/'PHASE3_SCALING_MANIFEST.json').read_text(encoding='utf-8')
    )
    scaling_optima = {}

    for n in (200, 400, 800, 1000):
        for profile in ('best', 'average', 'worst', 'extended'):
            fname = (
                f'Khaled_Phase3_extended_{n}.csv'
                if profile == 'extended'
                else f'Khaled_Phase3_{n}_{profile}.csv'
            )
            info = scaling['files'][fname]
            path = DATA/fname

            if sha256(path) != info['sha256']:
                raise RuntimeError(f'Dataset SHA mismatch: {fname}')

            jobs = load(path)
            optimum = len(exact_greedy(jobs))

            if len(jobs) != info['rows'] or optimum != info['exact_optimum']:
                raise RuntimeError(f'Dataset verification failed: {fname}')

            name = f'{n}-{profile}'
            cases[name] = jobs
            scaling_optima[name] = optimum

            manifest['generated_files'][fname] = {
                'instance': name,
                'sha256': info['sha256'],
                'rows': len(jobs),
                'exact_optimum': optimum,
                'derived': True,
                'provenance': 'Phase 3 synthetic scaling dataset'
            }
    (DATA/'PHASE4_DATA_MANIFEST.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    expected={'25-best':25,'25-average':11,'25-worst':1,'60-best':60,'60-average':28,'60-worst':1,'111-best':111,'111-average':52,'111-worst':1,'111-original-PTSP':3}
    expected.update(scaling_optima)
    for name,jobs in cases.items():
        val=len(exact_greedy(jobs))
        if val!=expected[name]:raise AssertionError(f'{name} expected {expected[name]}, found {val}')
    return cases,manifest


def random_repaired_search(jobs,seed,evaluation_budget,initial_probability=0.50):
    """Simple randomized baseline; match GA candidate evaluations for this seed.
    Repeatedly sample a binary mask and apply the SAME Greedy feasibility repair.
    This is not exact Greedy and has no crossover/selection/elitism.
    """
    t0=time.perf_counter()
    rng=random.Random(seed+500000)
    order=finish_order(jobs);opt=len(exact_greedy(jobs,order));n=len(jobs)
    best=[0]*n;best_score=0
    for _ in range(evaluation_budget):
        bits=[int(rng.random()<initial_probability) for _ in range(n)]
        bits=repair(bits,jobs,order);score=sum(bits)
        if score>best_score:
            best,best_score=bits,score
    elapsed=time.perf_counter()-t0
    assert is_feasible(best,jobs) and best_score<=opt
    return {'fitness':best_score,'selected_ids':';'.join(jobs[i].task_id for i in order if best[i]),'elapsed_seconds':elapsed,'feasible':True,'evals':evaluation_budget,'gap':opt-best_score,'bits':best}


def _row(instance,jobs,algorithm,seed,fitness,opt,elapsed,evaluations,generations,feasible,selected_ids,stop_reason,pop,mutation):
    return {'instance':instance,'size':len(jobs),'profile':instance.split('-',1)[-1] if instance!='111-original-PTSP' else 'original-PTSP','algorithm':algorithm,'seed':seed,
            'population_size':pop,'mutation_rate':mutation,'crossover_rate':BASE_CFG['crossover_rate'],'max_generations':BASE_CFG['max_generations'],
            'fitness':int(fitness),'exact_optimum':opt,'gap':opt-int(fitness),'gap_percent':100*(opt-int(fitness))/opt if opt else 0.0,
            'elapsed_seconds':elapsed,'feasible':bool(feasible),'generations':generations,'evaluations':evaluations,
            'stop_reason':stop_reason,'selected_ids':selected_ids}


def ci95(values):
    v=np.asarray(values,dtype=float);n=len(v)
    if n<2:return (float(v[0]),float(v[0]))
    avg=float(np.mean(v));sem=float(np.std(v,ddof=1))/math.sqrt(n)
    m=float(student_t.ppf(.975,n-1))*sem
    return avg-m,avg+m


def csv_save(rows,path):
    pd.DataFrame(rows).to_csv(path,index=False,float_format='%.9g')


def evaluate_final(cases,seeds,prefix='phase4'):
    records=[];histories=[];best_solutions={};pair_results=[]
    for name,jobs in cases.items():
        opt=len(exact_greedy(jobs));order=finish_order(jobs)
        assert opt>0
        for k,seed in enumerate(seeds):
            ga=run_genetic_algorithm(jobs,seed=seed,**BASE_CFG)
            assert ga.exact_greedy_count==opt and is_feasible(ga.chromosome,jobs) and ga.gap==opt-ga.fitness
            gselected=';'.join(t.task_id for t in ga.selected)
            records.append(_row(name,jobs,'GA',seed,ga.fitness,opt,ga.elapsed_seconds,ga.evaluations,ga.generations,True,gselected,ga.stop_reason,BASE_CFG['population_size'],BASE_CFG['mutation_rate']))
            # Each random-repaired baseline gets the identical number of chromosome
            # repair/evaluations as that particular GA run, ensuring equal eval budget.
            rr=random_repaired_search(jobs,seed,ga.evaluations,BASE_CFG['initial_probability'])
            records.append(_row(name,jobs,'Random-Repaired Search',seed,rr['fitness'],opt,rr['elapsed_seconds'],rr['evals'],None,True,rr['selected_ids'],'matched GA evaluations',None,None))
            t0=time.perf_counter();indices=exact_greedy(jobs,order);gt=time.perf_counter()-t0
            bits=[int(i in indices) for i in range(len(jobs))]
            assert is_feasible(bits,jobs) and len(indices)==opt
            ids=';'.join(jobs[i].task_id for i in indices)
            records.append(_row(name,jobs,'Exact Greedy',seed,len(indices),opt,gt,len(jobs),None,True,ids,'deterministic exact',None,None))
            pair_results.append({'instance':name,'seed':seed,'ga_fitness':ga.fitness,'random_repaired_fitness':rr['fitness'],'paired_diff':ga.fitness-rr['fitness'],'ga_evaluations':ga.evaluations,'random_evaluations':rr['evals']})
            for g,value in enumerate(ga.history):histories.append({'instance':name,'seed':seed,'generation':g,'best_so_far':value,'exact_optimum':opt})
            if name not in best_solutions or ga.fitness>best_solutions[name]['fitness']:
                best_solutions[name]={'seed':seed,'fitness':ga.fitness,'selected_jobs':[{'task_id':t.task_id,'start':t.start,'finish':t.finish} for t in ga.selected],'exact_optimum':opt,'history':ga.history}
        print(f'{name:19s} n={len(jobs):3d}  GA mean={np.mean([r["fitness"] for r in records if r["instance"]==name and r["algorithm"]=="GA"]):.2f}  opt={opt}',flush=True)
    raw=pd.DataFrame(records);raw.to_csv(RESULTS/f'{prefix}_run_level.csv',index=False,float_format='%.9g')
    pd.DataFrame(histories).to_csv(RESULTS/f'{prefix}_convergence_history.csv',index=False)
    pd.DataFrame(pair_results).to_csv(RESULTS/f'{prefix}_paired_runs.csv',index=False)
    (RESULTS/f'{prefix}_best_solutions.json').write_text(json.dumps(best_solutions,indent=2),encoding='utf-8')
    return raw,best_solutions


def tune_params(original,seeds,prefix='phase4'):
    """Separate 40- and 80-job synthetic tuning-only cases, never final test instances."""
    tuning={}
    for n in (40,80):
        jobs=[];cursor=0.0
        for i,j in enumerate(original[:n]):
            d=j.finish-j.start
            jobs.append(Task(j.task_id,cursor,cursor+d))
            cursor+=d
        label=f'tuning-{n}-nonoverlap'
        tuning[label]=jobs
        write_jobs(DATA/f'{label}.csv',jobs)
    records=[];hist=[]
    for name,jobs in tuning.items():
        optimum=len(exact_greedy(jobs))
        for pop in POPULATIONS:
            for rate in MUTATIONS:
                cfg={**BASE_CFG,'population_size':pop,'mutation_rate':rate}
                for seed in seeds:
                    result=run_genetic_algorithm(jobs,seed=seed,**cfg)
                    assert is_feasible(result.chromosome,jobs)
                    records.append({'tuning_instance':name,'size':len(jobs),'population_size':pop,'mutation_rate':rate,'seed':seed,'fitness':result.fitness,'exact_optimum':optimum,'gap':result.gap,'gap_percent':100*result.gap/optimum,'elapsed_seconds':result.elapsed_seconds,'generations':result.generations,'evaluations':result.evaluations,'feasible':True})
                    for gen,x in enumerate(result.history):hist.append({'tuning_instance':name,'population_size':pop,'mutation_rate':rate,'seed':seed,'generation':gen,'best_so_far':x,'exact_optimum':optimum})
                print(f'tuning {name:24s} P={pop} mutation={rate:.2f} complete',flush=True)
    tuning_raw=pd.DataFrame(records)
    tuning_raw.to_csv(RESULTS/f'{prefix}_tuning_runs.csv',index=False,float_format='%.9g')
    pd.DataFrame(hist).to_csv(RESULTS/f'{prefix}_tuning_histories.csv',index=False)
    return tuning_raw


def summarize(raw,prefix='phase4'):
    rows=[]
    for (name,algo),g in raw.groupby(['instance','algorithm'],sort=False):
        x=g['fitness'].to_numpy(dtype=float)
        secs=g['elapsed_seconds'].to_numpy(dtype=float)
        low,high=ci95(x)
        rows.append({'instance':name,'size':int(g['size'].iloc[0]),'algorithm':algo,'n_runs':len(g),'direction':'maximize selected task count',
                     'exact_optimum':int(g['exact_optimum'].iloc[0]),'best':int(np.max(x)),'mean':np.mean(x),'sd':np.std(x,ddof=1),'worst':int(np.min(x)),
                     'ci95_mean_low':low,'ci95_mean_high':high,'mean_gap_percent':np.mean(g['gap_percent']),
                     'time_mean_seconds':np.mean(secs),'time_sd_seconds':np.std(secs,ddof=1),'feasible_percent':100*g['feasible'].mean(),
                     'mean_evaluations':np.mean(g['evaluations']),'mean_generations':np.mean(g['generations'])})
    summary=pd.DataFrame(rows);summary.to_csv(RESULTS/f'{prefix}_summary.csv',index=False,float_format='%.9g')
    return summary


def statistical_tests(raw,prefix='phase4'):
    rows=[]
    for name,g in raw.groupby('instance',sort=False):
        ga=g[g.algorithm=='GA'].set_index('seed')['fitness']
        rr=g[g.algorithm=='Random-Repaired Search'].set_index('seed')['fitness']
        paired=(ga-rr).sort_index()
        x=paired.to_numpy(dtype=float)
        nonzero=x[x!=0];npos=int(np.sum(x>0));nneg=int(np.sum(x<0));ntie=int(np.sum(x==0))
        if len(nonzero):
            w=wilcoxon(x,zero_method='wilcox',alternative='greater',method='auto')
            ranks=rankdata(abs(nonzero))
            rp=float(np.sum(ranks[nonzero>0]));rn=float(np.sum(ranks[nonzero<0]))
            rbc=(rp-rn)/(rp+rn)
            p=float(w.pvalue);wstat=float(w.statistic)
        else:p=float('nan');rbc=float('nan');wstat=float('nan')
        lo,hi=ci95(x)
        rows.append({'instance':name,'test':'Paired Wilcoxon signed-rank (GA > Random-Repaired Search)','null_hypothesis':'median paired performance difference = 0','n_paired':len(x),'n_nonzero':len(nonzero),'wins_GA':npos,'ties':ntie,'wins_random':nneg,'mean_GA_minus_random':np.mean(x),'paired_diff_ci95_low':lo,'paired_diff_ci95_high':hi,'wilcoxon_stat':wstat,'p_one_sided':p,'rank_biserial':rbc,'status':'not testable: all differences zero' if not len(nonzero) else 'tested'})
    out=pd.DataFrame(rows)
    # Adjust for the actual number of benchmark comparisons.
    out['bonferroni_num_comparisons'] = len(out)
    out['p_bonferroni_adjusted'] = np.minimum(
        out['p_one_sided'] * len(out), 1.0
    )
    out.to_csv(RESULTS/f'{prefix}_statistics.csv',index=False,float_format='%.9g')
    return out


def tuning_summary(tune,prefix='phase4'):
    rows=[]
    for (pop,rate,name),g in tune.groupby(['population_size','mutation_rate','tuning_instance']):
        low,high=ci95(g['fitness'].values)
        rows.append({'tuning_instance':name,'population_size':pop,'mutation_rate':rate,'n_runs':len(g),'mean_fitness':g.fitness.mean(),'fitness_sd':g.fitness.std(ddof=1),'mean_gap_percent':g.gap_percent.mean(),'time_mean_seconds':g.elapsed_seconds.mean(),'fitness_ci95_low':low,'fitness_ci95_high':high})
    d=pd.DataFrame(rows)
    d.to_csv(RESULTS/f'{prefix}_tuning_summary.csv',index=False,float_format='%.9g')
    pooled=d.groupby(['population_size','mutation_rate'],as_index=False).agg(mean_gap_percent=('mean_gap_percent','mean'),time_mean_seconds=('time_mean_seconds','mean'))
    pooled=pooled.sort_values(['mean_gap_percent','time_mean_seconds'])
    # Tuning result is descriptive, NOT retroactively substituted in default final test.
    selection={'selection':'lowest mean percentage gap across TWO tuning-only non-overlap instances; ties broken by mean execution time','population_size':int(pooled.iloc[0]['population_size']),'mutation_rate':float(pooled.iloc[0]['mutation_rate']),'mean_tuning_gap_percent':float(pooled.iloc[0]['mean_gap_percent']),'NOTE':'Not used in the final default-config benchmark. A separately pre-registered follow-up is needed to establish tuning gains.'}
    (RESULTS/f'{prefix}_tuning_selection.json').write_text(json.dumps(selection,indent=2),encoding='utf-8')
    return d,selection


def environment():
    cpu_name='unknown'
    try:
        for line in Path('/proc/cpuinfo').read_text().splitlines():
            if line.lower().startswith('model name'):
                cpu_name=line.partition(':')[2].strip();break
    except OSError:
        cpu_name=platform.processor() or 'not reported by platform'
    ram_total=None;memlimit=None
    try:
        for line in Path('/proc/meminfo').read_text().splitlines():
            if line.startswith('MemTotal:'):ram_total=int(line.split()[1])*1024
    except OSError:pass
    try:
        x=Path('/sys/fs/cgroup/memory.max').read_text().strip()
        if x!='max':memlimit=int(x)
    except OSError:pass
    return {'execution_environment':('Measured on an isolated Linux execution environment, NOT the student Windows computer. Re-run for Windows-specific results.' if sys.platform.startswith('linux') else 'Measured on the current machine; confirm CPU/RAM and Windows environment before final submission.'),'utc_timestamp':datetime.now(timezone.utc).isoformat(),'python_version':sys.version.split()[0],'operating_system':platform.platform(),'cpu_model':cpu_name,'cpu_logical_count':os.cpu_count(),'ram_host_total_bytes_if_available':ram_total,'container_memory_limit_bytes_if_available':memlimit,'pandas':pd.__version__,'numpy':np.__version__,'matplotlib':matplotlib.__version__,'scipy':__import__('scipy').__version__,'benchmark_original_csv_sha256':sha256(BASE),'phase3_github_alg_blob_sha':git_blob_sha(ROOT/'alg.py'),'base_ga_settings':BASE_CFG,'final_seeds':SEEDS,'tuning_seeds':TUNE_SEEDS,'final_run_count_per_instance_per_stochastic_method':30,'tuning_instance_sizes':[40,80],'tuning_population_sizes':POPULATIONS,'tuning_mutation_rates':MUTATIONS,'timings_use':'time.perf_counter wall time on this machine; rerunning changes timings','core_source_repository':'https://github.com/khaledAlzeer/task-scheduling-ga-greedy','original_git_branch':'main','reference_commit':'265f7a3','phase3_scaling_reference_commit':'5c1b2d8','expected_final_cases':26,'expected_final_records':2340,'dataset_provenance':'111 source intervals; 200-1000 synthetically extended in Phase 3','random_baseline_budget':'number of evaluated masks equals GA evaluations in the matched instance/seed; GA may stop early','relative_gap_for_maximization':'100*(exact_optimum - achieved)/exact_optimum, always >= 0'}


def verification(raw,tuning,best):
    assert len(best) == 26, f'Expected 26 cases, got {len(best)}'
    assert len(raw) == len(best) * len(SEEDS) * 3, (
        f'Expected {len(best) * len(SEEDS) * 3} final rows, got {len(raw)}'
    )
    assert len(tuning) == 2 * len(POPULATIONS) * len(MUTATIONS) * len(TUNE_SEEDS), (
        f'Unexpected tuning row count: {len(tuning)}'
    )
    for name,g in raw.groupby('instance'):
        assert len(g)==90 and len(g[g.algorithm=='GA'])==30
        assert np.all(g['fitness']<=g['exact_optimum'])
        assert np.all(g['fitness']>=0)
        assert all(g['feasible'])
        assert g[g.algorithm=='Exact Greedy']['fitness'].nunique()==1
        a=g[g.algorithm=='GA'].set_index('seed');b=g[g.algorithm=='Random-Repaired Search'].set_index('seed')
        assert (a.evaluations.sort_index().values==b.evaluations.sort_index().values).all()
    for name in best: assert best[name]['fitness']<=best[name]['exact_optimum']
    # Repeat with identical seed and check the stochastic output (NOT times).
    check=load(DATA/'Khaled_Phase3_60_average.csv')
    first=run_genetic_algorithm(check,seed=1234,**BASE_CFG)
    second=run_genetic_algorithm(check,seed=1234,**BASE_CFG)
    assert (first.chromosome,first.history,first.generations)==(second.chromosome,second.history,second.generations)
    return {'passed':True,'final_raw_rows':len(raw),'tuning_raw_rows':len(tuning),'ga_runs':len(raw[raw.algorithm=='GA']),'random_baseline_runs':len(raw[raw.algorithm=='Random-Repaired Search']),'exact_baseline_timing_repeats':len(raw[raw.algorithm=='Exact Greedy']),'all_schedules_feasible':True,'final_seed_reproducibility_check':True,'core_unchanged_from_github':True,'original_dataset_verified_SHA256':True,'all_nine_original_phase3_derived_sha256_verified':True}


def main():
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('--quick',action='store_true',help='3-run smoke test; writes quick_* outputs, NEVER overwrites 30-run results')
    args=arg.parse_args()
    prefix='quick' if args.quick else 'phase4'
    seeds=SEEDS[:3] if args.quick else SEEDS
    tune_seeds=TUNE_SEEDS[:3] if args.quick else TUNE_SEEDS
    DATA.mkdir(exist_ok=True);RESULTS.mkdir(exist_ok=True);FIGURES.mkdir(exist_ok=True)
    cases,manifest=prepare_datasets()
    raw,best=evaluate_final(cases,seeds,prefix=prefix)
    tune=tune_params(load(BASE),tune_seeds,prefix=prefix)
    summary=summarize(raw,prefix=prefix)
    stats=statistical_tests(raw,prefix=prefix)
    tsummary,selection=tuning_summary(tune,prefix=prefix)
    env=environment();env['actual_final_seeds']=seeds;env['actual_tuning_seeds']=tune_seeds;env['quick_mode']=args.quick
    (RESULTS/f'{prefix}_environment.json').write_text(json.dumps(env,indent=2),encoding='utf-8')
    if not args.quick:checks=verification(raw,tune,best)
    else:checks={'quick_mode':True,'final_rows':len(raw),'tuning_rows':len(tune),'all_feasible':bool(raw.feasible.all())}
    (RESULTS/f'{prefix}_verification.json').write_text(json.dumps(checks,indent=2),encoding='utf-8')
    print('Final evaluation summary (real measured values):')
    print(summary[['instance','algorithm','best','mean','sd','time_mean_seconds','feasible_percent']].to_string(index=False))
    print('Tuning selection (separate sizes 40, 80):',selection)
    print('VERIFIED:',checks)
    print('Output:',RESULTS)

if __name__=='__main__':main()
