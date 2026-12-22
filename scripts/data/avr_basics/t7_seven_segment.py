"""Tutorial 7: a seven-segment display (source: activity 7).

Fixes from the source: F_CPU was 8 MHz on a 1 MHz chip (the half-second
would have lasted 4 seconds); its Figure 7 (the table to complete) had no
segment diagram, so one is drawn (figures/segments.png); author header and
demonstrator checks dropped. Common-anode displays are covered, since "the
datasheet for your display" may describe either kind.
"""

from blocks import Page

META = {
    "key": "t7",
    "title": "Driving a Seven-Segment Display",
    "subtitle": "Work out the byte for each digit and make an ATtiny2313 count from 1 to 6",
    "description": "Connect a seven-segment display to an ATtiny2313, work out which segments make each digit "
    "and the byte that lights them, then store the patterns in an array and write a program "
    "that counts.",
    "category": "Microcontrollers",
    "difficulty": "beginner",
    "minutes": 50,
    "tags": [
        "AVR",
        "ATtiny2313",
        "embedded C",
        "seven-segment display",
        "array",
        "LED",
    ],
}

STARTER = """
/*
 * seven_segment.c
 * Count 1 to 6 on a seven-segment display, half a second per digit.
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
        A seven-segment display is eight LEDs in one package: seven bars arranged as a figure 8, and a decimal
        point. Light the right bars and it shows a digit. You find them in clocks, meters, calculators and
        microwave ovens. Port B has exactly eight pins, so one byte written to `PORTB` sets the whole display.
        In this tutorial you work out the byte for each digit and make the chip count.
    """)
    pg.callout(
        "note",
        "Before you start",
        """
        You need the circuit and the programming steps from
        [Build an LED Array and Program an ATtiny2313]({{t4}}), and the `for` loop from
        [A Running Light in Embedded C]({{t5}}).
    """,
        3,
    )

    # ── The display ─────────────────────────────────────────────────────────
    pg.section("Inside the display")
    pg.image(
        "segments.png",
        "Left: a seven-segment digit with its segments labelled A at the top, B and C "
        "down the right, D at the bottom, E and F up the left, G in the middle, and DP the decimal point. "
        "Right: the digit 2, with segments A, B, D, E and G lit",
        "Figure 1: segment names. Every display uses these letters, so the patterns you work out here fit "
        "any make.",
        h=8,
        width="420px",
    )
    pg.p("""
        The letters go clockwise from the top: **A** at the top, **B** and **C** down the right side, **D** at
        the bottom, **E** and **F** up the left side, then **G** across the middle. **DP** is the decimal point.
    """)
    pg.p("""
        Inside, each segment is an LED, and one end of every LED is joined to a shared **common** pin. Which
        end decides how you drive it:
    """)
    pg.table(
        ["Kind", "Common pin goes to", "A segment lights when its pin is"],
        [
            ["Common cathode", "Ground", "High (1)"],
            ["Common anode", "+5 V", "Low (0)"],
        ],
        caption="This tutorial uses a common-cathode display. The datasheet or the part number tells you which you have.",
    )
    pg.callout(
        "tip",
        "Find the pins with a resistor",
        """
        Pinouts differ between makes, so check your display's datasheet. On many 10-pin single digits the two
        middle pins, 3 and 8, are the common. To check, connect a common pin to ground, then touch each other
        pin in turn to +5 V **through a 220 Ω resistor**. The segment that lights tells you which pin it is.
        If nothing lights, try the common to +5 V and each pin to ground through the resistor: you have a
        common-anode display.
    """,
        4,
    )

    # ── Circuit ─────────────────────────────────────────────────────────────
    pg.section("Build the circuit")
    pg.image(
        "seven_segment.png",
        "Schematic: ATtiny2313 with PB0 to PB7 each connected through a 220 ohm "
        "resistor to segments A, B, C, D, E, F, G and DP of a common-cathode display, whose two common pins "
        "go to ground",
        "Figure 2: the display circuit. PB0 drives segment A, PB1 drives B, and so on up to PB7 for the "
        "decimal point. Select it to open it full size.",
        h=12,
    )
    pg.procedure(
        "Wire it",
        [
            (
                "Switch off",
                "Switch the supply off. Keep the chip, its power and reset wiring, and the eight 220 Ω resistors.",
            ),
            (
                "Take out the LEDs",
                "Remove the eight LEDs, so that each resistor from PB0 to PB7 ends in an empty row.",
            ),
            (
                "Place the display",
                "Push the display across the breadboard's centre gap, away from the chip, so each of its pins has a "
                "row of its own.",
            ),
            (
                "Segments",
                "Wire the resistor from PB0 (pin 12) to segment A, PB1 (pin 13) to B, and so on: PB6 (pin 18) to G and "
                "PB7 (pin 19) to DP.",
                "info",
                "Every segment needs its own resistor. One resistor in the common wire would share its current between "
                "the lit segments, so a 1 would glow brighter than an 8.",
            ),
            (
                "Common",
                "Connect the display's common pins to the ground rail (to +5 V for a common-anode display).",
            ),
        ],
    )

    # ── From segments to a byte ─────────────────────────────────────────────
    pg.section("From segments to a byte")
    pg.p("""
        Because PB0 drives A and PB7 drives DP, each bit of `PORTB` belongs to one segment:
    """)
    pg.table(
        ["7", "6", "5", "4", "3", "2", "1", "0"],
        [
            ["DP", "G", "F", "E", "D", "C", "B", "A"],
        ],
        caption="Which segment each bit of PORTB lights",
        compact=True,
    )
    pg.p("""
        To show a digit, write a 1 for each segment that should light and a 0 for the rest. The digit 2 in
        Figure 1 uses A, B, D, E and G:
    """)
    pg.bits(
        "0101 1011", "The digit 2: G, E, D, B and A are 1. Binary 0b01011011, hex 0x5B"
    )

    # ── Exercise: the table ─────────────────────────────────────────────────
    pg.section("Your turn: the digits 1 to 6")
    pg.p("""
        Copy this table and complete it. For each digit, list the segments that light (Figure 1 helps) under *Lit*, then
        write the byte in binary, bit 7 on the left, and in hex.
    """)
    pg.table(
        ["Digit", "Lit", "Binary", "Hex"],
        [
            ["1", "", "", ""],
            ["2", "ABDEG", "`0b01011011`", "`0x5B`"],
            ["3", "", "", ""],
            ["4", "", "", ""],
            ["5", "", "", ""],
            ["6", "", "", ""],
        ],
        caption="The 2 is done for you.",
        compact=True,
    )
    pg.accordion(
        [
            (
                "Show solution",
                [
                    pg.child_table(
                        ["Digit", "Lit", "Binary", "Hex"],
                        [
                            ["1", "BC", "`0b00000110`", "`0x06`"],
                            ["2", "ABDEG", "`0b01011011`", "`0x5B`"],
                            ["3", "ABCDG", "`0b01001111`", "`0x4F`"],
                            ["4", "BCFG", "`0b01100110`", "`0x66`"],
                            ["5", "ACDFG", "`0b01101101`", "`0x6D`"],
                            ["6", "ACDEFG", "`0b01111101`", "`0x7D`"],
                        ],
                        compact=True,
                    ),
                    pg.child_p("""
                The 1 uses the two right-hand segments, B and C, which are bits 1 and 2. The 6 is the 5 with E
                added: `0x6D` plus bit 4 (`0x10`) gives `0x7D`. The decimal point, bit 7, stays 0 in every digit.
            """),
                ],
            ),
        ]
    )

    # ── Arrays ──────────────────────────────────────────────────────────────
    pg.section("Store the patterns in an array")
    pg.p("""
        Six digits could be six pairs of `PORTB = ...;` and `_delay_ms(500);` lines. An **array** is neater:
        a numbered list of values with one name. Put the patterns in an array, and a `for` loop can step
        through them.
    """)
    pg.code(
        """
static const uint8_t DIGITS[] = {
    0b00000110,   /* 1 */
    0b01011011,   /* 2 */
    /* ... */
};

PORTB = DIGITS[0];  /* shows 1 */
PORTB = DIGITS[1];  /* shows 2 */
""",
        filename="arrays",
        line_numbers=False,
    )
    pg.p(
        """
        - The square brackets after `DIGITS` make it an array; the compiler counts the entries for you.
        - `DIGITS[0]` is the **first** entry: C counts from 0.
        - `const` says the values never change, and `static` keeps the name inside this file.
        - `sizeof DIGITS` is the size of the array in bytes. Each entry is one byte, so it is also the number of
          entries, and the loop keeps working if you add digits.
    """,
        h=5,
    )

    # ── Exercise: the program ───────────────────────────────────────────────
    pg.section("Your turn: count from 1 to 6")
    pg.p("""
        Write a program that shows 1, 2, 3, 4, 5 and 6, each for half a second, then starts again at 1, for
        ever. Put your six patterns from the table into an array above `main()`, and step through it with a
        `for` loop inside `while (1)`.
    """)
    pg.code(STARTER, filename="seven_segment.c (to complete)")
    pg.accordion(
        [
            (
                "Show solution",
                [
                    pg.child_p("""
                The array holds the six bytes from the table. The `for` loop writes each one to `PORTB` and waits
                500 ms; when it reaches the end, `while (1)` starts it again from the first entry.
            """),
                    pg.child_firmware("seven_segment.c"),
                ],
            ),
        ]
    )
    pg.callout(
        "note",
        "With a common-anode display",
        """
        A segment lights when its pin is **low**, so every bit must be the other way round. Keep the same table
        and write `PORTB = ~DIGITS[d];`: the `~` operator inverts every bit, so `0x06` becomes `0xF9`. The
        common pins go to +5 V.
    """,
        3,
    )

    pg.section("Check your result")
    pg.p("""
        **What you should see:** the display counts 1, 2, 3, 4, 5, 6, changing every half second, then starts
        again at 1. The decimal point stays dark. One full count takes 3 seconds.
    """)
    pg.accordion(
        [
            (
                "The digits look scrambled",
                [
                    pg.child_p("""
            Two segment wires are swapped. Write `PORTB = 0x01;` to light only A, then `0x02` for B, and so on,
            and follow each wire to the right segment.
        """)
                ],
            ),
            (
                "Nothing lights at all",
                [
                    pg.child_p("""
            Check that the common pins are connected. If they go to ground and still nothing lights, the display
            may be common anode: see the note above.
        """)
                ],
            ),
            (
                "The segments that should be dark are lit",
                [
                    pg.child_p("""
            Each digit shows as its opposite, with the decimal point on. That is a common-anode display, with
            its common at +5 V, driven with common-cathode patterns. Invert them with `~`.
        """)
                ],
            ),
        ],
        h=4,
    )

    # ── Going further ───────────────────────────────────────────────────────
    pg.section("Going further: 0 to 9")
    pg.p("""
        Extend the array to all ten digits, starting at 0, so the display counts 0 to 9. You only need the
        patterns for 0, 7, 8 and 9; the loop doesn't change, because `sizeof DIGITS` grows with the array.
    """)
    pg.accordion(
        [
            (
                "Show solution",
                [
                    pg.child_table(
                        ["Digit", "Lit", "Binary", "Hex"],
                        [
                            ["0", "ABCDEF", "`0b00111111`", "`0x3F`"],
                            ["7", "ABC", "`0b00000111`", "`0x07`"],
                            ["8", "ABCDEFG", "`0b01111111`", "`0x7F`"],
                            ["9", "ABCDFG", "`0b01101111`", "`0x6F`"],
                        ],
                        compact=True,
                    ),
                    pg.child_firmware("count_0_9.c"),
                ],
            ),
        ]
    )
    pg.p("""
        This is the last tutorial in the series. You have taken a microcontroller from numbers on paper to a
        circuit that counts. You can now set up pins, write to outputs, read buttons and store data in arrays.
        Try putting the pieces together: make S2 from [Reading Push Buttons]({{t6}}) step the display on by
        one digit each time you press it.
    """)

    pg.quiz(
        "Check your understanding",
        [
            {
                "q": "With A to G on PB0 to PB6, which byte shows the digit 1?",
                "options": ["0x01", "0x06", "0x60", "0x3F"],
                "answer": 1,
                "place": 3,
                "why": "The 1 uses segments B and C: bits 1 and 2, 0b00000110.",
            },
            {
                "q": "On a common-cathode display, where does the common pin go?",
                "options": ["+5 V", "Ground", "PB7", "RESET"],
                "answer": 1,
                "place": 2,
                "why": "The cathodes are joined; each segment lights when its anode is driven high.",
            },
            {
                "q": "Why does each segment need its own resistor?",
                "options": [
                    "So every segment gets the same current, whatever the digit",
                    "To make the display common cathode",
                    "To pull the pins up",
                    "The ATtiny2313 has no outputs without them",
                ],
                "answer": 0,
                "why": "One shared resistor would split its current between the lit segments.",
            },
            {
                "q": "DIGITS holds six patterns. Which entry is DIGITS[0]?",
                "options": [
                    "The last",
                    "The first",
                    "None: arrays start at 1",
                    "A count of the entries",
                ],
                "answer": 1,
                "why": "C numbers array entries from 0.",
            },
            {
                "q": "On a common-anode display, what does PORTB = ~0x06; do?",
                "options": [
                    "Shows 1: the pins for B and C go low and the rest high",
                    "Shows nothing",
                    "Shows 8",
                    "Lights only the decimal point",
                ],
                "answer": 0,
                "place": 3,
                "why": "~0x06 = 0xF9: B and C are 0, which lights them on a common-anode display.",
            },
        ],
    )
    return pg
