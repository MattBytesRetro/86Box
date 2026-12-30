# Compaq LTE 5000 family — machine emulation bring-up notes

Status: **research / bring-up planning only**. This branch does **not** yet emulate an LTE 5000 or boot its BIOS.

Base: `86Box/86Box:version/next` (fork `MattBytesRetro/86Box:version/next`).

## Scope

Implement real hardware machine profiles for the mid-1990s Compaq LTE 5000 family, not a generic Pentium desktop with a Compaq label. Start with the original LTE 5000/5100 board generation, validate POST, then add the other system-board generations.

| Model | Mobile Pentium |
| --- | --- |
| LTE 5000 | 75 MHz |
| LTE 5100 | 90 MHz |
| LTE 5150 | 100 MHz |
| LTE 5200 / 5250 / 5280 | 120 MHz |
| LTE 5300 / 5380 | 133 MHz |
| LTE 5400 | 150 MHz |

The service manual distinguishes three system-board groups:
- LTE 5000, 5100, 5200;
- LTE 5150, 5250, 5280, 5300;
- LTE 5380, 5400.

Panel configurations range from VGA (640x480) to SVGA (800x600), with 1024x768 on LTE 5380 variants. Do not assume all models use the same panel or motherboard.

## Hardware identified from period documentation

- System logic: OPTi 82C556/557/558N Viper, with OPTi 602A.
- Video: Cirrus Logic CL-GD754x (CL-GD7543 commonly documented), 1 MB VRAM.
- PCMCIA: Cirrus Logic CL-PD6722 dual-slot controller.
- Keyboard / embedded control: Intel 80C51SL; notebook-specific BIOS behaviour must be characterized.
- Super I/O: National Semiconductor PC87334.
- Audio: ESS688 or ESS1688 depending on revision.
- Storage: removable IDE hard disk, MultiBay floppy/CD-ROM/secondary HDD.
- Firmware: Compaq/SystemSoft flash BIOS; ROM-based setup, APM, PnP, PCI BIOS.
- Additional behaviours: EasyPoint pointing stick, suspend/resume, dock/expansion base, display switching, IrDA.

## Existing 86Box components to investigate/reuse

- `src/chipset/opti55x.c`: OPTi Viper emulation already exists; used by Octek Rhino 8 in `src/machine/m_at_socket7_3v.c`.
- `src/chipset/opti602.c`: OPTi 602 device emulation exists. **Do not** blindly instantiate it alongside OPTi 55x until its register/address ownership is confirmed; both need I/O mapping review.
- `src/pcmcia/pcic_pd6722.c`: exact CL-PD6722 PC Card controller exists, with tests in `tests/pcmcia/`.
- `src/video/vid_cl54xx.c`: contains Cirrus GD54xx implementations, but **no GD7543 identifier or documented panel integration was found**. GD754x requires its own confirmed emulation path (possibly shared code), not a silently mislabelled GD54xx.
- No exact PC87334 or ESS688/ESS1688 standalone device was located by source search; audit existing compatible devices before implementing a new chip.
- `src/machine/m_at_thinkpad380d.c` provides an example of a laptop's BIOS-visible power/keyboard/PCMCIA quirks and hardware-based bring-up.

## Firmware prerequisite / blocker

A real LTE 5000 system BIOS dump is needed to develop and validate low-level, hardware-accurate POST support. On 2026-12-30 the official `86Box/roms` tree had no obvious `machines/lte5000*` entry. Avoid registering a selectable machine that cannot boot.

Public research reference: <https://www.bachler.se/lte5000xtide/> describes an extracted **256 KiB patched** LTE 5000-series flash image with XTIDE, tested on LTE 5400 and LTE 5300 hardware. This is *not* a pristine stock BIOS. Evaluate only with appropriate rights and obtain/verify an original unmodified dump for upstream. ROM files belong in a separate `86Box/roms` change, not the code PR.

## BIOS research files now identified (Bachler XTIDE project)

The project page explicitly provides **four deliverables** and published SHA-256 digests (see `SHA256SUMS.txt`). These are **modified** Compaq firmware builds; the author developed them on LTE 5400 and also tested LTE 5300. This establishes a useful research baseline, but does not prove all 5000-series board revisions are compatible.

