/*
 * blink_all.c
 * Flash all eight LEDs on PORTB: on for 250 ms, off for 250 ms.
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
        PORTB = 0xFF;      /* every pin high: LEDs on  */
        _delay_ms(250);
        PORTB = 0x00;      /* every pin low:  LEDs off */
        _delay_ms(250);
    }

    return 0;
}
