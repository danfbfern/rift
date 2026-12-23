"""Summarize saved resize and transfer logs without saving window identifiers."""
import json
import math
from collections import defaultdict
from pathlib import Path
import statistics
import sys


def summarize(path):
    groups = defaultdict(list)
    for line in Path(path).read_text().splitlines():
        if not line.startswith('{'):
            continue
        row = json.loads(line)
        if 'op' in row:
            key = (row['mode'], row['count'], row['op'])
        else:
            key = (row['manager'], row['width'], 'transfer')
        groups[key].append(row)
    for key, rows in groups.items():
        times = sorted(t for r in rows if (t := r.get('ms', r.get('last_change_ms'))) is not None)
        print(*key, 'samples', len(rows), 'changed', len(times),
              'median', round(statistics.median(times), 2) if times else '-',
              'p95', times[math.ceil(.95*len(times))-1] if times else '-',
              'transient', sum(r['overlap'] for r in rows),
              'final', sum(r['final_overlap'] for r in rows),
              'focus losses', sum(not r['focus'] for r in rows),
              'failed resets', sum(not r.get('restored', True) for r in rows) if key[-1]=='balance' else '-')


if __name__ == '__main__':
    for path in sys.argv[1:]:
        print(path)
        summarize(path)
