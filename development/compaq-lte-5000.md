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

Run `python development/probe_lte5000_rom.py /path/to/lte5000-xtide-flat-rom.bin` after downloading the binary to confirm size, checksum and reset-vector bytes without flashing hardware or modifying the file. **Executed and SHA-256 verified on the user-supplied flat ROM on 2026-12-30.** See findings below. No binary has been committed.

### Firmware/memory-mapping clues

The author reports that the first-stage firmware uses OPTi Viper-specific RAM/ROM shadow mappings that conventional emulators did not reproduce. The patched SystemSoft second-phase `SSFTBIOS` Option ROM scanner copies an 8 KiB XTIDE image into shadow RAM at `D000:0000`, changes mapping to write-protected, then invokes the Option ROM entry at `D000:0003`. Those are valuable emulator trace checkpoints, *not* proof that the unmodified Compaq BIOS behaves identically.

Useful firmware milestones: verify CPU reset vector and ROM mapping; capture very early OPTi Viper config accesses and ROM shadow writes; reach `SSFTBIOS`; then enumerate PCI and PCMCIA and check display initialization. Exact firmware mappings and PCI topology still require confirmation.

Please do not commit the BIOS/ROMPaq downloads into this code repository. Any upstream 86Box ROM distribution must be reviewed independently for rights and accuracy.

## Cirrus GD7541/GD7543 graphics research (2026-12-30)

