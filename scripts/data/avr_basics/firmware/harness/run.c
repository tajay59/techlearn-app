/*
 * Run an ATtiny2313 program in simavr and log every change on PORTB.
 *
 *   run <file.elf> <run_ms> [D<pin>:<press_ms>:<release_ms> ...]
 *
 * Each D<pin> argument holds that PORTD pin low (button pressed) from
 * press_ms to release_ms; otherwise it is held high, as the internal
 * pull-up does with the button open. Also prints DDRB, DDRD and PORTD at
 * the end, so a test can check the pull-ups were switched on.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "simavr/sim_avr.h"
#include "simavr/sim_elf.h"
#include "simavr/avr_ioport.h"

static avr_t *avr;

static double now_ms(void)
{
    return avr->cycle * 1000.0 / avr->frequency;
}

static void portb_changed(struct avr_irq_t *irq, uint32_t value, void *param)
{
    (void)irq; (void)param;
    char bits[9];
    for (int i = 0; i < 8; i++)
        bits[i] = (value & (0x80 >> i)) ? '1' : '0';
    bits[8] = 0;
    printf("%10.2f ms  PORTB=%s (0x%02X)\n", now_ms(), bits, value & 0xFF);
}

typedef struct { int pin; double press, release; int state; } button_t;

int main(int argc, char **argv)
{
    if (argc < 3) {
        fprintf(stderr, "usage: %s file.elf run_ms [D<pin>:<press_ms>:<release_ms> ...]\n", argv[0]);
        return 2;
    }
    elf_firmware_t fw = {0};
    if (elf_read_firmware(argv[1], &fw)) {
        fprintf(stderr, "cannot read %s\n", argv[1]);
        return 1;
    }
    avr = avr_make_mcu_by_name("attiny2313");
    if (!avr) return 1;
    avr_init(avr);
    avr->frequency = 1000000;   /* the chip's factory clock */
    avr->log = LOG_ERROR;
    avr_load_firmware(avr, &fw);

    double run_ms = atof(argv[2]);
    int nb = argc - 3;
    button_t *b = calloc(nb > 0 ? nb : 1, sizeof *b);
    for (int i = 0; i < nb; i++) {
        if (sscanf(argv[3 + i], "D%d:%lf:%lf", &b[i].pin, &b[i].press, &b[i].release) != 3) {
            fprintf(stderr, "bad button %s\n", argv[3 + i]);
            return 2;
        }
        b[i].state = 1;
        avr_raise_irq(avr_io_getirq(avr, AVR_IOCTL_IOPORT_GETIRQ('D'), b[i].pin), 1);
    }

    avr_irq_register_notify(avr_io_getirq(avr, AVR_IOCTL_IOPORT_GETIRQ('B'), IOPORT_IRQ_PIN_ALL),
                            portb_changed, NULL);

    while (now_ms() < run_ms) {
        for (int i = 0; i < nb; i++) {
            double t = now_ms();
            int want = (t >= b[i].press && t < b[i].release) ? 0 : 1;
            if (want != b[i].state) {
                b[i].state = want;
                printf("%10.2f ms  PD%d %s\n", t, b[i].pin, want ? "released" : "pressed");
                avr_raise_irq(avr_io_getirq(avr, AVR_IOCTL_IOPORT_GETIRQ('D'), b[i].pin), want);
            }
        }
        int st = avr_run(avr);
        if (st == cpu_Done || st == cpu_Crashed) {
            printf("cpu stopped (%d) at %.2f ms\n", st, now_ms());
            break;
        }
    }
    /* I/O addresses + 0x20 = data space addresses */
    printf("end  DDRB=0x%02X DDRD=0x%02X PORTD=0x%02X\n",
           avr->data[0x37], avr->data[0x31], avr->data[0x32]);
    return 0;
}
