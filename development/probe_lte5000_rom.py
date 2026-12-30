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
        if size == 262144:
            data = path.read_bytes()
            # The 8086/286/386 reset entry at F000:FFF0 (physical FFFF0h)
            # resides at file offset 3FFF0h in a C0000h-based flat ROM.
            vector = data[0x3FFF0:0x3FFF5]
            if vector[0] == 0xEA:
                off = int.from_bytes(vector[1:3], "little")
                seg = int.from_bytes(vector[3:5], "little")
                physical = (seg << 4) + off
                rom_off = physical - 0xC0000
                in_rom = 0 <= rom_off < len(data)
                print(f"  reset far jump: {seg:04X}:{off:04X} -> {physical:05X}h")
                print(f"  target offset:  {rom_off:05X}h (inside this ROM: {in_rom})")
                if in_rom:
                    insns = data[rom_off:rom_off + 16]
                    print(f"  entry bytes:    {insns.hex(' ')}")
                    if insns.startswith(bytes.fromhex("b0 ac e6 22 e4 80 b0 5b e6 24")):
                        print("  early I/O:      index ACh to port 22h; value 5Bh to port 24h")
                        print("                  (OPTi Viper-M research checkpoint)")
            else:
                print(f"  reset vector:   unexpected first opcode {vector[0]:02X}")
            # These markers identify module content, not proof that the
            # firmware has booted successfully in the emulator.
            for tag in (b"SSFTBIOS", b"GD7543", b"XTIDE", b"CVGA"):
                matches = []
                cursor = 0
                while (cursor := data.find(tag, cursor)) != -1:
                    matches.append(f"{cursor:05X}")
                    cursor += 1
                print(f"  {tag.decode():8s}: {', '.join(matches) if matches else 'absent'}")
            for off in (0x2C000, 0x2F000):
                if data[off:off + 2] == bytes.fromhex("55 aa"):
                    print(f"  ROM header:     offset {off:05X}h, {data[off + 2] * 512} bytes")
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
