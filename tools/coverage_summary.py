"""Compute statement and branch coverage separately from a coverage.xml file.

Usage:  python tools/coverage_summary.py coverage.xml [more.xml ...]

coverage.py's terminal "Cover" column combines both metrics:
    (covered statements + covered branch outcomes) / (statements + branch outcomes)
so this script reports the two percentages separately, with raw counts.
"""
import re
import sys
import xml.etree.ElementTree as ET


def summarise(path):
    root = ET.parse(path).getroot()
    rows = []
    for cls in root.iter('class'):
        stmts = hit = br_total = br_hit = 0
        missed_branches = []
        for line in cls.iter('line'):
            stmts += 1
            if int(line.get('hits')) > 0:
                hit += 1
            if line.get('branch') == 'true':
                m = re.search(r'\((\d+)/(\d+)\)', line.get('condition-coverage'))
                br_hit += int(m.group(1))
                br_total += int(m.group(2))
                if line.get('missing-branches'):
                    missed_branches.append(f"{line.get('number')}->{line.get('missing-branches')}")
        rows.append((cls.get('filename'), stmts, hit, br_total, br_hit, missed_branches))
    return rows


def pct(a, b):
    return f'{100 * a / b:6.2f}%' if b else '   n/a '


def main(paths):
    for path in paths:
        print(f'== {path}')
        print(f"{'file':<14}{'stmts':>6}{'hit':>5}{'stmt%':>9}{'br':>5}{'br hit':>7}{'branch%':>9}{'combined':>10}  missed branch outcomes")
        T = [0, 0, 0, 0]
        for name, s, h, bt, bh, missed in summarise(path):
            T = [T[0] + s, T[1] + h, T[2] + bt, T[3] + bh]
            print(f'{name:<14}{s:>6}{h:>5}{pct(h, s):>9}{bt:>5}{bh:>7}{pct(bh, bt):>9}{pct(h + bh, s + bt):>10}  {" ".join(missed)}')
        s, h, bt, bh = T
        print(f"{'TOTAL':<14}{s:>6}{h:>5}{pct(h, s):>9}{bt:>5}{bh:>7}{pct(bh, bt):>9}{pct(h + bh, s + bt):>10}")
        print()


if __name__ == '__main__':
    main(sys.argv[1:] or ['coverage.xml'])
