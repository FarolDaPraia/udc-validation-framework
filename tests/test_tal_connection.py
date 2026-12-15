#!/usr/bin/env python3
"""Read-only TAL connectivity test for the MQB I-CAN bus.

Place this file in udc_testing_framework/scripts/ and run from project root:
    python scripts/test_tal_connection.py --url http://TAL-HOST:PORT

No vehicle-changing requests are sent.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.backends.tal_client import TalClient


def main():
    parser = argparse.ArgumentParser(description="Read TAL I-CAN bus load (GET only)")
    parser.add_argument("--url", required=True, help="TAL service base URL, e.g. http://host:port")
    parser.add_argument("--bus", default="I-CAN", help="CAN bus name (default: I-CAN)")
    parser.add_argument("--timeout", type=float, default=10, help="HTTP timeout in seconds")
    args = parser.parse_args()
    if args.timeout <= 0:
        parser.error("--timeout must be greater than zero")

    try:
        client = TalClient(args.url, timeout=args.timeout)
        result = client.request("GET", "/can/bus/{bus_name}/load", params={"bus_name": args.bus})
    except (ValueError, TypeError) as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2

    print(f"TAL endpoint: {args.url.rstrip('/')}/can/bus/{args.bus}/load")
    print(f"HTTP status: {result.http_status if result.http_status is not None else 'unavailable'}")
    print(f"Execution status: {result.status}")
    if result.error:
        print(f"Error: {result.error}")
    if result.data is not None:
        print("Response:")
        print(json.dumps(result.data, ensure_ascii=False, indent=2, default=str))
    if not result.ok:
        return 1
    print("GET succeeded. Busruhe is NOT inferred until the numeric load field is confirmed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
