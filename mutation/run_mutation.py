"""Controlled mutation experiment for the corrected Bookstore implementation.

Each mutant is a single textual change on one line. For every mutant the
script copies the *current, unmodified* project into a fresh temporary
directory, applies that one change there, runs each test suite, and throws the
copy away. The working tree is therefore never mutated and the baseline is
restored automatically after every run (the script also verifies this with a
hash check at the end).

Usage (from bookstore_project/):
    python mutation/run_mutation.py --label round1
Writes evidence/04_mutation/<label>/{results.csv, results.md, logs/*}.
"""
import argparse
import csv
import hashlib
import os
import py_compile
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TIMEOUT_S = 60

SUITES = {
    'starter': ['tests/test_starter.py'],
    'expanded': ['tests'],
}

# (id, file, line, original, mutated, operator, equivalence justification or None)
MUTANTS = [
    ('M01', 'bookstore/pricing.py', 2, 'subtotal < 0', 'subtotal <= 0', 'ROR', None),
    ('M02', 'bookstore/pricing.py', 4, 'subtotal >= 10000', 'subtotal > 10000', 'ROR', None),
    ('M03', 'bookstore/pricing.py', 4, 'premium and subtotal', 'premium or subtotal', 'LCR (Boolean)', None),
    ('M04', 'bookstore/pricing.py', 4, '10000', '1000', 'CRP', None),
    ('M05', 'bookstore/pricing.py', 5, 'return 15', 'return 10', 'CRP', None),
    ('M06', 'bookstore/pricing.py', 7, 'return 10', 'return 15', 'CRP', None),
    ('M07', 'bookstore/pricing.py', 8, 'if coupon:', 'if not coupon:', 'Boolean negation', None),
    ('M08', 'bookstore/pricing.py', 9, 'return 5', 'return 0', 'CRP', None),
    ('M09', 'bookstore/pricing.py', 14, 'subtotal < 0', 'subtotal < -1', 'CRP', None),
    ('M10', 'bookstore/pricing.py', 16, 'subtotal >= 15000', 'subtotal > 15000', 'ROR', None),
    ('M11', 'bookstore/pricing.py', 18, 'if premium:', 'if not premium:', 'Boolean negation', None),
    ('M12', 'bookstore/pricing.py', 19, 'return 500', 'return 1000', 'CRP', None),
    ('M13', 'bookstore/pricing.py', 21, 'return 1500', 'return 1000', 'CRP', None),
    ('M14', 'bookstore/pricing.py', 26, '// 100', '/ 100', 'AOR', None),
    ('M15', 'bookstore/pricing.py', 26, '// 100', '// 100.0', 'CRP (int -> float literal)', None),
    ('M16', 'bookstore/pricing.py', 27, 'subtotal - discount', 'subtotal + discount', 'AOR', None),
    ('M17', 'bookstore/pricing.py', 27, '+ shipping_fee', '- shipping_fee', 'AOR', None),
    ('M18', 'bookstore/orders.py', 8, 'premium=False', 'premium=True', 'CRP (default)', None),
    ('M19', 'bookstore/orders.py', 9, 'coupon=False', 'coupon=True', 'CRP (default)', None),
    ('M20', 'bookstore/orders.py', 9, 'express=False', 'express=True', 'CRP (default)', None),
    ('M21', 'bookstore/orders.py', 10, 'order_id in self.orders', 'order_id not in self.orders', 'ROR (membership)', None),
    ('M22', 'bookstore/orders.py', 12, 'quantity <= 0', 'quantity < 0', 'ROR', None),
    ('M23', 'bookstore/orders.py', 12, 'unit_price <= 0', 'unit_price < 0', 'ROR', None),
    ('M24', 'bookstore/orders.py', 12, 'self.stock or quantity', 'self.stock and quantity', 'LCR (Boolean)', None),
    ('M25', 'bookstore/orders.py', 14, 'quantity > self.stock', 'quantity >= self.stock', 'ROR', None),
    ('M26', 'bookstore/orders.py', 17, '-= quantity', '+= quantity', 'AOR', None),
    ('M27', 'bookstore/orders.py', 24, "!= 'PLACED'", "== 'PLACED'", 'ROR', None),
    ('M28', 'bookstore/orders.py', 26, "'SHIPPED'", "'PLACED'", 'CRP', None),
    ('M29', 'bookstore/orders.py', 30, "!= 'PLACED'", "!= 'SHIPPED'", 'CRP', None),
    ('M30', 'bookstore/orders.py', 32, "+= order['quantity']", "-= order['quantity']", 'AOR', None),
    ('M31', 'bookstore/orders.py', 33, "'CANCELLED'", "'PLACED'", 'CRP', None),
    ('M32', 'bookstore/orders.py', 12, 'quantity <= 0', 'quantity < 1', 'ROR+CRP (boundary rewrite)',
     'quantity is an integer by assumption in the brief; for every integer q, q <= 0 <=> q < 1'),
    ('M33', 'bookstore/pricing.py', 4, 'subtotal >= 10000', 'subtotal > 9999', 'ROR+CRP (boundary rewrite)',
     'subtotal is integer cents by assumption in the brief; for every integer s, s >= 10000 <=> s > 9999'),
]


def tree_hash():
    h = hashlib.sha256()
    for p in sorted((ROOT / 'bookstore').glob('*.py')):
        h.update(p.name.encode() + p.read_bytes())
    return h.hexdigest()


