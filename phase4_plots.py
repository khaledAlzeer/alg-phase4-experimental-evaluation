"""Regenerate Phase 4 figures from REAL recorded run-level and tuning CSV data."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

ROOT=Path(__file__).resolve().parent
RES=ROOT/'results';FIG=ROOT/'figures';FIG.mkdir(exist_ok=True)
COLORS={'GA':'#147D90','Random-Repaired Search':'#D08B45','Exact Greedy':'#34445C'}
def sort_instance(name):
    parts=str(name).split('-',1)
    if len(parts)!=2 or not parts[0].isdigit():return (9999,9,str(name))
    return (int(parts[0]), {'best':0,'average':1,'worst':2,'extended':3,'original-PTSP':4}.get(parts[1],8),str(name))

def stylize(ax,grid=True):
    ax.spines[['top','right']].set_visible(False)
    if grid:ax.grid(axis='y',alpha=.19,zorder=0)
    ax.set_axisbelow(True)

def save(fig,name):
    fig.savefig(FIG/name,dpi=180,bbox_inches='tight',facecolor='white');plt.close(fig)

def mean_history(history,name,max_gen=100):
    hist=history[history.instance==name];x=np.arange(max_gen+1)
    rows=[]
    for _,g in hist.groupby('seed'):
        series=g.sort_values('generation')['best_so_far'].to_numpy()
        rows.append(np.r_[series,np.repeat(series[-1],max_gen+1-len(series))])
    return x,np.asarray(rows)

def main():
    raw=pd.read_csv(RES/'phase4_run_level.csv')
    summary=pd.read_csv(RES/'phase4_summary.csv')
    LABELS=sorted(summary.instance.unique(),key=sort_instance)
    assert len(LABELS)==26, 'Run the expanded Phase 4 experiments before generating new plots.'
    history=pd.read_csv(RES/'phase4_convergence_history.csv')
    tune=pd.read_csv(RES/'phase4_tuning_summary.csv')
    best=json.loads((RES/'phase4_best_solutions.json').read_text())

    # 01 | mean convergence with run variability; early-stop trajectories padded flat.
    fig,ax=plt.subplots(figsize=(9.5,5.4))
    for name,col in [('111-average','#C27D31'),('400-average','#147D90'),('1000-average','#3D5271'),('1000-best','#A65B7B')]:
        x,m=mean_history(history,name)
        ax.plot(x,m.mean(axis=0),label=f'{name} (opt={int(raw[raw.instance==name].exact_optimum.iloc[0])})',lw=2.1,color=col)
        ax.fill_between(x,np.percentile(m,2.5,axis=0),np.percentile(m,97.5,axis=0),alpha=.10,color=col)
    ax.set(title='Fig. 1 | GA best-so-far convergence across 30 independent seeds',xlabel='Generation (early-stopped runs padded flat)',ylabel='Selected task count (maximize)')
    stylize(ax);ax.legend(loc='lower right');save(fig,'fig01_convergence.png')

    # 02 | objectives for ALL 26 cases.
    fig,ax=plt.subplots(figsize=(max(14,0.78*len(LABELS)),6.5));x=np.arange(len(LABELS));w=.26
    for offset,algo in zip([-w,0,w],['GA','Random-Repaired Search','Exact Greedy']):
        y=[summary[(summary.instance==case)&(summary.algorithm==algo)]['mean'].iloc[0] for case in LABELS]
        ax.bar(x+offset,y,w,label=algo,color=COLORS[algo],zorder=3)
    ax.set_xticks(x);ax.set_xticklabels(LABELS,rotation=35,ha='right')
    ax.set(title='Fig. 2 | Mean selected tasks across 30 runs per instance',ylabel='Mean feasible task count (higher is better)')
    stylize(ax);ax.legend(ncol=3,loc='upper left');save(fig,'fig02_objective_comparison.png')

    # 03 | microsecond vs ms; log scale helps show all three (some exact times tiny).
    fig,ax=plt.subplots(figsize=(max(14,0.78*len(LABELS)),6.2))
    for algo in ['GA','Random-Repaired Search','Exact Greedy']:
        y=[summary[(summary.instance==case)&(summary.algorithm==algo)]['time_mean_seconds'].iloc[0] for case in LABELS]
        ax.plot(x,np.maximum(np.array(y)*1e3,1e-6),marker='o',label=algo,color=COLORS[algo],lw=2)
    ax.set_yscale('log');ax.set_xticks(x);ax.set_xticklabels(LABELS,rotation=35,ha='right')
    ax.set(title='Fig. 3 | Measured execution time, mean of 30 runs',ylabel='Mean wall time (milliseconds, log scale)')
    stylize(ax);ax.legend(loc='upper left');save(fig,'fig03_execution_time.png')

    # 04 | per-run objectives scaled to fraction of optimum for all hardish cases.
    cases=['60-average','111-average','200-average','400-average','800-average','1000-average']
    fig,ax=plt.subplots(figsize=(11.5,5.5))
    positions=[];values=[];colors=[]
    for k,case in enumerate(cases):
        for shift,algo in [(-.18,'GA'),(.18,'Random-Repaired Search')]:
            g=raw[(raw.instance==case)&(raw.algorithm==algo)]
            values.append(100*g.fitness.to_numpy()/g.exact_optimum.to_numpy());positions.append(k+shift);colors.append(COLORS[algo])
    bp=ax.boxplot(values,positions=positions,widths=.30,patch_artist=True,manage_ticks=False,showfliers=True)
    for patch,col in zip(bp['boxes'],colors):patch.set_facecolor(col);patch.set_alpha(.7)
    ax.set_xticks(range(len(cases)));ax.set_xticklabels(cases,rotation=25,ha='right')
    ax.set(title='Fig. 4 | Run-to-run fitness distribution (30 seeds)',ylabel='Percent of exact optimum (100% = optimal)',ylim=(45,106))
    ax.axhline(100,color='gray',lw=1.2,ls='--');stylize(ax)
    ax.plot([],[],color=COLORS['GA'],lw=7,label='GA');ax.plot([],[],color=COLORS['Random-Repaired Search'],lw=7,label='Random-Repaired Search')
    ax.legend(loc='lower left');save(fig,'fig04_fitness_boxplot.png')

    # 05 | synthetic 1000-extended best GA schedule, benchmark time units.
    sol=best['1000-extended'];chosen=sol['selected_jobs']
    fig,ax=plt.subplots(figsize=(9.5,max(4.5,.38*len(chosen)+1.6)))
    for i,j in enumerate(chosen):
        ax.barh(i,j['finish']-j['start'],left=j['start'],height=.66,color=COLORS['GA'])
        ax.text(j['start'],i,j['task_id'],va='center',ha='left',fontsize=9,color='white',fontweight='bold')
    ax.set_yticks(range(len(chosen)));ax.set_yticklabels([j['task_id'] for j in chosen]);ax.invert_yaxis()
    ax.set(title=f'Fig. 5 | Best GA schedule for 1000-extended (seed {sol["seed"]}): {sol["fitness"]}/{sol["exact_optimum"]} tasks',xlabel='Time (benchmark numeric units; not wall-clock time)')
    stylize(ax);save(fig,'fig05_best_schedule.png')

    # 06 | 3 x 3 sensitivity matrix on tuning-only 80-job no-overlap case.
    x80=tune[tune.tuning_instance=='tuning-80-nonoverlap']
    pivot=x80.pivot(index='population_size',columns='mutation_rate',values='mean_gap_percent').sort_index().sort_index(axis=1)
    fig,ax=plt.subplots(figsize=(7.7,5.3));im=ax.imshow(pivot.to_numpy(),cmap='YlOrRd',vmin=0,vmax=max(1,pivot.to_numpy().max()))
    for i in range(len(pivot.index)):
        for j in range(len(pivot.columns)):
            value=pivot.iloc[i,j]
            ax.text(j,i,f'{value:.2f}%',ha='center',va='center',fontweight='bold',color='black' if value<8 else 'white')
    ax.set_xticks(range(len(pivot.columns)),[str(x) for x in pivot.columns])
    ax.set_yticks(range(len(pivot.index)),[str(x) for x in pivot.index])
    ax.set(title='Fig. 6 | Tuning-only: mean gap by population and mutation (80 tasks)',xlabel='Mutation rate (per-bit)',ylabel='Population size')
    fig.colorbar(im,ax=ax,label='Mean relative gap (%, lower is better)');save(fig,'fig06_parameter_heatmap.png')

    # 07 | mutation x quality for 3 pop sizes, 80-task tuning.
    fig,ax=plt.subplots(figsize=(8.8,5.1))
    for pop,col in [(20,'#C27D31'),(30,'#147D90'),(60,'#3D5271')]:
        dd=x80[x80.population_size==pop].sort_values('mutation_rate')
        ax.plot(dd.mutation_rate,dd.mean_gap_percent,marker='o',lw=2.2,label=f'Population {pop}',color=col)
    ax.set(title='Fig. 7 | Mutation sensitivity on held-out 80-task tuning set',xlabel='Mutation rate',ylabel='Mean relative gap (%, lower is better)')
    stylize(ax);ax.legend();save(fig,'fig07_mutation_sensitivity.png')

    # 08 | main GA gap by task count and difficulty profile (fixed settings).
    fig,ax=plt.subplots(figsize=(8.8,5.2))
    for label,col in [('best','#3D5271'),('average','#147D90'),('worst','#C27D31')]:
        yy=[summary[(summary.instance==f'{n}-{label}')&(summary.algorithm=='GA')]['mean_gap_percent'].iloc[0] for n in [25,60,111,200,400,800,1000]]
        ax.plot([25,60,111,200,400,800,1000],yy,marker='o',lw=2.2,label=f'{label.title()} overlap profile',color=col)
    ax.set(title='Fig. 8 | GA relative optimality gap by size and overlap profile',xlabel='Number of input tasks',ylabel='Mean gap from exact optimum (%, lower is better)')
    ax.xaxis.set_major_locator(MaxNLocator(integer=True));stylize(ax);ax.legend();save(fig,'fig08_gap_by_size.png')
    print('Generated 8 plots from REAL saved CSV data:')
    for p in sorted(FIG.glob('fig*.png')):print(p.name,p.stat().st_size,'bytes')

if __name__=='__main__':main()
