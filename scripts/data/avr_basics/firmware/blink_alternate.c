/*
 * blink_alternate.c
 * Light every other LED, then swap: PB7, PB5, PB3, PB1 take turns with
 * PB6, PB4, PB2, PB0.
 */

/* Includes and definitions */
#define F_CPU 1000000UL   /* 1 MHz: the ATtiny2313's factory clock setting */
#include <avr/io.h>
#include <util/delay.h>

int main(void)
{
    /* Configuration: all eight PORTB pins are outputs */
    DDRB = 0b11111111;

    /* Application */
    while (1)
    {
        PORTB = 0b10101010;   /* 0xAA: PB7, PB5, PB3, PB1 on */
        _delay_ms(250);
        PORTB = 0b01010101;   /* 0x55: PB6, PB4, PB2, PB0 on */
        _delay_ms(250);
    }

    return 0;
}
