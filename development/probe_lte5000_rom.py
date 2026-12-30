#!/usr/bin/env python3
"""Identify Compaq LTE 5000 XTIDE project files without flashing or modifying them.

Usage: python development/probe_lte5000_rom.py PATH [PATH ...]
This is a research utility, not an emulator or a BIOS flasher.
"""
import argparse
import hashlib
from pathlib import Path

# SHA256SUMS.txt published by https://www.bachler.se/lte5000xtide/
KNOWN_HASHES = {
    "lte5000-xtide.zip": "bb142f766182950a882b445ff8d61a05b34739987cc0b4574067c034ff944c2d",
    "lte5000-xtide-floppy.img": "cd961bc36ea0e20b37f489187b5811eabf2c0d763fbe58b558d4f85183652aa4",
    "lte5000-xtide-flat-rom.bin": "ad006fe982b50997d407437455e1a27268640fc5ada6e3a87d90502e6be22e30",
    "STORM10B.EEF": "833e055cf229f52eb5cc2d06c73f63df1a32ee967f8024416e60e415269a6c5f",
}

def inspect(path: Path) -> bool:
    print(f"\n{path}:")
    if not path.is_file():
        print("  ERROR: file not found")
        return False
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            digest.update(chunk)
    sha = digest.hexdigest()
    size = path.stat().st_size
    print(f"  size:   {size:,} bytes")
    print(f"  SHA256: {sha}")
    expected = KNOWN_HASHES.get(path.name)
    if expected:
        valid = sha == expected
        print(f"  published project checksum: {'MATCH' if valid else 'MISMATCH'}")
    else:
        valid = True
        print("  published project checksum: unknown (not one of the four listed files)")
    if path.name == "lte5000-xtide-flat-rom.bin":
        print(f"  flat 256-KiB image size: {'YES' if size == 262144 else 'NO'}")
        with path.open("rb") as handle:
            handle.seek(max(0, size - 16))
            print(f"  last 16 bytes (reset vector vicinity): {handle.read().hex(' ')}")
        valid = valid and size == 262144
        print("  NOTE: modified XTIDE BIOS, NOT an original Compaq image.")
    elif path.suffix.lower() == ".eef":
        print("  NOTE: compressed ROMPaq payload, NOT a directly loadable flat ROM.")
    elif path.suffix.lower() == ".img":
        print("  NOTE: bootable flashing floppy, NOT a directly loadable flat ROM.")
    return valid

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("files", nargs="+", type=Path)
    args = ap.parse_args()
    return 0 if all(inspect(path) for path in args.files) else 1

if __name__ == "__main__":
    raise SystemExit(main())
