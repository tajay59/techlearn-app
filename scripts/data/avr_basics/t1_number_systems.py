"""Tutorial 1: decimal, binary and hexadecimal (source: activity 1).

Fixes from the source: its 869h example gave 100001101011b, which is 86Bh;
the right binary is 1000 0110 1001. Table 2's title said "1 to 9" for 0 to 9.
"""

from blocks import Page

META = {
    "key": "t1",
    "title": "Binary and Hexadecimal for Microcontrollers",
    "subtitle": "Read and write the numbers a microcontroller works with",
    "description": "Learn why microcontrollers count in binary, convert between decimal, binary and hexadecimal "
    "by hand, and read the 0b and 0x numbers you will meet in embedded C.",
    "category": "Microcontrollers",
    "difficulty": "beginner",
    "minutes": 30,
    "tags": ["AVR", "binary", "hexadecimal", "number systems", "embedded C"],
}


def build() -> Page:
    pg = Page(META["key"])
    pg.p("""
        A microcontroller's pins and memory hold one of two voltages: high or low. Every number, setting and
        instruction inside the chip is made from those two states, written 1 and 0. To tell a chip what to
        do, you need to read and write numbers in that form. This tutorial teaches the three number systems
        you will use in the rest of the series: decimal, binary and hexadecimal.
    """)

    # ── Binary ──────────────────────────────────────────────────────────────
    pg.section("Binary: base 2")
    pg.p("""
        In decimal (base 10) each digit is worth ten times the digit on its right: ones, tens, hundreds.
        Binary (base 2) works the same way with only two digits, 0 and 1, and each place is worth **twice**
        the place on its right. One binary digit is a **bit**; eight bits make a **byte**.
    """)
    pg.table(
        ["Bit", "Worth", "As a power of 2"],
        [[str(b), str(2**b), "2" + "⁰¹²³⁴⁵⁶⁷"[b]] for b in range(7, -1, -1)],
        caption="The place values of one byte. Bit 7 is written on the left: it is the most significant bit.",
        h=10,
    )
    pg.p("""
        To read a binary number, add up the place values where there is a 1. For example, `00101101`
        has 1s in the places worth 32, 8, 4 and 1:
    """)
    pg.math(r"00101101_2 = 32 + 8 + 4 + 1 = 45_{10}", "Reading a binary number")
    pg.callout(
        "note",
        "Why a byte matters on an AVR",
        """
        The ATtiny2313 is an 8-bit microcontroller: it works on one byte at a time, and each of its ports
        has up to eight pins, one per bit of a byte. When you write a byte to a port, each bit sets one pin
        high (1) or low (0). That is why binary is worth learning before anything else.
    """,
        3,
    )

    pg.heading("Decimal to binary")
    pg.p("""
        Divide by 2 and write down the remainder. Keep dividing the result by 2 until it reaches 0. The
        remainders, read from the **last one to the first**, are the binary number. Here is 45:
    """)
    pg.table(
        ["Divide", "Result", "Remainder"],
        [
            ["45 ÷ 2", "22", "1 (bit 0)"],
            ["22 ÷ 2", "11", "0 (bit 1)"],
            ["11 ÷ 2", "5", "1 (bit 2)"],
            ["5 ÷ 2", "2", "1 (bit 3)"],
            ["2 ÷ 2", "1", "0 (bit 4)"],
            ["1 ÷ 2", "0", "1 (bit 5)"],
        ],
        caption="Read upwards: 101101. Padded to eight bits: 00101101.",
        h=8,
    )
    pg.p("""
        Another way: take away the largest place value that fits (32 from 45 leaves 13), then the next that
        fits (8 leaves 5, then 4 leaves 1, then 1 leaves 0), and write a 1 in each place you used.
    """)

    pg.section("Your turn: 60 in binary")
    pg.p(
        "Write the decimal number **60** as an 8-bit binary number. Check your answer by adding up its place values."
    )
    pg.accordion(
        [
            (
                "Show solution",
                [
                    pg.child_p("""
                60 = 32 + 16 + 8 + 4, so bits 5, 4, 3 and 2 are 1 and the rest are 0: **`00111100`**.
                Dividing by 2 gives the same result: the remainders 0, 0, 1, 1, 1, 1, read upwards, are 111100.
            """),
                    pg.child_bits("0011 1100", "60 in binary, bit 7 on the left"),
                ],
            ),
        ]
    )

    # ── Hexadecimal ─────────────────────────────────────────────────────────
    pg.section("Hexadecimal: base 16")
    pg.p("""
        Long binary numbers are hard for people to read: is `110000101110` the same as `110000110110`?
        Hexadecimal (base 16, "hex") is a short way to write them. It has sixteen digits, 0 to 9 and then A
        to F for ten to fifteen, and **each hex digit stands for exactly four bits**. Four bits are sometimes
        called a nibble, so one byte is always two hex digits.
    """)
    pg.table(
        ["Hex", "Binary", "Decimal"],
        [[format(n, "X"), f"`{n:04b}`", str(n)] for n in range(16)],
        h=18,
    )
    pg.heading("Binary to hex and back")
    pg.p("""
        Split the binary number into groups of four bits, starting from the **right**, and replace each group
        with its hex digit:

        - `1100 0010 1110` is **C2E** in hex.
        - Going the other way, each hex digit becomes four bits: **869** in hex is `1000 0110 1001`.

        To turn a byte into decimal, multiply the left hex digit by 16 and add the right one: hex 3C is
        3 × 16 + 12 = 60.
    """)
    pg.callout(
        "tip",
        "Writing numbers in C",
        """
        In C code for a microcontroller you will see all three systems, told apart by a prefix:
        `60` is decimal, `0b00111100` is binary and `0x3C` is hexadecimal. All three are the same value, so
        the compiler treats them the same. Datasheets often write hex as `3Ch` or `$3C` instead.
    """,
        3,
    )

    pg.section("Your turn: 252 in binary and hex")
    pg.p(
        "Write the decimal number **252** as an 8-bit binary number, and then in hexadecimal."
    )
    pg.accordion(
        [
            (
                "Show solution",
                [
                    pg.child_p("""
                252 = 128 + 64 + 32 + 16 + 8 + 4, so every bit except bits 1 and 0 is 1: **`11111100`**.
                Split into nibbles: `1111` is F and `1100` is C, so 252 is **0xFC**. Check: 15 × 16 + 12 = 252.
            """),
                ],
            ),
        ]
    )

    pg.section("Your turn: hex to decimal")
    pg.p("What is **0x2A** in binary and in decimal?")
    pg.accordion(
        [
            (
                "Show solution",
                [
                    pg.child_p("""
                2 is `0010` and A is `1010`, so 0x2A is **`00101010`**. In decimal: 2 × 16 + 10 = **42**
                (or 32 + 8 + 2 from the bits).
            """),
                ],
            ),
        ]
    )

    pg.p("""
        **Next:** [AVR Input and Output Ports]({{t2}}) uses these numbers to choose which pins of a
        microcontroller are inputs and which are outputs.
    """)

    pg.quiz(
        "Check your understanding",
        [
            {
                "q": "How many bits are in a byte?",
                "options": ["4", "8", "10", "16"],
                "answer": 1,
                "why": "A byte is eight bits; four bits are a nibble.",
            },
            {
                "q": "What is 0b00001101 in decimal?",
                "options": ["11", "13", "1101", "26"],
                "answer": 1,
                "place": 3,
                "why": "8 + 4 + 1 = 13.",
            },
            {
                "q": "Which binary number is 60?",
                "options": ["00111100", "00110110", "01111000", "00111000"],
                "answer": 0,
                "why": "32 + 16 + 8 + 4 = 60.",
            },
            {
                "q": "What is 252 in hexadecimal?",
                "options": ["0xCF", "0xFC", "0xF0", "0x252"],
                "answer": 1,
                "place": 2,
                "why": "11111100: 1111 is F, 1100 is C.",
            },
            {
                "q": "Why do embedded programmers like hexadecimal?",
                "options": [
                    "The chip runs faster with hex numbers",
                    "Each hex digit is exactly four bits, so a byte is two short digits",
                    "Hex uses less memory than binary",
                    "C cannot read binary numbers",
                ],
                "answer": 1,
                "why": "It is only a shorter way to write the same bits; the value is identical.",
            },
        ],
    )
    return pg
