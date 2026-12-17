# Sony VAIO / ASUS P2B-AE (experimental)

This branch adds a **compile/test-only** motherboard definition for the Sony VAIO PCV-R family (ASUS P2B-AE). It has **not** been tested to boot or POST. It deliberately does **not** emulate the onboard IEEE 1394/FireWire controller.

## BIOS to install

86Box expects the unmodified Sony Award BIOS image at:

    roms/machines/p2bae/3005u.bin

* Size: 262,144 bytes
* SHA-256: 91301194a1f0f07e71c5655a0bfec681cf39ff7aba85cf273a60bbc4ff5aa942
* Version: Sony 3005U, 2000-10-03
* Source: extracted from Sony BIO05UXP.EXE updater

The ROM is not included in the 86Box source repository. Place it in the **ROMs repository** under the path above, or copy it into the active ROM installation. The original user-supplied BIOS remains in the conversation's research kit.

## Emulated candidates

* Intel 440BX + PIIX4E
* Winbond W83977EF Super I/O (provisional)
* SST 39SF020 flash (provisional)
* ASUS AS99127F hardware monitor (provisional)
* Two SDRAM DIMM slots (provisional)
* Aureal Vortex 2 onboard sound (select **Internal** under Sound)
* AGP + three generic PCI slots; no FireWire

PCI assignments follow the candidate Award $PIR table found inside the image: Northbridge 0, AGP 1, Southbridge 4, sound 5, conventional PCI 9/10/11. Note: the raw extracted $PIR table did not pass checksum validation; test runtime IRQ routing before claiming accuracy.

## Test plan

1. Ensure the ROM matches the expected SHA-256 and is installed in the active ROM path.
2. Build this branch of 86Box, with its matching assets and ROMs.
3. Create a machine using **[i440BX] Sony VAIO / ASUS P2B-AE** and start with a conservative Pentium II and 64-128 MiB SDRAM.
4. Check POST (or log failures), CMOS setup, IDE boot, SDRAM SPD, ACPI and IRQ routing.
5. Select **Internal** sound and test Aureal Vortex 2 in a guest.
6. Capture logs/screenshots; revise PIRQ, Super I/O, flash and clock selections based on observed behavior.

Do not submit this as a production-ready upstream PR or assert support for PCV-R538DS based solely on the PCV-R522DS updater. 

## AI assistance disclosure

Initial implementation and firmware analysis were prepared with assistance from OpenAI ChatGPT. The code has not been built or runtime-tested by the assistant.
