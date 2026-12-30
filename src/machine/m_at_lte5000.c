/*
 * 86Box - Compaq LTE 5000 series (experimental board bring-up).
 *
 * This is a deliberately minimal BIOS execution harness, NOT a validated
 * emulation of the LTE 5400 motherboard.  The goal is to expose the original
 * 256 KiB Compaq ROM to 86Box's CPU and collect POST traces for development.
 *
 * Missing: board-specific PCI topology, GD7543 LCD controller, National
 * PC87334, keyboard/embedded-controller commands, ESS audio, and flash
 * hardware details.  Do not claim hardware compatibility or upstream this
 * profile without real-firmware boot testing.
 */
#include <stdint.h>
#include <86box/86box.h>
#include <86box/mem.h>    /* mem_mapping_t used by rom.h and flash.h */
#include <86box/timer.h>  /* pc_timer_t used by fdc.h */
#include <86box/device.h>
#include <86box/machine.h>
#include <86box/rom.h>
#include <86box/pci.h>
#include <86box/chipset.h>
#include <86box/keyboard.h>
#include <86box/fdc.h>
#include <86box/fdc_ext.h>  /* fdc_current and FDC_INTERNAL */
#include <86box/sio.h>
#include <86box/pcmcia.h>
#include <86box/flash.h>

/* The Bachler research image is a patched, 256 KiB flat firmware image.
 * The image itself is intentionally not part of this source repository.
 * This path is local/user-provided and is NOT part of the official ROM pack.
 */
#define LTE5400_BIOS "roms/machines/lte5400/lte5000-xtide-flat-rom.bin"

int
machine_at_compaq_lte5400_init(const machine_t *model)
{
    int ret = bios_load_linear(LTE5400_BIOS, 0x000c0000, 262144, 0);

    if (bios_only || !ret)
        return ret;

    machine_at_common_init(model);

    /* The exact Compaq motherboard slot wiring still needs a PCI dump.
     * This provisional map resembles the 86Box OPTi Viper Rhino 8 board.
     */
    pci_init(PCI_CONFIG_TYPE_1);
    pci_register_slot(0x00, PCI_CARD_NORTHBRIDGE, 0, 0, 0, 0);
    pci_register_slot(0x01, PCI_CARD_SOUTHBRIDGE, 0, 0, 0, 0);
    pci_register_slot(0x10, PCI_CARD_VIDEO, 1, 0, 0, 0);
    /* Diagnostic expansion slot for a user-selected PCI VGA card.
     * The real LTE uses onboard GD7543 graphics, which is not implemented.
     * Generic cards register as PCI_ADD_NORMAL and cannot occupy a
     * PCI_CARD_VIDEO onboard-only slot. This is NOT physical LTE wiring.
     */
    pci_register_slot(0x11, PCI_CARD_NORMAL, 2, 3, 4, 1);
    pci_register_slot(0x14, PCI_CARD_IDE, 2, 0, 0, 0);

    device_add(&opti55x_device);

    /* The real LTE uses a Compaq-specific 80C51SL controller and a
     * National PC87334 Super I/O. The generic KBC remains a placeholder.
     */
    device_add_params(machine_get_kbc_device(machine),
                      (void *) model->kbc_params);

    /* TEMPORARY DIAGNOSTIC: remove the unrelated SMC FDC37C665 Super I/O
     * substitution and use 86Box's standard AT floppy controller instead.
     * The BIOS currently reaches POST BB then retries an INT 13h floppy
     * read without reaching the boot-sector diagnostic. This isolates
     * floppy-controller compatibility as one possible blocker; it is NOT
     * an emulation of the LTE's National PC87334 and must be revisited.
     */
    if (fdc_current[0] == FDC_INTERNAL)
        device_add(&fdc_at_device);

    /* The LTE uses an onboard ISA CL-PD6722. Respect the selected PC Card
     * controller setting, as in other notebook-specific machine profiles.
     */
    if (pcmcia_controller_type == PCMCIA_CONTROLLER_INTERNAL)
        device_add(machine_get_pcmcia_device(machine));

    /* The real system's 256 KiB flash part/aliases still need checking. */
    return ret;
}
