"""Dry-run of step workflow, with no TAL writes and no Serial2 changes."""
import argparse
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.test_cases.manager import TestCaseManager
from src.test_cases.action_executor import ActionExecutor


def main():
    p = argparse.ArgumentParser()
    p.add_argument('test_case', type=Path)
    args = p.parse_args()
    config = TestCaseManager.load_step_test_case(str(args.test_case))
    result = TestCaseManager.run_step_test_case(config, ActionExecutor(dry_run=True))
    print(json.dumps(result, indent=2))
    return 0 if result['execution_status'] == 'NOT_EXECUTED' else 1


if __name__ == '__main__':
    raise SystemExit(main())
