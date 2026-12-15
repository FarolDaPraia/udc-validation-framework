"""Inspect DLT traces offline through pydlt. No file modification."""
import argparse
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.dlt.adapter import DLTEvidenceAdapter
from src.dlt.parser import DLTReadError


def main():
    parser = argparse.ArgumentParser(description='Read offline DLT logs using pydlt')
    parser.add_argument('file', type=Path)
    parser.add_argument('--limit', type=int, default=30)
    parser.add_argument('--application', help='DLT application ID (APID)')
    parser.add_argument('--contains', help='Case-insensitive search in decoded payload')
    parser.add_argument('--encoding', help='Optional DLT string encoding, e.g. latin-1')
    args = parser.parse_args()
    if args.limit < 1:
        parser.error('--limit must be positive')
    try:
        count = 0
        for entry in DLTEvidenceAdapter(args.file, encoding=args.encoding).iter_events():
            if args.application and entry.module != args.application:
                continue
            if args.contains and args.contains.casefold() not in entry.message.casefold():
                continue
            print(f'{entry.timestamp} | {entry.source}/{entry.module}/{entry.context} | '
                  f'{entry.message} | {entry.raw_reference}')
            count += 1
            if count >= args.limit:
                break
        if count == 0:
            print('No matching DLT entries.')
        return 0
    except (DLTReadError, OSError) as exc:
        print(f'DLT ERROR: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
