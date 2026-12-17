# Sony VAIO ASUS P2B-AE / P3B-1394: POST diagnostics (revision 2)

Test branch: `MattBytesRetro/86Box:sony-p2bae-test` (not an upstream pull request).

## Hardware references

The ASUS P2B-AE is the Sony VAIO OEM implementation of the retail ASUS P3B-1394. Hardware identity and the ASUS P3B-1394 board manual confirm the baseline:

* Intel 440BX northbridge and PIIX4E southbridge.
* Winbond W83977EF-AM Super I/O; Sony's existing board code now uses the PANSWOUT->PWRBTN wiring also used on ASUS P2B-LS. The wiring is an inference, not board-verified.
* Two SDRAM DIMM sockets, up to 512 MB total.
* Intel AGP plus three PCI expansion slots.
* Onboard Aureal AU8830 Vortex 2 audio (Sony board). Select **Internal** sound in the VM to emulate it.
* ASUS AS99127F hardware monitor (present on the real board; can be toggled for debugging).
* 2-Mbit programmable flash; exact SST 39SF020 vendor/model remains provisional.
* Onboard Texas Instruments IEEE 1394 controller intentionally not emulated.

ASUS manual: https://dlcdnets.asus.com/pub/ASUS/mb/slot1/440bx/p3b-1394/1394-202.pdf

86Box original request: https://github.com/86Box/86Box/issues/2206

## BIOS

Install `3005u.bin` as `roms/machines/p2bae/3005u.bin` in your active 86Box ROM directory.
Size: 262,144 bytes.
SHA-256: `91301194a1f0f07e71c5655a0bfec681cf39ff7aba85cf273a60bbc4ff5aa942`.
ROMs testing branch: https://github.com/MattBytesRetro/roms/tree/sony-p2bae-test/machines/p2bae

## Crash reproduction and test plan

Original test on 86Box 7.0: black screen, POST status `C1 C0`, then the entire emulator process crashes. This is a reproducible observation reported by the tester; the root cause is **not yet known**. Award C1 is associated with RAM sizing and C0 with early chipset initialization. A POST code does not identify the crashing host function.

Revision 2 fixes a header declaration that was incorrectly inside `#ifdef EMU_DEVICE_H`; adopts P2B-LS-style Winbond power-button wiring; and exposes the ASUS hardware monitor as an **optional checkbox, off by default** to isolate a possible early-POST failure.

Start a **new 86Box virtual machine** (or back up any existing one) with Pentium II 350 MHz, 64 MB RAM, PCI video, no sound, network, or disks. Use the board's default hardware-monitor checkbox (off). Check whether POST progresses beyond C1/C0. Next enable the hardware monitor; finally select Internal Vortex 2 sound. Try each option independently to locate a trigger.

If **the 86Box program itself exits/crashes again**, collect `86box.log` (and preferably a crash dump/stack trace) and report the CPU, RAM, video, sound, settings, and the last POST code. Do not assume the previous hardware-monitor choice was the cause.

PCI routes 0x01 AGP, 0x04 PIIX4E, 0x05 onboard sound, and 0x09-0x0B conventional PCI follow preliminary decoding of the Sony BIOS `$PIR` table. The raw extracted `$PIR` table had a nonvalid checksum, so these assignments remain tentative.

## Provenance and testing

Initial source and firmware analysis were assisted by OpenAI ChatGPT. The contributor installed the BIOS, tried a launch, and reported a full application crash at C1/C0. The revised source has not yet passed runtime/POST testing; compilation is not evidence of a functional board.
