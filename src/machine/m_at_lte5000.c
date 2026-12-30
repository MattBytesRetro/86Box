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
    pci_register_slot(0x14, PCI_CARD_IDE, 2, 0, 0, 0);

    device_add(&opti55x_device);

    /* Provisional keyboard and Super I/O substitutions for firmware
     * tracing, not replacements for Compaq's 80C51SL and PC87334.
     */
    device_add_params(machine_get_kbc_device(machine),
                      (void *) model->kbc_params);
    device_add_params(&fdc37c6xx_device, (void *) FDC37C665);

    /* The LTE uses an onboard ISA CL-PD6722. Respect the selected PC Card
     * controller setting, as in other notebook-specific machine profiles.
     */
    if (pcmcia_controller_type == PCMCIA_CONTROLLER_INTERNAL)
        device_add(machine_get_pcmcia_device(machine));

    /* The real system's 256 KiB flash part/aliases still need checking. */
    return ret;
}
