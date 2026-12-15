"""Static validation of the target test case and selected platform config."""
import argparse
import json
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.test_cases.schema_validation import validate_case, validate_platform, ConfigurationError


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument('test_case', type=Path)
    cli.add_argument('--platform', required=True, choices=['MQB', 'MEB', 'MQB_old'])
    cli.add_argument('--platform-dir', type=Path, default=ROOT/'config'/'platforms')
    cli.add_argument('--require-ready', action='store_true', help='Reject placeholder or incomplete live mappings')
    args = cli.parse_args()
    try:
        test = json.loads(args.test_case.read_text(encoding='utf-8'))
        config = json.loads((args.platform_dir/(args.platform.lower()+'.json')).read_text(encoding='utf-8'))
        validate_case(test, ROOT/'config'/'test_case.schema.json')
        validate_platform(test, config, args.platform, require_ready=args.require_ready)
        print(f'VALID: {test["test_id"]} for {args.platform} (static validation only)')
        return 0
    except (OSError, ValueError, KeyError) as exc:
        print(f'CONFIGURATION_ERROR: {exc}', file=sys.stderr)
        return 2

if __name__ == '__main__':
    raise SystemExit(main())
