#!/usr/bin/env python3
"""Turn one draft JSON file into an entry page and update the archive lists."""

import argparse
from pathlib import Path

import oldcanaan


def main() -> None:
    parser = argparse.ArgumentParser(description="Build one Old Canaan entry from a draft JSON file.")
    parser.add_argument("draft", type=Path, help="Path to the draft, for example drafts/soapstone-sinks.json")
    parser.add_argument("--dry-run", action="store_true", help="Print what would change and write nothing")
    parser.add_argument("--force", action="store_true", help="Overwrite the entry page if it already exists")
    args = parser.parse_args()
    oldcanaan.build_entry(args.draft, dry_run=args.dry_run, force=args.force)


if __name__ == "__main__":
    main()
