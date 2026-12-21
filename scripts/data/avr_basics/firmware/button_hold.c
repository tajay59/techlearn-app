/*
 * button_hold.c
 * The eight LEDs on PORTB light only while the button on PD2 is held down.
 */

/* Includes and definitions */
#define F_CPU 1000000UL   /* 1 MHz: the ATtiny2313's factory clock setting */
#include <avr/io.h>

int main(void)
{
    /* Configuration */
    DDRB = 0b11111111;            /* PORTB: all outputs        */
    DDRD &= ~(1 << DDD2);         /* PD2: input                */
    PORTD |= (1 << PD2);          /* ...with its pull-up on    */

    /* Application */
    while (1)
    {
        if (!(PIND & (1 << PIND2)))   /* PD2 reads 0: pressed */
        {
            PORTB = 0xFF;
        }
        else
        {
            PORTB = 0x00;
        }
    }

    return 0;
}
