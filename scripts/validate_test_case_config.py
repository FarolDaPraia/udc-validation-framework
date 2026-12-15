"""Static JSON test-case validation; does not execute test steps."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.test_cases.action_registry import ACTIONS
from src.test_cases.schema_validation import SCHEMA_PATH, ConfigurationError, validate_case


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument('test_case', nargs='?', type=Path)
    cli.add_argument('--list-actions', action='store_true')
    args = cli.parse_args()
    if args.list_actions:
        for name, definition in ACTIONS.items():
            print(f'{name}: provider={definition.provider or "framework"}, parameters={", ".join(definition.required)}')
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