def make_copy():
    tmp = Path(tempfile.mkdtemp(prefix='mut_'))
    shutil.copytree(ROOT / 'bookstore', tmp / 'bookstore')
    shutil.copytree(ROOT / 'tests', tmp / 'tests',
                    ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copy(ROOT / 'pytest.ini', tmp / 'pytest.ini')
    return tmp


def apply_mutant(tmp, file, line, original, mutated):
    path = tmp / file
    lines = path.read_text().splitlines(keepends=True)
    target = lines[line - 1]
    if target.count(original) != 1:
        raise SystemExit(f'{file}:{line}: expected exactly one {original!r} in {target!r}')
    lines[line - 1] = target.replace(original, mutated)
    path.write_text(''.join(lines))
    return target.strip(), lines[line - 1].strip()


def run_suite(tmp, suite, log_path):
    junit = tmp / 'junit.xml'
    cmd = [sys.executable, '-m', 'pytest', '-q', '-p', 'no:cacheprovider',
           f'--junitxml={junit}', *SUITES[suite]]
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    try:
        proc = subprocess.run(cmd, cwd=tmp, capture_output=True, text=True,
                              timeout=TIMEOUT_S, env=env)
    except subprocess.TimeoutExpired:
        log_path.write_text('TIMEOUT\n')
        return 'timeout', []
    log_path.write_text(proc.stdout + proc.stderr)
    failed = []
    if junit.exists():
        for case in ET.parse(junit).getroot().iter('testcase'):
            if case.find('failure') is not None or case.find('error') is not None:
                failed.append(f"{case.get('classname').split('.')[-1]}::{case.get('name')}")
    if proc.returncode == 0:
        return 'survived', []
    if proc.returncode == 1 and failed:
        return 'killed', failed
    return 'killed (collection/error)', failed or [f'pytest exit code {proc.returncode}']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--label', required=True)
    args = ap.parse_args()
    out = ROOT / 'evidence' / '04_mutation' / args.label
    (out / 'logs').mkdir(parents=True, exist_ok=True)
    before = tree_hash()

    # Baseline: unmodified copy must pass every suite.
    tmp = make_copy()
    for suite in SUITES:
        status, failed = run_suite(tmp, suite, out / 'logs' / f'baseline_{suite}.txt')
        print(f'baseline {suite}: {"PASS" if status == "survived" else "FAIL " + str(failed)}')
        if status != 'survived':
            raise SystemExit('baseline does not pass; fix it before running mutants')
    shutil.rmtree(tmp)

    rows = []
    for mid, file, line, original, mutated, op, eq_reason in MUTANTS:
        tmp = make_copy()
        orig_line, mut_line = apply_mutant(tmp, file, line, original, mutated)
        row = {'id': mid, 'file': file, 'line': line, 'operator': op,
               'original': orig_line, 'mutated': mut_line}
        try:
            py_compile.compile(str(tmp / file), doraise=True)
            valid = True
        except py_compile.PyCompileError:
            valid = False
        for suite in SUITES:
            if not valid:
                status, failed = 'invalid', []
            else:
                status, failed = run_suite(tmp, suite, out / 'logs' / f'{mid}_{suite}.txt')
            if status == 'survived' and eq_reason:
                status = 'equivalent'
            row[f'{suite}_outcome'] = status
            row[f'{suite}_killing_tests'] = len(failed)
            row[f'{suite}_killers'] = ' | '.join(failed)
        row['equivalence_justification'] = eq_reason or ''
        rows.append(row)
        shutil.rmtree(tmp)
        print(f"{mid} {file}:{line} {original!r} -> {mutated!r}: "
              f"starter={row['starter_outcome']} expanded={row['expanded_outcome']} "
              f"({row['expanded_killing_tests']} killing tests)")

    with open(out / 'results.csv', 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    md = [f'# Mutation results: {args.label}', '',
          '| ID | File:line | Original | Mutated | Operator | Starter | Expanded | # killing tests (expanded) |',
          '|---|---|---|---|---|---|---|---|']
    for r in rows:
        md.append(f"| {r['id']} | {Path(r['file']).name}:{r['line']} | `{r['original']}` | `{r['mutated']}` | "
                  f"{r['operator']} | {r['starter_outcome']} | {r['expanded_outcome']} | {r['expanded_killing_tests']} |")
    md += ['', '## Scores', '']
    for suite in SUITES:
        outcomes = [r[f'{suite}_outcome'] for r in rows]
        killed = sum(o.startswith('killed') for o in outcomes)
        survived = outcomes.count('survived')
        eq, inv, to = outcomes.count('equivalent'), outcomes.count('invalid'), outcomes.count('timeout')
        score = 100 * killed / (killed + survived) if killed + survived else 0
        line = (f'- **{suite}**: killed {killed}, survived (non-equivalent) {survived}, '
                f'equivalent {eq}, invalid {inv}, timeout {to} -> '
                f'mutation score = {killed}/({killed}+{survived}) = {score:.2f}%')
        md.append(line)
        print(line.replace('**', ''))
    md += ['', '## Killing tests per mutant', '']
    for r in rows:
        md.append(f"### {r['id']}")
        for suite in SUITES:
            killers = r[f'{suite}_killers'] or '(none)'
            md.append(f'- {suite}: {killers}')
        if r['equivalence_justification']:
            md.append(f"- equivalence justification: {r['equivalence_justification']}")
        md.append('')
    (out / 'results.md').write_text('\n'.join(md))

    after = tree_hash()
    status = 'unchanged' if before == after else 'CHANGED!'
    print(f'working-tree bookstore/ hash before/after: {status}')
    if before != after:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
