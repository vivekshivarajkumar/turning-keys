"""Create a separate Nudge checkout and reproduce the paper's file manifest."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
BASE = 'c29bd3106101f7a0c1148ed69f49d09dbf4017a7'


def verify(source, followup=False):
    name = 'followup' if followup else 'snapshot'
    expected = (ROOT / 'results' / (name + '.json')).read_bytes()
    actual = subprocess.check_output(
        [sys.executable, '-B', ROOT / 'tests/snapshot.py', source])
    if actual != expected:
        before, after = json.loads(expected), json.loads(actual)
        changed = [p for p in sorted(before.keys() | after.keys())
                   if before.get(p) != after.get(p)]
        raise SystemExit(f'{name} mismatch: {changed or "manifest encoding"}')
    print(f'{name}: {len(json.loads(actual))} source files match')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('nudge', type=Path, help='local Nudge Git checkout with full history')
    parser.add_argument('output', type=Path, help='new directory to create')
    parser.add_argument('--followup', action='store_true', help='also apply the follow-up changes')
    args = parser.parse_args()
    out = args.output.resolve()
    if out.exists():
        parser.error('Use a new output directory. Existing checkouts are left alone.')
    subprocess.run(['git', 'clone', '--quiet', '--no-checkout', '--no-hardlinks',
                    '--', args.nudge.resolve(), out], check=True)
    subprocess.run(['git', 'checkout', '--quiet', '--detach', BASE], cwd=out, check=True)
    for name in (['primary', 'followup'] if args.followup else ['primary']):
        subprocess.run(['git', 'apply', ROOT / 'patches' / (name + '.patch')],
                       cwd=out, check=True)
        verify(out, name == 'followup')


if __name__ == '__main__':
    main()
