"""Tutorial 6: reading push buttons (source: activity 6).

Fixes from the source: the switch labels in its Figure 5 were crossed (the
redrawn figure puts S2 on PD2 and S3 on PD3); F_CPU was 8 MHz on a 1 MHz
chip; author header and demonstrator checks dropped. The source only set the
task; this tutorial teaches pull-ups and bit masks first.
"""

from blocks import Page

META = {
    "key": "t6",
    "title": "Reading Push Buttons: Inputs and Pull-up Resistors",
    "subtitle": "Add two buttons to the LED circuit and let them choose what the LEDs do",
    "description": "Wire two push buttons to an ATtiny2313, switch on its internal pull-up resistors, and read "
    "the buttons through the PIND register. Learn to set, clear and test single bits in C, then "
    "write a program where each button starts a different LED pattern.",
    "category": "Microcontrollers",
    "difficulty": "beginner",
    "minutes": 50,
    "tags": [
        "AVR",
        "ATtiny2313",
        "embedded C",
        "push button",
        "pull-up resistor",
        "bit mask",
        "digital input",
    ],
}

STARTER = """
/*
 * buttons.c
 * Two push buttons choose what the eight LEDs on PORTB do.
 */

/* Includes and definitions */
#define F_CPU 1000000UL   /* 1 MHz: the ATtiny2313's factory clock setting */
#include <avr/io.h>
#include <util/delay.h>

int main(void)
{
    /* Configuration */
    DDRB = 0b11111111;                         /* PORTB: all outputs        */
    DDRD &= ~((1 << DDD2) | (1 << DDD3));      /* PD2, PD3: inputs          */
    PORTD |= (1 << PD2) | (1 << PD3);          /* ...with pull-ups switched on */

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
        So far every program has run the same way from the moment it starts. In this tutorial the program
        listens. You add two push buttons to the LED circuit and read them through port D, and each button
        starts a different pattern. To get there you need two new ideas: the **pull-up resistor**, which turns
        a button into a clean 0 or 1, and **bit masks**, which let a program change or test one bit of a
        register without touching the others.
    """)
    pg.callout(
        "note",
        "Before you start",
        """
        You need the LED circuit from [Build an LED Array and Program an ATtiny2313]({{t4}}), the running light
        from [A Running Light in Embedded C]({{t5}}), and the `PIN` register from
        [AVR Input and Output Ports]({{t2}}).
    """,
        3,
    )

    # ── Pull-ups ────────────────────────────────────────────────────────────
    pg.section("How a button becomes a 0 or a 1")
    pg.p("""
        A push button is just two contacts that touch while you press it. Wire one side to a pin and the other
        to ground, and pressing it pulls the pin to 0 V. But when you let go, the pin is connected to nothing
        at all. An input that is connected to nothing is **floating**: it picks up stray charge from your hand
        and nearby wires, and reads 0 or 1 at random.
    """)
    pg.p("""
        The cure is a **pull-up resistor** from the pin to 5 V. With the button open, the resistor holds the
        pin at 5 V, so it reads 1. Pressing the button connects the pin straight to ground; the resistor only
        lets a tiny current flow, so the pin goes to 0 V and reads 0. You don't need to fit the resistor
        yourself: every I/O pin of the ATtiny2313 has one built in (20 kΩ to 50 kΩ), and your program switches
        it on.
    """)
    pg.table(
        ["Button", "Pin voltage", "Bit in PIND"],
        [
            ["Not pressed", "5 V (pulled up)", "1"],
            ["Pressed", "0 V (connected to ground)", "0"],
        ],
        caption="A pressed button reads 0. This is called active low.",
    )
    pg.p("""
        As [AVR Input and Output Ports]({{t2}}) showed, a pin is an input with its pull-up on when its `DDR`
        bit is 0 and its `PORT` bit is 1. The program then reads the pin's level from the `PIN` register.
    """)

    # ── Circuit ─────────────────────────────────────────────────────────────
    pg.section("Add the buttons")
    pg.image(
        "led_array_buttons.png",
        "Schematic: the LED array circuit with two more push buttons, S2 from pin 6 "
        "(PD2) to ground and S3 from pin 7 (PD3) to ground",
        "Figure 1: the LED array with two buttons. S2 is on PD2 and S3 is on PD3; the pull-ups are inside the "
        "chip. Select it to open it full size.",
        h=12,
    )
    pg.procedure(
        "Wire it",
        [
            (
                "Switch off",
                "Switch the breadboard's supply off before you change the wiring.",
            ),
            (
                "S2 on PD2",
                "Put a push button across the breadboard's centre gap, near the chip. Connect one side of it to pin 6 "
                "(PD2) and the other side to the ground rail.",
            ),
            (
                "S3 on PD3",
                "Put a second push button beside the first. Connect one side to pin 7 (PD3) and the other side to the "
                "ground rail.",
                "tip",
                "A four-leg button joins its legs in pairs. Wire to two diagonally opposite legs: those are always on "
                "opposite sides of the switch.",
            ),
            (
                "Leave the rest",
                "The LEDs, their resistors and the reset circuit stay exactly as they are.",
            ),
        ],
    )

    # ── Bit masks ───────────────────────────────────────────────────────────
    pg.section("Set, clear and test one bit")
    pg.p("""
        `DDRB = 0b11111111;` sets every bit at once. Port D is different: its pins have other jobs, and the
        program should change only bits 2 and 3. A **mask** is a number with a 1 in each bit you care about,
        and `1 << n` makes a mask for bit `n`. Three statements then cover almost everything:
    """)
    pg.code(
        """
/* Set bit 2 to 1 */
PORTD |= (1 << PD2);

/* Clear bit 2 to 0 */
DDRD &= ~(1 << DDD2);

/* Test bit 2: is PD2 high? */
if (PIND & (1 << PIND2))
    PORTB = 0xFF;
""",
        filename="set, clear, test",
        line_numbers=False,
    )
    pg.p(
        """
        - **Set:** `|=` ORs the register with the mask `0b00000100`. Bit 2 becomes 1, and the 0s in the mask
          leave the other bits as they were.
        - **Clear:** `~` turns the mask round to `0b11111011`, and `&=` ANDs the register with it. Bit 2
          becomes 0, and the 1s leave the other bits as they were.
        - **Test:** `&` keeps only bit 2 of the register. The result is not zero if the pin is high, and zero
          if it is low.
    """,
        h=5,
    )
    pg.p("""
        `PD2`, `DDD2` and `PIND2` all equal 2; `avr/io.h` gives each register its own bit names so the code
        says what it means. Put masks together with `|` to work on two bits at once:
        `PORTD |= (1 << PD2) | (1 << PD3);` switches on both pull-ups.
    """)
    pg.p("""
        Because a pressed button reads 0, the test for "pressed" is the opposite of the bit test: `!` turns
        "not zero" into 0 and zero into 1. This program lights the LEDs only while S2 is held down:
    """)
    pg.firmware("button_hold.c")
    pg.callout(
        "tip",
        "Why the brackets matter",
        """
        In `!(PIND & (1 << PIND2))`, the outer brackets are needed. `!` binds tighter than `&`, so
        `!PIND & (1 << PIND2)` applies `!` to the whole register first, which gives 0 or 1, and that ANDed
        with `0b00000100` is always 0. The button would never seem pressed.
    """,
        3,
    )

    # ── Exercise: read PIND ─────────────────────────────────────────────────
    pg.section("Your turn: which button is pressed?")
    pg.p(
        "The program reads `PIND` and gets this value. Which button is pressed: S2, S3, both or neither?"
    )
    pg.bits("0111 0100", "PIND, bit 7 on the left")
    pg.accordion(
        [
            (
                "Show solution",
                [
                    pg.child_p("""
                Look only at bits 2 and 3; the other pins aren't connected to buttons. Bit 2 (PD2, S2) is 1,
                so S2 is **not** pressed: its pull-up holds it high. Bit 3 (PD3, S3) is 0, so **S3 is
                pressed**: it connects PD3 to ground.

                In C: `PIND & (1 << PIND3)` is 0, so `!(PIND & (1 << PIND3))` is true.
            """),
                ],
            ),
        ]
    )

    # ── Exercise: the program ───────────────────────────────────────────────
    pg.section("Your turn: two buttons, two patterns")
    pg.p(
        """
        Write a program that does this:

        - **No button pressed:** all eight LEDs stay on.
        - **S2 (PD2) pressed:** all the LEDs flash together five times.
        - **S3 (PD3) pressed:** the light runs back and forth five times, as in the running light.

        The configuration is done for you in the starter below. Inside `while (1)`, use `if`,
        `else if` and `else` to check S2, then S3. Wrap each pattern in a `for` loop that runs five times.
    """,
        h=5,
    )
    pg.code(STARTER, filename="buttons.c (to complete)")
    pg.accordion(
        [
            (
                "Show solution",
                [
                    pg.child_p("""
                This solution puts each pattern in its own function, so the loop in `main()` reads like the
                task. `flash_all(5)` flashes five times, a quarter of a second on and a quarter off.
                `run_back_and_forth(5)` is the running light inside a loop that runs five times.

                The program looks at the buttons only between patterns. A press starts a pattern, which runs
                to the end even if you let go. If you keep holding the button, the pattern starts again. If
                both buttons are pressed, S2 wins, because the `if` checks it first.
            """),
                    pg.child_firmware("buttons.c"),
                ],
            ),
        ]
    )

    pg.section("Check your result")
    pg.p("""
        **What you should see:** all eight LEDs on. Press S2 and they flash five times (2.5 seconds), then stay
        on again. Press S3 and the light runs back and forth five times (about 7 seconds), then all the LEDs
        come back on.
    """)
    pg.accordion(
        [
            (
                "The patterns start on their own",
                [
                    pg.child_p("""
            The inputs are floating: the pull-ups aren't on. Check that the program sets bits 2 and 3 of
            `PORTD` to 1, and that it uses `|=` so it doesn't clear other bits by accident.
        """)
                ],
            ),
            (
                "A button does nothing",
                [
                    pg.child_p("""
            Check that the button connects its pin to ground when pressed. With a four-leg button, the two legs
            on the same side are often joined all the time; use diagonally opposite legs.
        """)
                ],
            ),
            (
                "The LEDs are off when nothing is pressed",
                [
                    pg.child_p("""
            The `else` branch needs to set `PORTB = 0xFF;`. Without it, the LEDs keep whatever the last pattern
            left on port B.
        """)
                ],
            ),
        ],
        h=4,
    )

    pg.p("""
        **Next:** in [Driving a Seven-Segment Display]({{t7}}) the eight outputs of port B drive the eight
        segments of a display, and the program counts.
    """)

    pg.quiz(
        "Check your understanding",
        [
            {
                "q": "A button connects PD2 to ground when pressed, and the pull-up is on. What does bit 2 of PIND read while the button is pressed?",
                "options": ["1", "0", "It changes at random", "It depends on PORTB"],
                "answer": 1,
                "place": 0,
                "why": "Pressing connects the pin to ground, so it reads 0 (active low).",
            },
            {
                "q": "Why does an input with a button need a pull-up resistor?",
                "options": [
                    "To limit the current through the LED",
                    "So the pin reads a steady 1 instead of floating while the button is open",
                    "To make the button last longer",
                    "To make the pin an output",
                ],
                "answer": 1,
                "why": "An unconnected input floats and reads 0 or 1 at random.",
            },
            {
                "q": "Which statement clears bit 3 of DDRD and leaves the other bits as they were?",
                "options": [
                    "DDRD = 0;",
                    "DDRD |= (1 << DDD3);",
                    "DDRD &= ~(1 << DDD3);",
                    "DDRD = (1 << DDD3);",
                ],
                "answer": 2,
                "why": "AND with the inverted mask clears only bit 3.",
            },
            {
                "q": "How does the ATtiny2313 switch on a pin's internal pull-up?",
                "options": [
                    "DDR bit 1, PORT bit 1",
                    "DDR bit 0, PORT bit 1",
                    "DDR bit 0, PORT bit 0",
                    "PIN bit 1",
                ],
                "answer": 1,
                "place": 3,
                "why": "An input (DDR 0) with its PORT bit set to 1 has its pull-up on.",
            },
            {
                "q": "Only S3, on PD3, is pressed; S2 is not. Which condition is true?",
                "options": [
                    "PIND & (1 << PIND3)",
                    "!(PIND & (1 << PIND3))",
                    "!(PIND & (1 << PIND2))",
                    "(PIND & (1 << PIND3)) == (1 << PIND3)",
                ],
                "answer": 1,
                "place": 2,
                "why": "Pressed reads 0, so the bit test gives 0 and ! makes it true. S2 is open, so bit 2 reads 1.",
            },
        ],
    )
    return pg
