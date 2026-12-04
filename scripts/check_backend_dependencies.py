"""Offline launch preflight: verify every exact runtime pin in this interpreter.

Uses only the standard library, so it also works in a newly created environment.
It neither imports the application nor reads credentials or installs packages.
"""
import argparse
from importlib import metadata
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
PIN = re.compile(r'([A-Za-z0-9_.-]+)(?:\[[A-Za-z0-9_,.-]+\])?==([A-Za-z0-9_.+!-]+)')


def check(requirements, version=metadata.version):
    mismatches, count = [], 0
    for number, raw in enumerate(requirements.splitlines(), 1):
        line = raw.partition('#')[0].strip()
        if not line:
            continue
        match = PIN.fullmatch(line)
        if not match:
            # Never silently skip an unrecognised constraint or nested file.
            mismatches.append({'line': number, 'reason': 'unsupported_requirement'})
            continue
        name, expected = match.groups()
        count += 1
        try:
            actual = version(name)
        except metadata.PackageNotFoundError:
            actual = None
        if actual != expected:
            mismatches.append({'name': name, 'expected': expected, 'installed': actual})
    if not count:
        mismatches.append({'reason': 'empty_requirements'})
    return {'checked': count, 'ready': not mismatches, 'mismatches': mismatches}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--requirements', type=Path, default=ROOT / 'requirements.txt')
    args = parser.parse_args()
    result = check(args.requirements.read_text(encoding='utf-8-sig'))
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result['ready'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
