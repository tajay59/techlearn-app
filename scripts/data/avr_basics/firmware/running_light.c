/*
 * running_light.c
 * One lit LED runs from PB0 to PB7 and back again, for ever.
 */

/* Includes and definitions */
#define F_CPU 1000000UL   /* 1 MHz: the ATtiny2313's factory clock setting */
#include <avr/io.h>
#include <util/delay.h>

#define STEP_MS 100       /* how long each LED stays lit */

int main(void)
{
    /* Configuration: all eight PORTB pins are outputs */
    DDRB = 0b11111111;

    /* Application */
    while (1)
    {
        /* Out: PB0, PB1, ... PB7 */
        for (uint8_t i = 0; i < 8; i++)
        {
            PORTB = (1 << i);
            _delay_ms(STEP_MS);
        }
        /* Back: PB6, PB5, ... PB1 (the ends are not lit twice) */
        for (uint8_t i = 6; i > 0; i--)
        {
            PORTB = (1 << i);
            _delay_ms(STEP_MS);
        }
    }

    return 0;
}