| File | Purpose | Expected SHA-256 |
| --- | --- | --- |
| [lte5000-xtide-flat-rom.bin](https://www.bachler.se/lte5000xtide/downloads/lte5000-xtide-flat-rom.bin) | **256 KiB flat ROM image**; most relevant for emulator bring-up (contains XTIDE patch) | `ad006fe982b50997d407437455e1a27268640fc5ada6e3a87d90502e6be22e30` |
| [STORM10B.EEF](https://www.bachler.se/lte5000xtide/downloads/STORM10B.EEF) | Compressed ROMPaq firmware payload, **not** a flat memory image | `833e055cf229f52eb5cc2d06c73f63df1a32ee967f8024416e60e415269a6c5f` |
| [lte5000-xtide.zip](https://www.bachler.se/lte5000xtide/downloads/lte5000-xtide.zip) | ROMPaq flashing utility bundle | `bb142f766182950a882b445ff8d61a05b34739987cc0b4574067c034ff944c2d` |
| [lte5000-xtide-floppy.img](https://www.bachler.se/lte5000xtide/downloads/lte5000-xtide-floppy.img) | Bootable 1.44 MB firmware **flashing** floppy, not an emulator's BIOS ROM | `cd961bc36ea0e20b37f489187b5811eabf2c0d763fbe58b558d4f85183652aa4` |

Run `python development/probe_lte5000_rom.py /path/to/lte5000-xtide-flat-rom.bin` after downloading the binary to confirm size, checksum and reset-vector bytes without flashing hardware or modifying the file. **Not yet executed against these downloads**; binary fetches were unavailable in the analysis environment on 2026-12-30.

### Firmware/memory-mapping clues

The author reports that the first-stage firmware uses OPTi Viper-specific RAM/ROM shadow mappings that conventional emulators did not reproduce. The patched SystemSoft second-phase `SSFTBIOS` Option ROM scanner copies an 8 KiB XTIDE image into shadow RAM at `D000:0000`, changes mapping to write-protected, then invokes the Option ROM entry at `D000:0003`. Those are valuable emulator trace checkpoints, *not* proof that the unmodified Compaq BIOS behaves identically.

Useful firmware milestones: verify CPU reset vector and ROM mapping; capture very early OPTi Viper config accesses and ROM shadow writes; reach `SSFTBIOS`; then enumerate PCI and PCMCIA and check display initialization. Exact firmware mappings and PCI topology still require confirmation.

Please do not commit the BIOS/ROMPaq downloads into this code repository. Any upstream 86Box ROM distribution must be reviewed independently for rights and accuracy.

## Bring-up tasks

- [x] Create separate development branch from synchronized `version/next`.
- [x] Record family model/board matrix and identify existing chipset/PCMCIA code.
- [x] Identify a third-party modified 256 KiB flat ROM research image and published checksums; add a local verification probe.\n- [ ] Download and hash-check the flat image; capture BIOS reset vector and ROM/module layout locally.\n- [ ] Obtain verified, lawfully usable, **unmodified** Compaq LTE BIOS image(s) for accurate upstream work; record revision, size, checksums, board compatibility.
- [ ] Determine actual PCI topology and OPTi 602A vs 55x register ownership using firmware traces or real hardware dumps.
- [ ] Define first machine model/BIOS configuration in a dedicated `src/machine/m_at_lte5000.c` and register in CMake and machine table **only when POST can be tested**.
- [ ] Implement/extend correct GD7543 VGA + PCI IDs + LCD panel behaviour; run the Compaq Cirrus Windows driver.
- [ ] Emulate required Intel 80C51SL KBC/embedded-controller commands for POST (not a generic KBC guess).
- [ ] Verify National PC87334 and ESS688/1688 support; implement missing functionality as needed.
- [ ] Integrate CL-PD6722; verify Windows 95 PC Card detection and interrupt routing.
- [ ] Test FDD, IDE HDD, MultiBay ATAPI, DMA and IRQ routing.
- [ ] Add follow-on board variants and CPU/panel configurations after first-model POST success.
- [ ] Test Compaq ROM setup, MS-DOS 6.22, Windows 3.1/95, chipset and video drivers; capture logs/screenshots.
- [ ] Produce Windows x64 CI build on a functional code milestone.
- [ ] Prepare a separate ROM-set contribution and full AI-assistance disclosure for upstream PR.

## Sources

- Compaq LTE 5000 service manual (HTML transcription): <https://doczz.net/doc/1337731/compaq-lte-5000>
- Compaq LTE 5000 family specifications: <https://www.eserviceinfo.com/preview_html.php?fileid=9024&previewid=4927>
- Compaq LTE 1996 family expansion announcement: <https://manualzz.com/doc/57506446/compaq-lte-5150--lte-5250--lte-5380-release-notes>
- Compaq LTE 5000 Series overview: <https://macdat.net/laptops/details.php?brand=Compaq&series=LTE_5000_Series>
- Reverse engineering of a patched LTE 5000 BIOS: <https://www.bachler.se/lte5000xtide/>
- Upstream ROM collection: <https://github.com/86Box/roms>

No ROMs or other proprietary firmware are committed in this branch.
