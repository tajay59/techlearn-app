"""Tutorial 3: the parts of an embedded C program (source: activity 3).

Fixes from the source: F_CPU was 8 MHz on a chip that runs at 1 MHz from the
factory (delays would be 8 times too long); the LED question left out the
series resistors; the author header is dropped.
"""

from blocks import Page

META = {
    "key": "t3",
    "title": "Reading Your First Embedded C Program",
    "subtitle": "Take a microcontroller blink program apart, line by line",
    "description": "See how an embedded C program for an AVR microcontroller is put together: the headers, "
    "the clock setting, the one-time configuration and the loop that never ends. Then work "
    "out what the program does to the pins before you run it.",
    "category": "Microcontrollers",
    "difficulty": "beginner",
    "minutes": 30,
    "tags": ["AVR", "ATtiny2313", "embedded C", "C programming", "_delay_ms", "F_CPU"],
}


def build() -> Page:
    pg = Page(META["key"])
    pg.p("""
        A C program for a microcontroller has the same shape as any other C program: `#include` lines, a
        `main()` function, statements and loops. What is different is what it talks to. There is no screen
        or keyboard; the program reads and writes the chip's **registers**, and that changes the voltages on
        its pins. This tutorial takes one short program apart, so that you can read the programs in the rest
        of the series.
    """)
    pg.callout(
        "note",
        "Before you start",
        """
        You need the registers `DDRB` and `PORTB` from [AVR Input and Output Ports]({{t2}}), and the `0b` and
        `0x` numbers from [Binary and Hexadecimal for Microcontrollers]({{t1}}).
    """,
        3,
    )

    # ── The program ─────────────────────────────────────────────────────────
    pg.section("The program")
    pg.p("Read it through once. The rest of this tutorial explains it part by part.")
    pg.firmware("blink_all.c")

    pg.section("Part by part")
    pg.heading("Includes and definitions")
    pg.code(
        """
#define F_CPU 1000000UL
#include <avr/io.h>
#include <util/delay.h>
""",
        filename="blink_all.c, lines 7–9",
        line_numbers=False,
    )
    pg.p(
        """
        - `F_CPU` tells the delay functions how fast the chip's clock runs, in hertz. `UL` makes the number an
          *unsigned long*, big enough for millions. It must come **before** `util/delay.h`, which reads it.
        - `avr/io.h` defines the register names, such as `DDRB` and `PORTB`, for the chip you compile for. That
          is why you can write `PORTB = 0xFF;` as if `PORTB` were a variable.
        - `util/delay.h` provides `_delay_ms()` and `_delay_us()`, which wait for a number of milliseconds or
          microseconds by counting clock cycles.
    """,
        h=6,
    )
    pg.callout(
        "important",
        "F_CPU must match the real clock",
        """
        The delay functions don't measure time; they count clock cycles and use `F_CPU` to work out how many
        make a millisecond. A new ATtiny2313 runs at **1 MHz** (its 8 MHz oscillator divided by 8, set at the
        factory), so `F_CPU` is `1000000UL`. With `8000000UL` on a 1 MHz chip, every delay would last
        eight times longer than written.
    """,
        4,
    )

    pg.heading("Configuration")
    pg.code(
        """
DDRB = 0b11111111;
""",
        filename="blink_all.c, line 14",
        line_numbers=False,
    )
    pg.p("""
        Code at the top of `main()` runs **once**, after the chip is switched on or reset. This line sets
        every bit of `DDRB` to 1, which makes all eight pins of port B outputs. Programs set up their pins
        here, before they start work.
    """)

    pg.heading("Application: the endless loop")
    pg.code(
        """
while (1)
{
    PORTB = 0xFF;
    _delay_ms(250);
    PORTB = 0x00;
    _delay_ms(250);
}
""",
        filename="blink_all.c, lines 17–23",
        line_numbers=False,
    )
    pg.p("""
        `while (1)` repeats for ever, because 1 is always true. On a computer, a program ends and hands
        control back to the operating system. A microcontroller has no operating system: the program **is**
        everything the chip does, so it must never finish. The `return 0;` after the loop is never reached;
        it is there only because C expects `main()` to return a value.
    """)

    # ── Exercises ───────────────────────────────────────────────────────────
    pg.section("Your turn: pin directions")
    pg.p("""
        Once the configuration line has run, which pins of port B are inputs and which are outputs? Write
        IN or OUT for each pin from PB7 to PB0.
    """)
    pg.accordion(
        [
            (
                "Show solution",
                [
                    pg.child_bits(
                        "1111 1111",
                        "DDRB after the configuration line, bit 7 on the left",
                    ),
                    pg.child_p("""
                `DDRB = 0b11111111` has a 1 in every bit, and a 1 in `DDRB` makes that pin an output, so all
                eight are **OUT**: PB7, PB6, PB5, PB4, PB3, PB2, PB1 and PB0.
            """),
                ],
            ),
        ]
    )

    pg.section("Your turn: what happens on the pins?")
    pg.p("""
        Describe what the loop does to the eight pins of port B. How long is each pin high, how long low, and
        how many times a second does the pattern repeat?
    """)
    pg.accordion(
        [
            (
                "Show solution",
                [
                    pg.child_p("""
                `PORTB = 0xFF` drives all eight pins high (5 V) and the program waits 250 ms. `PORTB = 0x00`
                drives them all low (0 V) and it waits another 250 ms. Then the loop starts again.

                So every pin switches between 5 V and 0 V together: high for 250 ms, low for 250 ms. One
                cycle takes 500 ms, so the pattern repeats **twice a second** (2 Hz), for as long as the chip
                has power.
            """),
                ],
            ),
        ]
    )

    pg.section("Your turn: add LEDs")
    pg.p("""
        Suppose an LED is connected to each pin of port B: its anode to the pin through a 220 Ω resistor,
        and its cathode to ground. What would you see?
    """)
    pg.accordion(
        [
            (
                "Show solution",
                [
                    pg.child_p("""
                Current flows through an LED only while its pin is high. All eight LEDs **flash together**:
                on for a quarter of a second, off for a quarter of a second, twice a second. The resistors
                limit the current, so neither the LEDs nor the pins are damaged.
            """),
                ],
            ),
        ]
    )

    pg.p("""
        **Next:** in [Build an LED Array and Program an ATtiny2313]({{t4}}) you build that circuit, put this
        program on a real chip and watch it run.
    """)

    pg.quiz(
        "Check your understanding",
        [
            {
                "q": "Why must #define F_CPU come before #include <util/delay.h>?",
                "options": [
                    "The delay functions read F_CPU when the header is included",
                    "C requires every #define to come first",
                    "F_CPU sets the chip's clock speed",
                    "It doesn't matter where it goes",
                ],
                "answer": 0,
                "why": "util/delay.h uses F_CPU to work out how many cycles make a delay.",
            },
            {
                "q": "What does #include <avr/io.h> give your program?",
                "options": [
                    "The delay functions",
                    "Names for the chip's registers, such as DDRB and PORTB",
                    "A way to print text",
                    "The main() function",
                ],
                "answer": 1,
                "why": "It defines the register names for the chip you compile for.",
            },
            {
                "q": "Why does an embedded program end with while (1)?",
                "options": [
                    "To make it run faster",
                    "There is no operating system to return to, so it must never finish",
                    "To save power",
                    "The compiler requires it",
                ],
                "answer": 1,
                "place": 3,
                "why": "The program is everything the chip does.",
            },
            {
                "q": "The chip runs at 1 MHz, but F_CPU says 8000000UL. How long does _delay_ms(250) really take?",
                "options": [
                    "About 31 ms",
                    "250 ms",
                    "About 2 seconds",
                    "It doesn't compile",
                ],
                "answer": 2,
                "why": "It counts cycles for 8 MHz, eight times too many: 8 × 250 ms = 2 s.",
            },
            {
                "q": "What does PORTB = 0x00 do when every pin of port B is an output?",
                "options": [
                    "Makes every pin an input",
                    "Drives every pin low (0 V)",
                    "Drives every pin high (5 V)",
                    "Turns on the pull-ups",
                ],
                "answer": 1,
                "why": "0x00 is a 0 in every bit, and a 0 drives an output low.",
            },
        ],
    )
    return pg
