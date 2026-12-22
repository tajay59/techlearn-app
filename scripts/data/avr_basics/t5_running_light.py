"""Tutorial 5: a running light (source: activity 5).

Fixes from the source: F_CPU was 8 MHz on a chip that runs at 1 MHz from the
factory; the author header and the demonstrator check are dropped. The source
only set the task; this tutorial teaches the for loop, the shift operator and
uint8_t first, so a self-study reader can write it.
"""

from blocks import Page

META = {
    "key": "t5",
    "title": "A Running Light in Embedded C",
    "subtitle": "Use a for loop and the shift operator to send one lit LED back and forth",
    "description": "Write an embedded C program that makes one lit LED run back and forth along eight LEDs on "
    "an ATtiny2313, using a for loop, the << shift operator and uint8_t. Then find out why a "
    "loop that counts down to zero can run for ever.",
    "category": "Microcontrollers",
    "difficulty": "beginner",
    "minutes": 45,
    "tags": [
        "AVR",
        "ATtiny2313",
        "embedded C",
        "LED",
        "for loop",
        "bit shift",
        "uint8_t",
    ],
}

STARTER = """
/*
 * running_light.c
 * One lit LED runs from PB0 to PB7 and back again, for ever.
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
        /* your code here */
    }

    return 0;
}
"""


