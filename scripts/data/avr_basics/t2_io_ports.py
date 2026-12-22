"""Tutorial 2: what a microcontroller is, and the DDR, PORT and PIN registers
(source: activity 2).

Changes from the source: the photo of a real chip is replaced by the pinout
figure (both figures are drawn for this series), the register names are
taught rather than left for the reader to look up, and a second exercise
uses PORTB for an output level and a pull-up.
"""

from blocks import Page

META = {
    "key": "t2",
    "title": "AVR Input and Output Ports: DDR, PORT and PIN",
    "subtitle": "Tell each pin of a microcontroller whether to listen or to drive",
    "description": "Find out what is inside a microcontroller, then learn the three registers that control "
    "every AVR port: DDR sets each pin's direction, PORT sets an output's level or an input's "
    "pull-up, and PIN reads the pin.",
    "category": "Microcontrollers",
    "difficulty": "beginner",
    "minutes": 35,
    "tags": ["AVR", "ATtiny2313", "registers", "GPIO", "DDRB", "PORTB", "PINB"],
}


def build() -> Page:
    pg = Page(META["key"])
    pg.p("""
        A **microcontroller** is a small computer on one chip: a processor, memory for the program and its
        data, and input and output hardware, all in a single package. It is built to run one job, cheaply
        and on little power, which is why there are microcontrollers in remote controls, microwave ovens,
        thermostats and washing machines.
    """)
    pg.callout(
        "note",
        "Before you start",
        """
        This tutorial writes register values in binary and hexadecimal. If `0b11110000` and `0xF0` don't
        look like the same number to you yet, read [Binary and Hexadecimal for Microcontrollers]({{t1}}) first.
    """,
        3,
    )

    # ── Inside ──────────────────────────────────────────────────────────────
    pg.section("Inside a microcontroller")
    pg.image(
        "inside_mcu.png",
        "Block diagram of the ATtiny2313: a CPU joined by internal buses to 2 KB of flash for the program, "
        "128 bytes of SRAM for variables, 128 bytes of EEPROM for settings, I/O ports A, B and D, two timers, "
        "and USART and USI serial interfaces",
        "Figure 1: the parts inside an ATtiny2313. Select it to open it full size.",
        h=8,
    )
    pg.p(
        """
        - The **CPU** runs your program one instruction at a time.
        - **Flash** holds the program; it keeps it when the power is off.
        - **SRAM** holds the program's variables while it runs.
        - **EEPROM** keeps a few settings when the power is off.
        - **I/O ports** connect the CPU to the pins, and so to the outside world.
        - **Timers** and **serial** interfaces do jobs such as counting time and talking to other chips.
    """,
        h=5,
    )

    # ── Pins and ports ──────────────────────────────────────────────────────
    pg.section("Pins and ports")
    pg.p("""
        Pins are how the chip reaches the outside world. The ATtiny2313 has 20 pins: two for power, and 18
        that can each be a digital input or output. Most pins have other jobs as well, such as the
        programming lines or the serial port, because a small chip has far more functions than pins. **You
        choose what each pin does** by writing to the chip's registers.
    """)
    pg.p("""
        Pins are grouped into **ports** of up to eight, one per bit of a byte. The ATtiny2313 has three:
        port A (PA0 to PA2), port B (PB0 to PB7) and port D (PD0 to PD6). Port B is the only complete set of
        eight, so this series uses it for the LEDs.
    """)
    pg.image(
        "pinout.png",
        "ATtiny2313 pinout: pin 1 PA2/RESET at the top left, pin 20 VCC at the top right, "
        "pin 10 GND at the bottom left, PB0 to PB7 on pins 12 to 19",
        "Figure 2: ATtiny2313 pins, seen from above. Port B is on pins 12 to 19.",
        h=9,
        width="480px",
    )

    # ── The three registers ─────────────────────────────────────────────────
    pg.section("Three registers for every port")
    pg.p("""
        A **register** is a byte inside the chip that controls some hardware; in C you read and write it like a
        variable. Every AVR port has three registers, and bit *n* of each one belongs to pin *n* of the port.
        For port B:
    """)
    pg.table(
        ["Register", "What each bit does"],
        [
            ["`DDRB`, Data Direction", "**1** makes the pin an output, **0** an input"],
            [
                "`PORTB`, Data",
                "Output pin: **1** drives it high (5 V), **0** low (0 V). Input pin: **1** turns on its pull-up resistor",
            ],
            [
                "`PINB`, Input Pins",
                "Reading it gives the level on each pin right now: 1 high, 0 low",
            ],
        ],
        caption="The datasheet's full names: Port B Data Direction Register, Port B Data Register, "
        "Port B Input Pins Address.",
        h=6,
    )
    pg.p("""
        Ports A and D work the same way with `DDRA`, `PORTA`, `PINA` and `DDRD`, `PORTD`, `PIND`. After a reset
        every DDR bit is 0, so every pin starts as an input. A pin only drives current once your program
        makes it an output.
    """)
    pg.callout(
        "tip",
        "What a pull-up is for",
        """
        An input pin with nothing connected floats and reads 1 or 0 at random. Setting its `PORT` bit while it
        is an input connects a resistor inside the chip from the pin to 5 V, so the pin reads 1 until a button
        or other part pulls it to ground. [Reading Push Buttons]({{t6}}) uses this.
    """,
        3,
    )

    pg.heading("Example: make PB0 to PB3 outputs")
    pg.p("""
        Write a 1 in each bit whose pin should be an output, starting from bit 7 on the left. PB3 to PB0
        become outputs and PB7 to PB4 stay inputs:
    """)
    pg.bits("0000 1111", "DDRB, bit 7 on the left")
    pg.code(
        """
DDRB = 0b00001111;  /* = 0x0F = 15 */
""",
        filename="example",
    )

    # ── Exercises ───────────────────────────────────────────────────────────
    pg.section("Your turn: inputs and outputs")
    pg.p("""
        Configure port B so that **pins 0 to 3 are inputs** and **pins 4 to 7 are outputs**. Write the value of
        `DDRB` in binary, then in hexadecimal and in decimal.
    """)
    pg.accordion(
        [
            (
                "Show solution",
                [
                    pg.child_bits("1111 0000", "DDRB, bit 7 on the left"),
                    pg.child_p("""
                Outputs get a 1, inputs a 0: **`0b11110000`**. The left nibble `1111` is F and the right one
                `0000` is 0, so in hex it is **`0xF0`**, and in decimal 128 + 64 + 32 + 16 = **240**.
            """),
                ],
            ),
        ]
    )

    pg.section("Your turn: an output and a pull-up")
    pg.p("""
        Make **PB7 an output that is high**, and **PB0 an input with its pull-up on**. Every other pin of
        port B is an input without a pull-up. What values do `DDRB` and `PORTB` need?
    """)
    pg.accordion(
        [
            (
                "Show solution",
                [
                    pg.child_p("""
                Only PB7 is an output, so `DDRB = 0b10000000` (`0x80`). In `PORTB`, bit 7 drives the output
                high and bit 0 turns on PB0's pull-up, because PB0 is an input: `PORTB = 0b10000001` (`0x81`).
                The same `PORTB` bit means different things depending on the pin's direction.
            """),
                    pg.child_code("""
DDRB  = 0b10000000; /* PB7 out    */
PORTB = 0b10000001; /* PB7 high,
                       PB0 pull-up */
"""),
                ],
            ),
        ]
    )

    pg.p("""
        **Next:** [Reading Your First Embedded C Program]({{t3}}) puts `DDRB` and `PORTB` to work in a
        complete program.
    """)

    pg.quiz(
        "Check your understanding",
        [
            {
                "q": "Which register sets whether a pin of port B is an input or an output?",
                "options": ["PORTB", "PINB", "DDRB", "SREG"],
                "answer": 2,
                "why": "DDRB is the Data Direction Register: 1 output, 0 input.",
            },
            {
                "q": "What does DDRB = 0xF0 do?",
                "options": [
                    "PB7 to PB4 outputs, PB3 to PB0 inputs",
                    "PB3 to PB0 outputs, PB7 to PB4 inputs",
                    "Every pin of port B high",
                    "Every pin of port B an input",
                ],
                "answer": 0,
                "why": "0xF0 = 0b11110000: bits 7 to 4 are 1.",
            },
            {
                "q": "Your program needs to know whether a button on PB2 is pressed. Which register does it read?",
                "options": ["DDRB", "PORTB", "PINB", "PB2"],
                "answer": 2,
                "why": "PINB holds the levels on the pins right now.",
            },
            {
                "q": "PB0 is an input. What does writing 1 to bit 0 of PORTB do?",
                "options": [
                    "Drives PB0 high",
                    "Turns on PB0's internal pull-up resistor",
                    "Makes PB0 an output",
                    "Nothing",
                ],
                "answer": 1,
                "why": "For an input, the PORT bit switches the pull-up.",
            },
            {
                "q": "Straight after a reset, what is each pin of the ATtiny2313?",
                "options": [
                    "An output, low",
                    "An output, high",
                    "An input",
                    "It depends on the last program",
                ],
                "answer": 2,
                "place": 3,
                "why": "Every DDR bit resets to 0, so every pin starts as an input.",
            },
        ],
    )
    return pg
