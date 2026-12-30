"""Replay selected checks without overwriting the original transcripts."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from restore import ROOT, verify


def compare(name, data):
    expected = (ROOT / 'results' / name).read_bytes()
    if name.endswith('.json'):
        matches = json.loads(data) == json.loads(expected)
    else:
        matches = data.splitlines() == expected.splitlines()
    if not matches:
        raise SystemExit(f'{name}: output differs from the recorded result')
    print(f'{name}: matched')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--proofs', action='store_true', help='run ProVerif and CryptoVerif')
    p.add_argument('--source', type=Path, help='restored Nudge checkout for Z3')
    p.add_argument('--followup', action='store_true', help='check the later Z3 snapshot')
    p.add_argument('--native', type=Path, metavar='DART_SDK',
                   help='also run the primary Dart and Node fixtures')
    args = p.parse_args()
    if not __debug__:
        p.error('Run without Python optimization')
    if args.followup and (not args.source or args.native):
        p.error('--followup needs --source and applies only to Z3')
    if args.native and not args.source:
        p.error('--native requires --source')
    for line in (ROOT / 'SHA256SUMS').read_text().splitlines():
        digest, name = line.split('  ', 1)
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest:
            raise SystemExit(f'{name}: checksum mismatch')
    print('Published checksums matched')
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        for folder in ('tests', 'formal'):
            shutil.copytree(ROOT / folder, work / folder)

        def run(name, *params):
            return subprocess.check_output([sys.executable, '-B', 'tests/' + name,
                                            *params], cwd=work)

        compare('state-space.json', run('state_space.py'))
        compare('session-states.json', run('session_states.py'))
        if args.proofs:
            compare('summary.txt', run('prove.py'))
            compare('witnesses.txt', run('witness.py'))
            print('43 ProVerif queries, 34 CryptoVerif queries, 15 reachability checks')
        if args.source:
            source = args.source.resolve()
            verify(source, args.followup)
            compare('followup-source.json' if args.followup else 'source.json',
                    run('prove_source.py', source))
            print('76 Z3 obligations')
            if args.native:
                sdk = args.native.resolve()
                compare('recovery.json', run('run.py', source / 'app', sdk))
                compare('history.json', run('run.py', source / 'app', sdk, 'group'))
                compare('crash.jsonl', subprocess.check_output(
                    ['node', '--disable-warning=ExperimentalWarning',
                     'tests/crash.mjs', source / 'server'], cwd=work))
                print('30-day recovery, 873 ownership schedules, 4 SQLite restarts')


if __name__ == '__main__':
    main()
