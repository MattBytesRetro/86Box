#!/usr/bin/env python3
"""Generate a 1.44 MiB floppy for testing LTE 5400 boot-sector handoff.

After the Compaq XTIDE research BIOS reads sector 0 into 0000:7C00, it
jumps to 0000:7C80.  This sector has identical diagnostic code at that
entry point, and its standard entry at 7C00 jumps to the same routine.

When executed, the code writes BDh to I/O port 80h then halts deliberately.
Expected 86Box POST display (if the boot handoff succeeds): BD BC.
This is NOT a DOS boot image and has no copyrighted firmware or drivers.

Usage: python development/make_lte5400_post_floppy.py [output.img]
"""
from pathlib import Path
import hashlib
import struct
import sys


def make_image(path: Path) -> None:
    image = bytearray(1440 * 1024)
    boot = memoryview(image)[:512]

    boot[:3] = bytes.fromhex("EB 7E 90")  # JMP SHORT 7C80h; NOP
    boot[3:11] = b"86BOXLTE"
    struct.pack_into("<H", boot, 11, 512)    # bytes per sector
    boot[13] = 1                               # sectors per cluster
    struct.pack_into("<H", boot, 14, 1)      # reserved sectors
    boot[16] = 2                              # FATs
    struct.pack_into("<H", boot, 17, 224)    # root directory entries
    struct.pack_into("<H", boot, 19, 2880)   # total sectors
    boot[21] = 0xF0                            # removable media
    struct.pack_into("<H", boot, 22, 9)      # sectors per FAT
    struct.pack_into("<H", boot, 24, 18)     # sectors per track
    struct.pack_into("<H", boot, 26, 2)      # heads
    boot[38] = 0x29
    struct.pack_into("<I", boot, 39, 0x86540001)
    boot[43:54] = b"LTE5400TEST"
    boot[54:62] = b"FAT12   "

    # 0000:7C80: CLI; MOV AL,BDh; OUT 80h,AL; HLT; JMP back to HLT.
    boot[0x80:0x88] = bytes.fromhex("FA B0 BD E6 80 F4 EB FD")
    boot[510:512] = bytes.fromhex("55 AA")

    for start in (512, 512 + 9 * 512):
        image[start:start + 3] = bytes.fromhex("F0 FF FF")

    path.write_bytes(image)
    print(f"{path}: {len(image)} bytes")
    print(f"SHA-256: {hashlib.sha256(image).hexdigest()}")


if __name__ == "__main__":
    make_image(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("LTE5400_POST_Diagnostic_1440K.img"))