def build() -> Page:
    pg = Page(META["key"])
    pg.p("""
        The blink program switches all eight LEDs together. In this tutorial you make them take turns: one lit
        LED runs from one end of the row to the other and back again, over and over. You could write that as
        fourteen pairs of lines, one pair per step, but a loop does it in a few lines. Along the way you meet
        three pieces of C that almost every microcontroller program uses: the `for` loop, the shift operator
        `<<` and the type `uint8_t`.
    """)
    pg.callout(
        "note",
        "Before you start",
        """
        You need the LED circuit from [Build an LED Array and Program an ATtiny2313]({{t4}}), and to know how
        to build a program and write it to the chip. No new wiring is needed.
    """,
        3,
    )

    # ── The pattern ─────────────────────────────────────────────────────────
    pg.section("The pattern as numbers")
    pg.p("""
        Only one LED is lit at a time, so each step of the pattern is a byte with a single 1 in it. On the way
        out the 1 moves from bit 0 to bit 7, one place per step:
    """)
    pg.table(
        ["Step", "LED on", "PORTB (binary)", "Hex"],
        [
            ["1", "PB0", "`0b00000001`", "`0x01`"],
            ["2", "PB1", "`0b00000010`", "`0x02`"],
            ["3", "PB2", "`0b00000100`", "`0x04`"],
            ["4", "PB3", "`0b00001000`", "`0x08`"],
            ["5", "PB4", "`0b00010000`", "`0x10`"],
            ["6", "PB5", "`0b00100000`", "`0x20`"],
            ["7", "PB6", "`0b01000000`", "`0x40`"],
            ["8", "PB7", "`0b10000000`", "`0x80`"],
        ],
        caption="The way out. The way back is the same values in reverse.",
        compact=True,
    )
    pg.p("""
        On the way back the 1 moves down again: PB6, PB5 and so on to PB1. PB7 and PB0 are left out of the
        way back, because they are already lit at the turn and at the start of the next round. Lighting them
        twice would make the light pause at each end. So one full round is 8 steps out and 6 back:
        **14 steps**.
    """)

    # ── Three tools ─────────────────────────────────────────────────────────
    pg.section("Three tools from C")
    pg.heading("The shift operator <<")
    pg.p("""
        `1 << i` means "the number 1, with its bits moved `i` places to the left". Each place to the left
        doubles the value, so `1 << i` is a byte with a single 1 in bit `i`: exactly one step of the pattern.
    """)
    pg.code(
        """
PORTB = (1 << 0);  /* PB0 on */
PORTB = (1 << 3);  /* PB3 on */
PORTB = (1 << 7);  /* PB7 on */
""",
        filename="examples",
        line_numbers=False,
    )

    pg.heading("The for loop")
    pg.p("""
        A `for` loop repeats its body while a condition is true, and changes a counter after each pass. Its
        three parts sit in the brackets, separated by semicolons: where the counter starts, the condition to
        keep going, and how the counter changes.
    """)
    pg.code(
        """
for (uint8_t i = 0; i < 8; i++)
{
    PORTB = (1 << i);
    _delay_ms(100);
}
""",
        filename="the way out",
        line_numbers=False,
    )
    pg.p("""
        This loop runs eight times, with `i` set to 0, 1, 2 and so on up to 7. When `i` becomes 8, `i < 8`
        is false and the loop ends. Each pass lights one LED for 100 ms, so this is the whole way out.
    """)

    pg.heading("uint8_t: a byte-sized number")
    pg.p("""
        `uint8_t` is an **unsigned 8-bit integer**: a whole number from 0 to 255 that fits in one register.
        `avr/io.h` brings it in for you. An `int` would also work, but on an AVR an `int` is 16 bits, so it
        takes two registers and more instructions. For a counter that only goes to 7, a byte is enough.
    """)
    pg.callout(
        "tip",
        "Name your delays",
        """
        If the step time appears in two places, give it a name once at the top:
        `#define STEP_MS 100`. Then `_delay_ms(STEP_MS)` in both loops, and one change makes the light faster
        or slower.
    """,
        3,
    )

    # ── Exercise: write it ──────────────────────────────────────────────────
    pg.section("Your turn: write the running light")
    pg.p("""
        Start from this program and fill in the loop. You need two `for` loops inside `while (1)`: one for
        the way out (PB0 to PB7) and one for the way back (PB6 down to PB1). For the way back, start the
        counter at 6 and count down with `i--`. Build it, write it to the chip and watch the LEDs.
    """)
    pg.code(STARTER, filename="running_light.c (to complete)")
    pg.accordion(
        [
            (
                "Show solution",
                [
                    pg.child_p("""
                The first loop counts `i` up from 0 to 7, the second counts it down from 6 to 1. The condition
                `i > 0` stops the second loop before PB0, because the next round of the first loop lights it.
            """),
                    pg.child_firmware("running_light.c"),
                ],
            ),
        ]
    )

    pg.section("Check your result")
    pg.p("""
        **What you should see:** one LED at a time, running from D1 to D8 and back to D1, a tenth of a second
        per LED. One round takes 14 × 100 ms = 1.4 seconds, and the light moves at the same pace everywhere,
        ends included.
    """)
    pg.accordion(
        [
            (
                "The light pauses at each end",
                [
                    pg.child_p("""
            The way back lights PB7 or PB0 a second time. Start the second loop at 6, not 7, and stop it at 1
            with `i > 0`.
        """)
                ],
            ),
            (
                "The light only goes one way",
                [
                    pg.child_p("""
            The second loop is missing, or its condition is already false the first time it is checked, so
            its body never runs. Compare its three parts with the solution: start at 6, keep going while
            `i > 0`, count down with `i--`.
        """)
                ],
            ),
            (
                "All the LEDs come on at once",
                [
                    pg.child_p("""
            Check that you wrote `PORTB = (1 << i);` and not `PORTB |= (1 << i);`. The `|=` version sets the
            new bit but never clears the old ones, so the row fills up.
        """)
                ],
            ),
        ],
        h=4,
    )

    # ── Exercise: the loop that never ends ─────────────────────────────────
    pg.section("Your turn: the loop that never ends")
    pg.p("""
        Someone wrote the way back as a single loop from PB7 down to PB0. It compiles without an error. What
        goes wrong when it runs, and why?
    """)
    pg.code(
        """
for (uint8_t i = 7; i >= 0; i--)
{
    PORTB = (1 << i);
    _delay_ms(100);
}
""",
        filename="the way back, with a bug",
        line_numbers=False,
    )
    pg.accordion(
        [
            (
                "Show solution",
                [
                    pg.child_p("""
                `i` is unsigned, so it can never be less than 0 and `i >= 0` is **always true**. When `i` is 0
                and the loop does `i--`, the byte wraps round to 255, and the loop carries on counting down
                from there. It never ends, so the program never gets back to the way out.

                In a simulator, the light runs down to PB0 and then the row seems to freeze: PB0 stays lit for
                about 13 seconds, then every LED is dark for about 12 more, while `i` counts down from 255. Only
                then does the light run down again. C doesn't say what `1 << i` gives when `i` is that big, so
                a different compiler could show something else; the loop still never ends.

                The compiler can catch this: with extra warnings switched on (`-Wextra`, or *Extra Warnings* in
                Microchip Studio's compiler settings) it says *comparison is always true due to limited range of
                data type*. Fix it with a condition that can become false, such as the `i > 0` in the solution
                above, which stops at PB1.
            """),
                ],
            ),
        ]
    )

    pg.p("""
        **Next:** in [Reading Push Buttons: Inputs and Pull-up Resistors]({{t6}}) you add two buttons and let
        them choose between the blink and the running light.
    """)

    pg.quiz(
        "Check your understanding",
        [
            {
                "q": "What is the value of (1 << 4)?",
                "options": [
                    "4",
                    "0b00010000 (16)",
                    "0b00001111 (15)",
                    "0b01000000 (64)",
                ],
                "answer": 1,
                "place": 3,
                "why": "The 1 moves four places left, into bit 4: 2 to the power 4 = 16.",
            },
            {
                "q": "How many times does the body of for (uint8_t i = 0; i < 8; i++) run?",
                "options": ["7", "8", "9", "For ever"],
                "answer": 1,
                "place": 2,
                "why": "i takes the values 0 to 7; at 8 the condition is false.",
            },
            {
                "q": "Why does the way back light PB6 to PB1 only, not PB7 to PB0?",
                "options": [
                    "PB7 and PB0 can't be outputs",
                    "So the end LEDs aren't lit twice in a row and the light doesn't pause",
                    "To save program memory",
                    "The shift operator can't reach bit 7",
                ],
                "answer": 1,
                "why": "PB7 ends the way out and PB0 starts the next round.",
            },
            {
                "q": "What range of values can a uint8_t hold?",
                "options": ["−128 to 127", "0 to 255", "0 to 65535", "0 to 7"],
                "answer": 1,
                "place": 0,
                "why": "Unsigned, 8 bits: 2 to the power 8 = 256 values.",
            },
            {
                "q": "Why does for (uint8_t i = 7; i >= 0; i--) never end?",
                "options": [
                    "_delay_ms() blocks it",
                    "An unsigned i is always ≥ 0; after 0 it wraps round to 255",
                    "i-- adds 1",
                    "The while (1) around it restarts it",
                ],
                "answer": 1,
                "place": 3,
                "why": "The condition can never be false for an unsigned counter.",
            },
        ],
    )
    return pg
