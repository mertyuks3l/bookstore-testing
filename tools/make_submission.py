"""Build the single submission ZIP: python tools/make_submission.py

Writes ../Bookstore_Submission.zip next to bookstore_project/. Excludes virtual
environments, caches, coverage data files, editor lock files and .git (the Git
history is summarised in evidence/git_log.txt and available in the repository).
"""
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT.parent / 'Bookstore_Submission.zip'
EXCLUDE_DIRS = {'.venv', 'venv', '.git', '__pycache__', '.pytest_cache', 'htmlcov'}
EXCLUDE_FILES = {'.coverage', '.env'}
EXCLUDE_TOP = {'coverage.xml'}   # scratch output of the last local run (evidence/ keeps its own copies)

log = subprocess.run(['git', 'log', '--format=%h %ad %s%d', '--date=short'], cwd=ROOT,
                     capture_output=True, text=True).stdout
(ROOT / 'evidence' / 'git_log.txt').write_text(log)

with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as zf:
    for p in sorted(ROOT.rglob('*')):
        rel = p.relative_to(ROOT)
        if p.is_dir() or EXCLUDE_DIRS & set(rel.parts) or p.name in EXCLUDE_FILES or str(rel) in EXCLUDE_TOP \
                or p.name.startswith(('~$', '.~lock')):
            continue
        zf.write(p, Path('bookstore_project') / rel)
print(f'wrote {OUT} ({len(zipfile.ZipFile(OUT).namelist())} files)')