User-supplied documentation: [CL-GD7541/GD7543 at The Retro Web](https://theretroweb.com/chip/documentation/cirrus-logic-cl-gd7541-64564e2b1940f051442437.pdf). The exact RetroWeb PDF could not be opened by the research tools, so **register maps and PCI IDs have not been inferred from it**. A readable [Cirrus February 1995 preliminary product bulletin](https://www.bitsavers.org/components/cirrusLogic/graphics/CL-GD7541_Feb95.pdf) confirms:
- Both are VGA-compatible notebook GUI controllers, PCI or 486 local-bus capable, pin-compatible with GD7542.
- 1 MiB and 2 MiB display memory configurations, 640x480/800x600 internal LCD support, simultaneous CRT output, hardware cursor, BitBLT and linear VRAM addressing.
- GD7543 includes additional MotionVideo Acceleration (MVA) and 640x480 24-bit true color; GD7541 omits MVA. **Do not mistake their PCI identities or feature sets for the older GD54xx models.**
- The document is a **product bulletin**, not a complete programming register reference. Actual chipset register emulation requires a GD754x data book, validated driver traces, or both. This limits immediate full graphics implementation.

The initial emulation scaffold intentionally has **no integrated video device**; it is intended for BIOS/PCI bring-up and will *not* provide a proper LTE laptop display until GD7543 is implemented and connected.

## First executable code milestone (experimental)

The branch now contains `src/machine/m_at_lte5000.c`, CMake registration, a machine header declaration, and an experimental `[OPTi Viper] Compaq LTE 5400` profile.

- Attempts to map a supplied 256 KiB modified research ROM at `C0000h-FFFFFh` (reset vector at `FFFF0h`).
- Reads only `roms/machines/lte5400/lte5000-xtide-flat-rom.bin` under the configured 86Box ROM directory. **No firmware binaries are committed**.
- Initializes existing OPTi Viper chipset and CL-PD6722 controller. Keyboard/Super I/O and PCI wiring are temporary approximations; GD7543, 80C51SL, PC87334, LCD and ESS devices are not yet emulated.
- **Unverified**: compilation, availability of the ROM, actual CPU reset-vector execution, POST, and BIOS boot. This is a bring-up harness rather than working Compaq emulation.
- The supplied modified ROM was developed on an LTE 5400 and tested on an LTE 5300, hence selecting **LTE 5400** as the first experimental board rather than assuming it applies to every early LTE 5000 variant.

**Next check:** compile with the fork's Windows x64 Qt6 workflow, put the confirmed flat ROM locally at the named path, start the experimental machine with tracing, and record the first failing I/O read or chipset shadow-mapping write. Do not copy proprietary firmware into the GitHub source repository.

## Verified user-supplied ROM: static analysis (2026-12-30)

The user provided `lte5000-xtide-flat-rom.bin` directly. This was examined locally **without flashing, booting, or uploading the firmware to GitHub**.

- **Size:** exactly 262,144 bytes (256 KiB).
- **SHA-256:** `ad006fe982b50997d407437455e1a27268640fc5ada6e3a87d90502e6be22e30` — matches the project author's published checksum.
- **Assumed 20-bit BIOS mapping:** `C0000h–FFFFFh` (offset `0h–3FFFFh`). 86Box's `bios_load_linear` can map a 256 KiB image at `C0000h`.
- **CPU reset vector** at flash offset `3FFF0h`: `EA 5B E0 00 F0`, a far jump to `F000:E05B` (physical `FE05Bh`, file offset `3E05Bh`). This target is populated and disassembles as 16-bit x86 startup code.
- **First startup I/O** at file offset `3E05Bh`: `mov al,0ACh; out 22h,al; in al,80h; mov al,5Bh; out 24h,al`. The existing `opti55x.c` handles port `22h/24h` but currently **has no write handler for index ACh** (only its default case). Determine the actual Viper-M register behavior before changing global chipset emulation.
- **Additional early boot I/O:** writes zeros to `0480h–048Fh` and writes `F3h` to `02A0h` before the next stage. The meaning/required emulation of these writes is not yet confirmed.
- **Firmware modules:** `SSFTBIOS` strings at offsets `0EC02h`, `193B9h`, `3EF65h`; `XTIDE` references at `0C5EBh`, `2910Eh`, `2BBEBh`, `3FF05h`.
- **Embedded Cirrus video firmware:** `CVGA` module marker at `30002h`; `GD7543` identification text at `30046h` with nearby text reading `BIOS Version 1.1`. This is evidence that the machine firmware embeds Cirrus video support, but **does not** mean 86Box's GD54xx device implements GD7543 hardware.
- **Other ROM signatures:** `55 AA` at offsets `2C000h` (length byte 16 = 8 KiB) and `2F000h` (length byte 8 = 4 KiB). Interpret embedded ROM/module boundaries cautiously; not every 55AA string denotes an externally mapped PCI option ROM.

### Additional graphics driver evidence

The user also supplied a Cirrus GD7543 driver bundle containing 1990s DOS, Windows 3.x, Windows 95/98, NT, and OS/2 drivers. Its Windows 95 `754X.INF` explicitly matches PCI hardware ID **`PCI\\VEN_1013&DEV_00AC`** to the Cirrus 754X driver. Use that ID as a testable lead when implementing PCI graphics; verify against real LTE PCI configuration data rather than treating a generic driver bundle as definitive evidence of the LTE's own PCI device ID. Do not commit the third-party driver binaries.

**State:** The firmware has been validated *statically*, not booted. No POST, video output, or working operating-system installation can be claimed yet. Windows build CI is still needed for the source branch.

## Live test: black display / no POST values (2026-12-30)

The user's first Windows x64 test boots the experimental machine in 86Box 7.0 with a PCI Cirrus GD5434 diagnostic graphics card, but the emulator reports **No signal** and **POST: -- --**.

**Important new diagnosis:** `src/device/postcard.c` sends all machines whose names contain ` Compaq ` (except Presario/ProSignia) to the old ISA Compaq diagnostic port **84h**. The supplied LTE 5400 firmware's startup code (reset jump `F000:E05B`, with subsequent byte sequence `B0 A0 E6 80 B0 A2 E6 80`) writes POST progress codes to **80h**. Thus the `-- --` display cannot, by itself, prove CPU execution failed; the emulator was simply monitoring the wrong diagnostic port.

The LTE 5400 is now special-cased to port **80h** without changing the 84h behavior of other Compaq models. **This is diagnostic instrumentation, not a BIOS POST fix.** After a newly compiled Windows x64 build is installed, check whether the POST display advances to hex values. If it does, report the codes; if it does not, focus on early ROM execution / OPTi Viper-M shadow mapping. Even if POST advances, an inactive VGA signal may remain until GD7543 / firmware initialization is emulated.

## Bring-up tasks

- [x] Create separate development branch from synchronized `version/next`.
- [x] Record family model/board matrix and identify existing chipset/PCMCIA code.
- [x] Identify a third-party modified 256 KiB flat ROM research image and published checksums; add a local verification probe.
- [x] Hash-check the provided flat image; decode its F000:E05B reset vector, OPTi port writes and embedded modules.
- [ ] Obtain verified, lawfully usable, **unmodified** Compaq LTE BIOS image(s) for accurate upstream work; record revision, size, checksums, board compatibility.
- [ ] Determine actual PCI topology and OPTi 602A vs 55x register ownership using firmware traces or real hardware dumps.
- [x] Add **experimental** LTE 5400 BIOS-loader/OPTi Viper scaffold in `src/machine/m_at_lte5000.c` and register it behind availability of a user-supplied 256 KiB ROM; functional POST has **not** been demonstrated.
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


## Diagnostic FDC substitution after BB/C5 test (2026-12-30)

The user's floppy menu confirms `LTE5400_POST_Diagnostic_1440K.img` is mounted in drive A:, but POST remains `BB C5`. Static ROM disassembly shows that after writing `BB`, the boot path attempts an INT 13h floppy-sector read and, on carry/error, retries without a new POST code. This is **consistent with** a floppy read failure but doesn't uniquely diagnose the cause (firmware interrupt vectors, initialization, controllers, media, and video ROM handling remain possibilities).

The original machine scaffold used `fdc37c6xx_device` (`FDC37C665`), an **SMC Super I/O** chip that doesn't match the real LTE's **National Semiconductor PC87334**. For controlled troubleshooting, commit `02810207f229` substitutes the **generic 86Box AT FDC** when the machine uses its internal floppy-controller setting. This is deliberately provisional and intended to isolate one compatibility issue, **not** to claim that the PC87334 has been emulated.

**Retest:** install a Windows x64 development build containing `02810207f229` (or later), keep the same modified BIOS and diagnostic floppy mounted, hard-reset the LTE VM, and report the POST numbers. The diagnostic floppy writes `BD` to port 80h if successfully entered; `BD BC` would indicate progress past the read. `BB C5` again would mean this substitution was insufficient, and the next step should be tracing the BIOS's INT 13h vector, error status, and video-option-ROM entry.

## Second test: still BB C5 after generic AT FDC (2026-12-30)

The user tested the newly compiled Windows x64 build containing the standard AT floppy-controller substitution with the custom diagnostic image mounted. The display remains **No signal** and the 86Box POST card remains **BB C5**. Thus the FDC substitution is **not sufficient**; don't infer that the disk image was invalid, the CPU has stopped, or that no guest I/O is occurring.

**Two concrete findings from code and firmware:**

1. The LTE machine reserved PCI slot 10h as `PCI_CARD_VIDEO` but had **no normal PCI slot**. 86Box's external PCI GD5434 device registers using `PCI_ADD_NORMAL`, while the onboard-video slot requires `PCI_ADD_VIDEO`; consequently the selected substitute card could not be assigned to that slot. The development branch now registers a **temporary** `PCI_CARD_NORMAL` slot at 11h for the test GD5434. Real LTE 5400 PCI wiring/onboard GD7543 remains unimplemented; do not treat the test expansion slot as historically accurate.
2. The supplied 256 KiB ROM's **BB** routine (`FE00:028E`, file offset `3E28Eh`) sets an INT 13h handler pointing into the ROM (`FE00:13E9`, file offset `3F3E9h`) before attempting to read floppy sector 1. This is a dedicated low-level floppy controller routine, not proof that a normal POST BIOS disk service has initialized. It directly operates FDC ports `03F2h/03F4h/03F5h/03F7h` and may be part of the firmware recovery/flashing path. Its repeated failure could depend on FDC/PIC/DMA/BIOS status or an earlier ROM-loader failure; **the root cause has not been established**.

**Instrumented next build:** The LTE-only source now adds bounded passive I/O probes for OPTi ports `22h-24h` and FDC ports `3F0h-3F7h`. Probe reads return `FFh`, which 86Box combines via AND and therefore does not modify the real device's read result; writes reach both handlers unchanged. Logs are capped at 32 FDC reads, 96 FDC writes, 16 OPTi reads, and 64 OPTi writes per machine start. These are **experimental debug probes**, not permanent machine emulation.

**Retest procedure:** Build the new Windows x64 Qt6 version, keep the same verified BIOS and mounted diagnostic floppy, hard-reset, and report whether the monitor signal becomes active or POST progresses. For deeper analysis, use **Action → Toggle on-screen display → Show Log** and provide the entries beginning `LTE5400 FDC:` / `LTE5400 OPTi:`; alternatively start 86Box with its `-L`/`--logfile` option to save the trace. A missing FDC trace indicates the firmware may be looping before reaching the read; command writes without successful read suggest FDC/DMA/IRQ/drive troubleshooting.

Do not force a guessed success code into the POST card or patch the ROM to bypass errors; we need to establish what hardware the BIOS actually expects.

## FDC motor-A disabled: decoded result-byte trace (2026-12-30)

The next logfile from the user (2026-12-30 17:47:20) has actual FDC return values, not just I/O addresses.

**Confirmed sequence:**
- The guest repeatedly writes `3Ch` to digital output port `03F2h`; the FDC internal DOR is actually **`2Ch`**. In an AT floppy controller, `3Ch` requests both motors A and B, while `2Ch` has motor A's `10h` bit cleared.
- 86Box's `fdc_write()` **intentionally strips motor-enable bits when `fdd_get_flags(drv)` is zero** (no configured drive on that FDC physical unit). Therefore this discrepancy strongly suggests drive A is mapped to an unavailable drive. This may be a mismatch in A/B configuration, an unexpected `fdc->bus` allocation, or a controller drive-swap state. Do not force the bit on without establishing which.
- The first RECALIBRATE returns `ST0=70h`, which matches the FDC's failure path when the selected drive is missing or the motor isn't on. The SEEK operation subsequently reports `ST0=20h`, but this is not proof the drive is functional (86Box intentionally reports success for some failed SEEK scenarios).
- The BIOS sends `4Ah 00h` (MFM READ ID, physical drive unit 0), then reads Main Status Register `03F4h` **more than 131,000 times**. It stays `70h` (request-for-master bit 7 is clear), with no result bytes returned. This is a *stalled Read ID command*, not a completed read showing disk-format failure. Consequently the code never reaches the diagnostic floppy boot sector or emits POST `BC`.
- The user previously mounted the proper diagnostic image. This is primarily a drive/controller mapping question, not a reason to replace the floppy image.

**Next instrumented source change:** LTE-only FDC logs now print the controller's `bus`, `swap` state, current FDC selection, both globally configured floppy types/flags/media paths, the controller's actual unit-A/B types/flags, and both requested and effective DOR/motor states. This observation does **not** change floppy timing, motor bits, or other hardware behavior. After compiling, launch the VM and share the first `LTE5400 FDC MAP:` and `LTE5400 FDC MOTOR:` lines. If controller unit A has type 0 while global A is configured, investigate bus ownership; if global A is type 0 and B is configured, move the 1.44 MB drive definition into floppy drive A in VM Settings.

## Readable FDC diagnostics from real LTE 5400 log (2026-12-30)

The user launched `86Box-LTE5400.exe` with the `-L` logging option and supplied the captured output. This proves the guest is doing real I/O and the floppy controller receives commands; the monitor still reports `No signal` and the most recent POST values remain `BB C5`.

**Observed guest I/O:**
- OPTi chipset setup writes index `ACh`/value `5Bh` at ports `22h`/`24h`, then numerous 55x register writes. The trace includes several reads from `24h`; the previous logger does not record returned register values.
- FDC Digital Output Register `3F2h`: initially `00h` (reset), then repeated `3Ch`. For a standard PC/AT FDC, `3Ch` enables the controller, IRQ/DMA, and **both drive A and drive B motors** while selecting drive 0. **It does not indicate motor A is off.** The LTE's original electrical wiring remains unknown.
- FDC `3F7h = 00h` configures the normal 500 kbit/s transfer rate; the 1.44 MB diagnostic image is appropriate for that rate.
- FDC command/data `3F5h` writes `08` (SENSE INTERRUPT), `03 B0 01` (SPECIFY), `07 00` (RECALIBRATE drive 0), `0F 00 00` (SEEK drive 0), and finally `4A 00` (**MFM READ ID** on unit 0).
- The provided trace stops after the READ ID parameters. It records only port addresses for reads and caps captured reads at 32, so **it does not tell us whether the controller returned an error, a valid ID, or remained busy**. It does *not* yet demonstrate a sector-read command, completion, or transfer to the diagnostic boot sector.

**Next investigation:** Added bounded instrumentation directly to `src/floppy/fdc_common_upd765.c`, conditional on the experimental LTE machine, to log the *actual returned bytes* from the Main Status Register `3F4h` and Data Register `3F5h`. It logs early polls, status transitions, and limited later samples without changing device responses or affecting other boards. Restart with the updated Windows x64 build, same ROM and disk, then provide `LTE5400 FDC RETURN:` lines from the new logfile. In particular examine the READ ID result/status bytes before changing more hardware assumptions.

## First observed POST bring-up (2026-12-30)

User-provided screenshot: 86Box 7.0 running the experimental `[OPTi Viper] Compaq LTE 5400` profile. It reports **POST: BB C5**, an entirely black monitor, and **No signal**. The screenshot's VM configuration lists a **125 MHz Pentium OverDrive MMX**, **72 MB RAM**, **PCI Cirrus GD5434**, and no audio or hard disk.

**Interpretation:** The two hex values are the POST card's recent I/O codes, *not* evidence that the BIOS completed POST. The video device is not producing a frame. Don't assume `BB` or `C5` is a Compaq-specific fatal error without correlating with an actual Compaq firmware trace.

**ROM-disassembly follow-up (correlated with screenshot):** Verified against the user-supplied flat ROM using a 16-bit x86 disassembly (offsets below are offsets into the 256 KiB image):

- At file offset `3E1FEh`: `B0 C5; E6 80` emits POST **C5**, then `JMP 3E272h`.
- At `3E28Eh`: `B0 BB; E6 80` emits POST **BB**. The UI reports the *latest code first*; thus **POST: BB C5** is consistent with executing this startup sequence.
- Immediately after **BB**, the firmware checks `C000:0000` for the `55 AA` video-option-ROM signature and conditionally calls `C000:0003`.
- It then executes a BIOS disk read with `AH=02h, AL=01h, CH=0, CL=1, DH=0, DL=0`, reading sector 1 of floppy drive **A:** into `0000:7C00`. On CF=1 (read failure), it calls an error routine and loops back to retry without emitting a new POST code. On success it writes **BC** at `3E2C7h` and transfers control to `0000:7C80`.
- The user's VM summary shows **no hard disk** and a configured 1.44 MB floppy drive **without evidence of a mounted disk image**. A failed floppy read is therefore one *plausible* reason for code **BB** persisting. **This is not evidence that GD7543 emulation, PCI VGA option-ROM execution, or full BIOS POST works.**
- Controlled next test: mount an actual bootable 1.44 MB DOS/Windows startup floppy image in drive **A:** without changing the ROM or motherboard; reset and see whether the most recent POST code advances to **BC**, or whether anything else changes. A normal boot is **not guaranteed**: this ROM explicitly jumps to `0000:7C80`, rather than the standard boot-sector entry at `0000:7C00`.
- Note: current 86Box `bios_add()` maps the **upper** 128 KiB of a 256 KiB BIOS at `E0000h-FFFFFh` on the low bus; therefore loading the file with `bios_load_linear(..., C0000h, 262144)` doesn't necessarily mean the file's lower half is mapped as a ROM at `C0000h`. Confirm actual mapping with a trace before attributing the black display to an overlapping BIOS ROM.

**Deterministic boot-handoff test image:** `development/make_lte5400_post_floppy.py` creates a self-contained 1,474,560-byte floppy image (`LTE5400_POST_Diagnostic_1440K.img`) with a diagnostic boot sector. Both the standard `0000:7C00` entry and this ROM's nonstandard `0000:7C80` entry reach a stub that executes `CLI; MOV AL,BDh; OUT 80h,AL; HLT; JMP HLT`. If the BIOS reads the floppy and enters the stub, **POST should become BD BC** (most recent BD, previous BC) and the VM will intentionally halt without producing video. If it stays **BB C5**, investigate video-option-ROM entry and INT 13h disk initialization/read before assuming CPU/BIOS startup failure. This floppy is a *test tool*, **not** a DOS boot disk or Compaq ROM, and contains no third-party code. SHA-256 for the generated image: `f468a43d34ea8bb7d3734b3cdebbec1844f987504c7a9d15c2ef4a2c4f3e2530`.

**Critical investigation:** `machine_at_compaq_lte5400_init()` currently calls `bios_load_linear(LTE5400_BIOS, 0x000c0000, 262144, 0)`. This loads BIOS contents across `C0000-FFFFF`, the conventional VGA option-ROM area. The LTE's actual flash, shadow and ROM overlay controls are hardware-specific; verify where firmware and the video BIOS should be decoded. The Bachler LTE BIOS reverse-engineering notes explicitly describe unusual OPTi ROM/RAM mapping and a phase-two BIOS that scans option ROMs. Do not blindly move the BIOS base or replace the video device without testing reset-vector behavior.

**Controlled next tests:**
1. In the VM configuration use the correct **Pentium 150 MHz** for LTE 5400 rather than the 125 MHz MMX OverDrive substitute, to reduce CPU-related variables.
2. Preserve the same BIOS file while testing video initialization and check whether the GD5434's ROM appears on the guest bus at C0000 and whether the system BIOS mistakenly claims that range.
3. Capture `86Box.log` or instrument the first 100 POST port writes and PCI config accesses (especially video, chipset shadow registers, KBC/EC). Record whether POST codes advance after `BB C5`.
4. Test a real dump / validate hash and contents of the modified flat 256 KiB BIOS. Document any VGA-specific firmware module or compressed block used by the stock laptop.
5. Prioritize GD754x and actual 80C51SL notebook controller support once memory mapping is verified. The GD5434 is a provisional stand-in, not the actual LTE 5400 video controller.

References: [86Box POST and no-signal semantics](https://86box.readthedocs.io/en/latest/usage/statusbar.html), [Bachler LTE 5000 BIOS reverse engineering](https://www.bachler.se/lte5000xtide/).
