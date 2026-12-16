#!/usr/bin/env python3
"""Flag spec conflicts, reused or missing photos, and broken internal links."""

import argparse
import sys
from pathlib import Path

import oldcanaan


def main() -> None:
    parser = argparse.ArgumentParser(description="Check Old Canaan entries for internal inconsistencies.")
    parser.add_argument(
        "draft",
        nargs="?",
        type=Path,
        help="Optional draft JSON. When given, only that draft is checked.",
    )
    args = parser.parse_args()
    if args.draft:
        issues = oldcanaan.check_draft(args.draft)
    else:
        issues = oldcanaan.check_site()
    sys.stdout.write(oldcanaan.format_check_report(issues))
    sys.exit(1 if issues else 0)


if __name__ == "__main__":
    main()
