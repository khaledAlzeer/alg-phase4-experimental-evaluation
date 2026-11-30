"""Bundle the reviewed standalone Phase 4 folder; refresh SHA-256 manifest.

Run after generating both PDFs: python phase4_package.py
Output is written next to ALG_Phase4_Project, never inside the project tree.
"""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib
import json

ROOT=Path(__file__).resolve().parent
DEST=ROOT.parent/'ALG_Phase4_Expanded_26Cases_Final_Submission.zip'
SKIP={'.venv','venv','.git','__pycache__','.pytest_cache','.DS_Store'}

def is_included(path):
    rel=path.relative_to(ROOT)
    if rel.as_posix() == 'apply_phase4_scaling_updates.py':
        return False
    if rel.parts[0] == 'results' and rel.name.startswith('quick_'):
        return False
    return path.is_file() and not any(p in SKIP for p in rel.parts) and path.suffix not in {'.pyc','.pyo'}

def main():
    required=['alg.py','data_io.py','phase4_experiments.py','phase4_plots.py','phase4_dashboard.py',
              'phase4_report.py','phase4_file_guide.py','phase4_dashboard_guide.py','phase4_audit.py',
              'Phase4_Experimental_Evaluation_Report.pdf','Phase4_Project_File_Guide.pdf','Phase4_Dashboard_Complete_Guide.pdf',
              'results/phase4_run_level.csv','results/phase4_tuning_runs.csv',
              'results/phase4_windows_hardware.txt','screenshots/01_unit_tests_windows.png']
    for s in required:
        if not (ROOT/s).exists():raise SystemExit(f'Missing required artifact: {s}')
    csv_stamp=(ROOT/'results/phase4_run_level.csv').stat().st_mtime_ns
    for doc_name in ('Phase4_Experimental_Evaluation_Report.pdf',
                     'Phase4_Project_File_Guide.pdf', 'Phase4_Dashboard_Complete_Guide.pdf'):
        if (ROOT/doc_name).stat().st_mtime_ns < csv_stamp:
            raise SystemExit(f'Stale report {doc_name}: rebuild all PDFs after expanded experiments.')
    files=sorted((p for p in ROOT.rglob('*') if is_included(p)),key=lambda p:str(p))
    hashes={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in files if p.name!='ARCHIVE_MANIFEST.json'}
    env=json.loads((ROOT/'results/phase4_environment.json').read_text())
    ver=json.loads((ROOT/'results/phase4_verification.json').read_text())
    audit=json.loads((ROOT/'results/phase4_independent_audit.json').read_text())
    if not (ver.get('passed') and audit.get('overall_passed') and ver.get('final_raw_rows') == 2340):
        raise SystemExit('Measured data or independent audit failed verification.')
    manifest={
        'bundle':'ALG Phase 4 — measured Windows experimental evaluation',
        'execution_os':env.get('operating_system'),
        'execution_python_version':env.get('python_version'),
        'source_repository':env.get('core_source_repository'),
        'source_git_blob_sha':env.get('phase3_github_alg_blob_sha'),
        'measured_final_observations':ver['final_raw_rows'],
        'tuning_observations':ver['tuning_raw_rows'],
        'all_feasible':ver['all_schedules_feasible'],
        'data_audit_passed':True,
        'genuine_captured_test_screenshot_included':True,
        'outstanding_submissions':['Verify individual team member contributions','Add desktop experiment/figure and updated dashboard screenshots'],
        'checksums_sha256_by_relative_path':hashes,
        'manifest_hash_exclusion_reason':'ARCHIVE_MANIFEST.json cannot reliably list its own SHA-256 digest because that would be self-referential.',
    }
    (ROOT/'ARCHIVE_MANIFEST.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False),encoding='utf-8')
    files=sorted((p for p in ROOT.rglob('*') if is_included(p)),key=lambda p:str(p))
    with ZipFile(DEST,'w',ZIP_DEFLATED) as z:
        for p in files:z.write(p,arcname=(ROOT.name+'/'+p.relative_to(ROOT).as_posix()))
    with ZipFile(DEST) as z:
        assert len(z.namelist())==len(files)
        assert z.testzip() is None
        for rel,expected_sha in hashes.items():
            assert hashlib.sha256(z.read(ROOT.name+'/'+rel)).hexdigest()==expected_sha,rel
    print(f'PACKAGED {len(files)} files, verified SHA-256 digests, {DEST}')

if __name__=='__main__':main()
