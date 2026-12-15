#!/usr/bin/env python3
"""Print filtered entries from an offline Serial2 .s2db database.

Run from the UDC Testing Framework root:
    python scripts/show_logs.py vehicle.s2db --filter udc_logs
"""

import argparse
import sys
from pathlib import Path

# Allow execution from the framework's scripts/ directory.
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.serial2.filter import FilterConfig
from src.serial2.parser import Serial2LogParser


def main() -> int:
    cli = argparse.ArgumentParser(description="Display filtered offline Serial2 logs")
    cli.add_argument("db_path", type=Path, help="Existing Serial2 .s2db database")
    cli.add_argument("--filter", default="udc_logs", dest="filter_name",
                     help="Named filter from config/filters.json (default: udc_logs)")
    cli.add_argument("--config", type=Path, default=ROOT / "config" / "filters.json",
                     help="Path to the existing filter configuration")
    cli.add_argument("--limit", type=int, default=0,
                     help="Maximum matching entries to print (0: all)")
    args = cli.parse_args()

    if args.limit < 0:
        cli.error("--limit must be zero or positive")

    try:
        config = FilterConfig(str(args.config)).get_filter(args.filter_name)
        parser = Serial2LogParser(str(args.db_path))
        # Reuse the existing offline parser's config-based filtering.
        entries = parser.filter_by_config(config)
        for entry in entries[:args.limit] if args.limit else entries:
            timestamp = entry.get("pc_datetime") or entry.get("utc_datetime") or ""
            level = entry.get("level") or ""
            module = entry.get("module") or ""
            message = entry.get("message") or ""
            print(f"[{timestamp}] {level:5} | {module} | {message}")
        return 0
    except (FileNotFoundError, ValueError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
