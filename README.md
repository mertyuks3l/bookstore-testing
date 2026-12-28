# Online Bookstore testing project

Test-engineering project for the Online Bookstore application (pricing,
inventory and order lifecycle). The authoritative requirements are in the
project brief; the supplied implementation was treated as a system under test,
not as the specification. The full write-up is `report/Bookstore_Test_Report.docx`.

## Running the tests (Python 3.12)

Run every command from this directory (the one containing `requirements.txt`).

    python -m venv .venv && source .venv/bin/activate     # optional
    python -m pip install -r requirements.txt
    python -m pytest -v
    python -m pytest --cov=bookstore --cov-branch --cov-report=term-missing --cov-report=xml

Statement and branch coverage computed separately from `coverage.xml`:

    python tools/coverage_summary.py coverage.xml

Traceability matrix (test -> requirement IDs) exported from the `req` markers:

    python -m pytest --trace-matrix=traceability.csv -q

## Mutation experiment

    python mutation/run_mutation.py --label myrun

Each of the 33 single-change mutants is applied to a throw-away copy of the
project, so the working tree is never mutated; the script checks this with a
hash before and after. It runs the starter suite and the expanded suite against
every mutant and writes `evidence/04_mutation/myrun/results.{csv,md}` plus one
log per mutant and suite.

## Flaky-test demonstration

    python flaky_demo/run_flaky_demo.py

Runs the intentionally order-dependent `flaky_demo/unstable_before.py` and the
repaired `flaky_demo/test_repaired_after.py` ten times each in shuffled orders.
`flaky_demo/` is excluded from the normal suite by `testpaths = tests` in
`pytest.ini`, and the unstable file is not named `test_*.py`.

## Layout

| Path | Contents |
|---|---|
| `bookstore/` | application (corrected; original is the `baseline` git tag) |
| `tests/test_starter.py` | supplied tests, unchanged |
| `tests/test_pricing.py`, `tests/test_orders.py` | expanded suite, each test marked with requirement IDs |
| `tests/conftest.py` | fresh-object fixtures and the `--trace-matrix` option |
| `tools/coverage_summary.py` | separate statement / branch coverage from `coverage.xml` |
| `mutation/run_mutation.py` | mutant definitions and experiment runner |
| `flaky_demo/` | flaky-test investigation |
| `evidence/` | recorded outputs of every experiment, numbered by phase |
| `report/` | report, logo and the script that builds it from `evidence/` (contents page numbers are computed with ONLYOFFICE if installed) |
| `tools/make_submission.py` | builds the submission ZIP (excludes venvs, caches, .git) |

## Git history

`git log --oneline` shows the baseline commit (tag `baseline`), the test-suite
commit, one commit per defect fix (D1, D2, D3), and the later tooling and
evidence commits. `git diff baseline -- bookstore` shows every code correction.
