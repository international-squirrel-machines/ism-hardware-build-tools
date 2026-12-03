"""Compact stock symbol tokens for ISM generators that read KiCad pin text."""

import argparse
from pathlib import Path
import re

PIN_POSITION = re.compile(
    rb"\(pin\s+(\w+)\s+(\w+)\s+\(at\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s*\)"
)
PIN_FIELDS = re.compile(rb'\((name|number)\s+(?=")')


def compact_pin_tokens(data: bytes) -> bytes:
    """Preserve stock symbol fields and normalize legacy pin-token spacing."""
    compact = PIN_POSITION.sub(rb"(pin \1 \2 (at \3 \4 \5)", data)
    return PIN_FIELDS.sub(rb"(\1 ", compact)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("symbol_directory", type=Path)
    args = parser.parse_args()
    paths = sorted(args.symbol_directory.glob("*.kicad_sym"))
    if not paths:
        parser.error(f"No KiCad symbol libraries found in {args.symbol_directory}")
    for path in paths:
        original = path.read_bytes()
        compact = compact_pin_tokens(original)
        if compact != original:
            path.write_bytes(compact)


if __name__ == "__main__":
    main()
