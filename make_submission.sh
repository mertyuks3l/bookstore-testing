#!/usr/bin/env sh
# Build the single submission ZIP (run from bookstore_project/).
# Excludes virtual environments, caches, coverage data files and the .git folder.
set -e
git log --oneline --decorate > evidence/git_log.txt
OUT="../Bookstore_Submission.zip"
rm -f "$OUT"
cd ..
zip -r -q "$(basename "$OUT")" bookstore_project \
  -x 'bookstore_project/.venv/*' 'bookstore_project/.git/*' '*/__pycache__/*' \
     'bookstore_project/.pytest_cache/*' 'bookstore_project/.coverage' 'bookstore_project/coverage.xml' \
     'bookstore_project/htmlcov/*' '*.env' 'bookstore_project/report/~$*'
echo "wrote $(pwd)/$(basename "$OUT")"
