"""Inspect action execution for TC-80153350. Dry run by default.

Usage: python scripts/check_tal_actions.py config/test_cases/TC_80153350.json
       python scripts/check_tal_actions.py config/test_cases/TC_80153350.json --base-url http://localhost:8000

This CLI intentionally does not send vehicle-changing commands. Live execution
must be integrated with a confirmed TAL request-body mapping and explicit safety gate.
"""
import argparse
import json
from pathlib import Path


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument('test_case', type=Path)
    cli.add_argument('--base-url', help='TAL service URL (for configuration review only)')
    args = cli.parse_args()
    test = json.loads(args.test_case.read_text(encoding='utf-8'))
    print('Test:', test.get('test_id'))
    for step in test.get('steps', []):
        for action in step.get('actions', []):
            if action.get('provider') == 'tal':
                print('Step', step['id'], 'TAL', action['method'], action['endpoint'], action.get('target'))
    print('DRY RUN: no TAL commands sent; Serial2 validation unchanged.')


if __name__ == '__main__':
    main()
