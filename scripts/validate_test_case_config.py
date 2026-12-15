"""Static JSON test-case validation; does not execute test steps."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.test_cases.action_registry import ACTIONS, CHECKS, OPERATIONS
from src.test_cases.schema_validation import SCHEMA_PATH, ConfigurationError, validate_case


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument('test_case', nargs='?', type=Path)
    cli.add_argument('--list-actions', action='store_true')
    args = cli.parse_args()
    if args.list_actions:
        print('Semantic actions (test case):')
        for name, action in ACTIONS.items():
            mapped = 'framework' if action.framework else 'platform mapping'
            print(f'  {name}: {mapped}, parameters={", ".join(action.required) or "-"} | {action.description}')
        print('Checks (test case):')
        for name, description in CHECKS.items():
            print(f'  {name}: {description}')
        print('Provider operations (platform configuration):')
        for name, op in OPERATIONS.items():
            print(f'  {name}: provider={op.provider}, kind={op.kind}, parameters={", ".join(op.required)}')
        return 0
    if not args.test_case:
        cli.error('test_case is required unless --list-actions is used')
    try:
        config = json.loads(args.test_case.read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        return 2
    try:
        validate_case(config, SCHEMA_PATH)
    except ConfigurationError as exc:
        print('ERROR:', exc)
        return 1
    print(f'VALID: {args.test_case} (static configuration only; no actions executed)')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
