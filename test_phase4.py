"""Additional Phase 4 validation, independent from the 12 original Phase 3 tests."""
import unittest
from pathlib import Path
import pandas as pd
from alg import Task, is_feasible, exact_greedy
from phase4_experiments import BASE, DATA, RESULTS, sha256, git_blob_sha, PHASE3_BLOB_SHA, SOURCE_SHA256, phase3_profiles, load, random_repaired_search

class Phase4Tests(unittest.TestCase):
    def test_unmodified_github_algorithm(self):
        self.assertEqual(git_blob_sha(Path(__file__).parent/'alg.py'),PHASE3_BLOB_SHA)

    def test_original_111_csv_matches_sha256(self):
        self.assertEqual(sha256(BASE),SOURCE_SHA256)

    def test_dat_and_csv_same_intervals(self):
        dat=load(DATA/'Data_10_51_111_66.dat');csv=load(BASE)
        self.assertEqual(dat,csv)

    def test_profile_exact_optima(self):
        base=load(BASE)
        wanted={25:(25,11,1),60:(60,28,1),111:(111,52,1)}
        for n,vals in wanted.items():
            p=phase3_profiles(base,n)
            self.assertEqual(tuple(len(exact_greedy(p[key])) for key in ('best','average','worst')),vals)

    def test_baseline_feasible_and_reproducible(self):
        jobs=[Task('A',1,3),Task('B',2,5),Task('C',3,4),Task('D',4,7),Task('E',5,6),Task('F',6,8)]
        a=random_repaired_search(jobs,seed=9,evaluation_budget=100)
        b=random_repaired_search(jobs,seed=9,evaluation_budget=100)
        self.assertEqual((a['fitness'],a['bits']),(b['fitness'],b['bits']))
        self.assertTrue(is_feasible(a['bits'],jobs))

    def test_measured_final_results_consistency(self):
        f=RESULTS/'phase4_run_level.csv'
        if not f.exists():self.skipTest('Run phase4_experiments.py first.')
        df=pd.read_csv(f)
        self.assertEqual(len(df),900)
        self.assertTrue(df['feasible'].all())
        self.assertTrue((df.fitness<=df.exact_optimum).all())
        self.assertTrue((df.gap==df.exact_optimum-df.fitness).all())
        self.assertEqual(df.groupby(['instance','algorithm']).size().nunique(),1)
        self.assertEqual(int(df.groupby(['instance','algorithm']).size().iloc[0]),30)

    def test_tuning_run_count(self):
        f=RESULTS/'phase4_tuning_runs.csv'
        if not f.exists():self.skipTest('Run phase4_experiments.py first.')
        df=pd.read_csv(f)
        self.assertEqual(len(df),540)
        self.assertTrue(df.feasible.all())
        self.assertEqual(len(df.groupby(['tuning_instance','population_size','mutation_rate'])),18)

if __name__=='__main__':unittest.main()
