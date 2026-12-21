/*
 * count_0_9.c
 * Count 0 to 9 on a common-cathode seven-segment display, half a second
 * per digit, for ever. Segments A to G are wired to PB0 to PB6.
 */

/* Includes and definitions */
#define F_CPU 1000000UL   /* 1 MHz: the ATtiny2313's factory clock setting */
#include <avr/io.h>
#include <util/delay.h>

/* Bit 0 = segment A ... bit 6 = segment G; a 1 lights the segment. */
static const uint8_t DIGITS[] = {
    0b00111111,   /* 0: A B C D E F   */
    0b00000110,   /* 1: B C           */
    0b01011011,   /* 2: A B D E G     */
    0b01001111,   /* 3: A B C D G     */
    0b01100110,   /* 4: B C F G       */
    0b01101101,   /* 5: A C D F G     */
    0b01111101,   /* 6: A C D E F G   */
    0b00000111,   /* 7: A B C         */
    0b01111111,   /* 8: A B C D E F G */
    0b01101111,   /* 9: A B C D F G   */
};

int main(void)
{
    /* Configuration: all eight PORTB pins are outputs */
    DDRB = 0b11111111;

    /* Application */
    while (1)
    {
        for (uint8_t d = 0; d < sizeof DIGITS; d++)
        {
            PORTB = DIGITS[d];
            _delay_ms(500);
        }
    }

    return 0;
}
