/*
 * buttons.c
 * Two push buttons choose what the eight LEDs on PORTB do.
 *   No button pressed:          all LEDs stay on.
 *   Button on PD2 pressed:      all LEDs flash five times.
 *   Button on PD3 pressed:      the light runs back and forth five times.
 * Each button connects its pin to ground; the internal pull-ups hold the
 * pins high while the buttons are open.
 */

/* Includes and definitions */
#define F_CPU 1000000UL   /* 1 MHz: the ATtiny2313's factory clock setting */
#include <avr/io.h>
#include <util/delay.h>

#define STEP_MS 100

static void flash_all(uint8_t times)
{
    for (uint8_t n = 0; n < times; n++)
    {
        PORTB = 0xFF;
        _delay_ms(250);
        PORTB = 0x00;
        _delay_ms(250);
    }
}

static void run_back_and_forth(uint8_t times)
{
    for (uint8_t n = 0; n < times; n++)
    {
        for (uint8_t i = 0; i < 8; i++)        /* out: PB0 to PB7 */
        {
            PORTB = (1 << i);
            _delay_ms(STEP_MS);
        }
        for (uint8_t i = 6; i > 0; i--)        /* back: PB6 to PB1 */
        {
            PORTB = (1 << i);
            _delay_ms(STEP_MS);
        }
    }
    PORTB = 0x01;                              /* finish where it started */
    _delay_ms(STEP_MS);
}

int main(void)
{
    /* Configuration */
    DDRB = 0b11111111;                         /* PORTB: all outputs        */
    DDRD &= ~((1 << DDD2) | (1 << DDD3));      /* PD2, PD3: inputs          */
    PORTD |= (1 << PD2) | (1 << PD3);          /* ...with pull-ups switched on */

    /* Application */
    while (1)
    {
        if (!(PIND & (1 << PIND2)))            /* PD2 reads 0: pressed */
        {
            flash_all(5);
        }
        else if (!(PIND & (1 << PIND3)))       /* PD3 reads 0: pressed */
        {
            run_back_and_forth(5);
        }
        else
        {
            PORTB = 0xFF;                      /* nothing pressed: all on */
        }
    }

    return 0;
}
