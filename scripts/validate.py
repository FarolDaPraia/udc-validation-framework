#!/usr/bin/env python3
"""
Main Validation Script
Orchestrates Serial2 log parsing and validation

Usage:
    python scripts/validate.py [<db_path>] [--filter <filter_name>] [--output <output.json>]

If <db_path> omitted:
    1. Auto-detects most recent log directory (pattern: YYYY-MM-DD-HH_MM_SS)
    2. Falls back to UDC_DB_PATH from .env if no recent directory found
"""

import sys
import argparse
import os
import re
from pathlib import Path
from dotenv import load_dotenv

# Load .env file for configuration
load_dotenv()

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.serial2 import Serial2LogParser, FilterConfig
from src.validators import Serial2Validator


def find_latest_s2db():
    """Auto-detect the most recent Serial2 log database.

    Search order:
    1. UDC_SERIAL2_LOG_DIR (system-specific, from .env)
    2. Project directory (fallback)

    Looks for: YYYY-MM-DD-HH_MM_SS/YYYY-MM-DD-HH_MM_SS/YYYY-MM-DD-HH_MM_SS.s2db
    Returns the path if found, None otherwise.
    """
    timestamp_pattern = re.compile(r'^\d{4}-\d{2}-\d{2}-\d{2}_\d{2}_\d{2}$')

    # Search locations in priority order
    search_dirs = []

    # Priority 1: UDC_SERIAL2_LOG_DIR from .env (system-specific)
    serial2_dir = os.getenv('UDC_SERIAL2_LOG_DIR')
    if serial2_dir and Path(serial2_dir).exists():
        search_dirs.append(Path(serial2_dir))

    # Priority 2: Project directory (fallback)
    project_root = Path(__file__).parent.parent
    search_dirs.append(project_root)

    # Search each directory
    for search_dir in search_dirs:
        try:
            log_dirs = [
                d for d in search_dir.iterdir()
                if d.is_dir() and timestamp_pattern.match(d.name)
            ]

            if not log_dirs:
                continue

            # Sort by modification time (newest first)
            log_dirs.sort(key=lambda d: d.stat().st_mtime, reverse=True)
            latest = log_dirs[0]

            # Look for the nested .s2db file
            s2db_path = latest / latest.name / f"{latest.name}.s2db"
            if s2db_path.exists():
                return str(s2db_path)
        except (OSError, PermissionError):
            continue

    return None


def main():
    parser = argparse.ArgumentParser(
        description='UDC Validation Framework - Serial2 Log Validator'
    )
    parser.add_argument('db_path', nargs='?', help='Path to Serial2 .s2db database (auto-detected if omitted)')
    parser.add_argument('--filter', help='Filter name from config')
    parser.add_argument('--output', help='Output file (JSON)')
    parser.add_argument('--stats', action='store_true', help='Show statistics')
    parser.add_argument('--list-filters', action='store_true', help='List available filters')

    args = parser.parse_args()

    try:
        # Resolve db_path: auto-detect -> env fallback -> error
        db_path = args.db_path
        if not db_path:
            db_path = find_latest_s2db()
            if db_path:
                print(f"[AUTO-DETECT] Found latest log: {db_path}")
            else:
                db_path = os.getenv('UDC_DB_PATH')
                if db_path:
                    print(f"[FALLBACK] Using UDC_DB_PATH from .env")
                else:
                    print("[ERROR] No db_path specified, auto-detect failed, and UDC_DB_PATH not set in .env")
                    return 1

        if not db_path:
            print("[ERROR] db_path not found")
            return 1
        # Load filter config
        config_path = Path(__file__).parent.parent / 'config' / 'filters.json'
        filter_config = FilterConfig(str(config_path))

        if args.list_filters:
            print("\n=== AVAILABLE FILTERS ===")
            for name, cfg in filter_config.list_filters().items():
                status = "[ON]" if cfg.get('enabled') else "[OFF]"
                print(f"\n{status} {name}")
                print(f"    {cfg.get('description', 'N/A')}")
            return 0

        # Parse logs
        log_parser = Serial2LogParser(db_path)
        print(f"[OK] Connected to {db_path}")
        print(f"[OK] Total entries: {log_parser.get_total_entries():,}")

        if args.stats:
            print("\n=== LOG STATISTICS ===")
            levels = log_parser.get_log_levels()
            for level, count in sorted(levels.items(), key=lambda x: -x[1]):
                print(f"  {level}: {count:,}")

        # Filter logs
        if args.filter:
            cfg = filter_config.get_filter(args.filter)
            entries = log_parser.filter_by_config(cfg)
            print(f"\n[FILTER] {args.filter}")
        else:
            enabled = filter_config.get_enabled_filters()
            if enabled:
                print(f"\n[FILTER] Using {len(enabled)} enabled filter(s)")
                all_entries = []
                for fname, cfg in enabled.items():
                    all_entries.extend(log_parser.filter_by_config(cfg))
                entries = all_entries
            else:
                print("[ERROR] No filters specified or enabled")
                return 1

        print(f"[OK] Found {len(entries)} matching entries")

        # Validate
        validator = Serial2Validator()
        validation = validator.validate_entries(entries)
        print(f"\n=== VALIDATION RESULTS ===")
        print(f"Valid: {validation['valid_entries']}")
        print(f"Invalid: {validation['invalid_entries']}")
        print(f"With errors: {validation['with_errors']}")

        # Export if requested
        if args.output:
            output = {
                'source': db_path,
                'filter': args.filter or 'enabled_filters',
                'total_entries': len(entries),
                'validation': validation,
                'entries': entries[:100]  # First 100 for preview
            }

            output_path = Path(args.output)
            output_path.parent.mkdir(parents=True, exist_ok=True)

            import json
            with open(output_path, 'w') as f:
                json.dump(output, f, indent=2, default=str)

            print(f"[OK] Exported to {output_path}")

        return 0

    except Exception as e:
        print(f"[ERROR] {e}")
        return 1


if __name__ == '__main__':
    sys.exit(main())
