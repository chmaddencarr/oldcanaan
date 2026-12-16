#!/usr/bin/env python3
"""Rebuild content/entries and content/index.json from the published HTML."""

import oldcanaan

if __name__ == "__main__":
    oldcanaan.extract_entries(write=True)
