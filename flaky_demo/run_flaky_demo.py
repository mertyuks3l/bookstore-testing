"""Run the order-dependence demo 10 times before and 10 times after the repair.

Each trial shuffles the test order with a recorded seed (1..N), which models
what a randomising plugin or parallel runner does, but keeps every trial
reproducible. Usage (from bookstore_project/):

    python flaky_demo/run_flaky_demo.py [--runs 10]
"""
import argparse
import random
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TESTS = ['test_place_reserves_stock', 'test_new_shop_is_empty', 'test_unknown_order_raises']
FILES = {'before': 'flaky_demo/unstable_before.py', 'after': 'flaky_demo/test_repaired_after.py'}


def trial(file, seed):
    order = TESTS[:]
    random.Random(seed).shuffle(order)
    ids = [f'{file}::{t}' for t in order]
    proc = subprocess.run([sys.executable, '-m', 'pytest', '-v', '-p', 'no:cacheprovider',
                           '-p', 'no:randomly', *ids],
                          cwd=ROOT, capture_output=True, text=True)
    executed = re.findall(r'::(test_\w+) (PASSED|FAILED)', proc.stdout)
    return order, executed, proc.returncode == 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--runs', type=int, default=10)
    n = ap.parse_args().runs
    for phase, file in FILES.items():
        passes = 0
        print(f'== {phase}: {file}')
        for seed in range(1, n + 1):
            order, executed, ok = trial(file, seed)
            passes += ok
            detail = ', '.join(f'{t}={r}' for t, r in executed)
            print(f'run {seed:2d} seed={seed:<3d} {"PASS" if ok else "FAIL"}  order: {detail}')
        print(f'{phase}: {passes}/{n} runs passed, {n - passes}/{n} failed\n')


if __name__ == '__main__':
    main()
