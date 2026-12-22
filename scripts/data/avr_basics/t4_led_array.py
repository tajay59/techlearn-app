"""Tutorial 4: build the LED array and program the chip (source: activity 4)."""

from blocks import Page

META = {
    "key": "t4",
    "title": "Build an LED Array and Program an ATtiny2313",
    "subtitle": "Wire eight LEDs to a microcontroller, flash your first program and make it blink",
    "description": "Build a breadboard circuit with an ATtiny2313 and eight LEDs, compile a blink program in "
    "Microchip Studio, write it to the chip with an ISP programmer, then change it to blink "
    "alternate LEDs.",
    "category": "Microcontrollers",
    "difficulty": "beginner",
    "minutes": 60,
    "tags": [
        "AVR",
        "ATtiny2313",
        "embedded C",
        "LED",
        "breadboard",
        "ISP programmer",
        "Microchip Studio",
    ],
}


def build() -> Page:
    pg = Page(META["key"])
    pg.p("""
        So far you have worked with a microcontroller on paper: number systems, port registers and the shape of
        an embedded C program. In this tutorial the chip goes on a breadboard. You will build a circuit with
        eight LEDs, write a program to the chip with an ISP programmer, watch it run, and then change it.
    """)
    pg.callout(
        "note",
        "Before you start",
        """
        This tutorial uses the blink program explained in [Reading Your First Embedded C Program]({{t3}})
        and the DDRB and PORTB registers from [AVR Input and Output Ports]({{t2}}). Read those first if
        `DDRB = 0b11111111;` doesn't mean anything to you yet.
    """,
        3,
    )

    # ── Parts ───────────────────────────────────────────────────────────────
    pg.section("What you need")
    pg.table(
        ["Part", "Notes"],
        [
            [
                "1 × ATtiny2313, ATtiny2313A or ATtiny4313",
                "20-pin DIP package, so it fits a breadboard",
            ],
            ["8 × LEDs", "Any colour; 3 mm or 5 mm"],
            ["8 × 220 Ω resistors", "One per LED, to limit its current"],
            ["1 × 10 kΩ resistor", "Holds the RESET pin high"],
            ["1 × push button", "Resets the chip"],
            [
                "Breadboard with a 5 V supply",
                "A breadboard power module, or a regulated 5 V supply",
            ],
            ["Jumper wires", ""],
            [
                "AVR ISP programmer",
                "For example a Pololu USB AVR Programmer v2.1, an Atmel-ICE or a USBasp",
            ],
            [
                "Microchip Studio 7",
                "Free from microchip.com, for Windows. On macOS or Linux, use avr-gcc and avrdude (shown below)",
            ],
        ],
        h=11,
    )

    # ── The circuit ─────────────────────────────────────────────────────────
    pg.section("The circuit")
    pg.image(
        "led_array.png",
        "Schematic: ATtiny2313 with eight LEDs on PB0 to PB7, each through a 220 ohm resistor to ground, "
        "and a 10 kilohm pull-up with a reset button on pin 1",
        "Figure 1: the LED array. Each pin of port B drives one LED through its own resistor. Select it to open it full size.",
        h=12,
    )
    pg.p(
        """
        Every part has a job:

        - **Pin 20 (VCC) and pin 10 (GND)** power the chip from the 5 V supply.
        - **R1 (10 kΩ)** pulls pin 1, RESET, up to 5 V. RESET is *active low*: while the pin is high, the chip
          runs. Pressing **S1** pulls it to ground and the program starts again from the beginning.
        - **PB0 to PB7** (pins 12 to 19) are the eight bits of port B. When your program sets a bit to 1, that
          pin goes to 5 V and current flows through its resistor and LED to ground, so the LED lights.
        - **R2 to R9 (220 Ω)** limit the current through each LED. Without them an LED would draw as much
          current as the pin can give and could damage the LED or the pin.
    """,
        h=7,
    )
    pg.p(
        "How much current flows? A red LED drops about 2 V, which leaves about 3 V across the resistor:"
    )
    # Two lines, so the answer stays on screen on a phone.
    pg.math(
        r"\begin{aligned} I &= \frac{V_{CC} - V_{LED}}{R} \\[4pt] &= \frac{5\,\mathrm{V} - 2\,\mathrm{V}}{220\,\Omega} \approx 14\,\mathrm{mA} \end{aligned}",
        "Current through one LED",
    )
    pg.p("""
        That is bright enough to see and well inside the chip's limits: the datasheet allows at most 40 mA
        on any one pin and 200 mA through the VCC and GND pins together. With all eight LEDs on, the chip
        supplies about 8 × 14 = 112 mA.
    """)
    pg.callout(
        "tip",
        "Which way round does an LED go?",
        """
        The **longer leg** is the anode (+); it goes to the resistor. The **shorter leg**, next to the flat
        edge of the LED's rim, is the cathode (−); it goes to ground. An LED put in backwards does no harm,
        it just stays dark.
    """,
        3,
    )

    pg.image(
        "pinout.png",
        "ATtiny2313 pinout: pin 1 PA2/RESET at the top left, pin 20 VCC at the top right, "
        "pin 10 GND at the bottom left, PB0 to PB7 on pins 12 to 19",
        "Figure 2: ATtiny2313 pins, seen from above. The notch marks the end with pin 1.",
        h=9,
        width="480px",
    )

    pg.procedure(
        "Build it",
        [
            (
                "Place the chip",
                "Push the ATtiny2313 across the breadboard's centre gap, with the notch facing the top. Pin 1 is now "
                "top left and pin 20 top right.",
            ),
            (
                "Power",
                "Connect pin 20 to the +5 V rail and pin 10 to the ground rail. Leave the supply switched off for now.",
                "tip",
                "If you have a 100 nF capacitor, put it from pin 20 to pin 10, as close to the chip as you can. It "
                "smooths the supply and makes the circuit more reliable.",
            ),
            (
                "Reset",
                "Connect the 10 kΩ resistor from pin 1 to +5 V, and the push button from pin 1 to ground.",
            ),
            (
                "Resistors",
                "Connect a 220 Ω resistor to each of pins 12 to 19 (PB0 to PB7). Take the other end of each to an "
                "empty row of the breadboard.",
            ),
            (
                "LEDs",
                "In each of those rows, put the long leg of an LED; put its short leg in the ground rail. "
                "Keep them in order: D1 on PB0 at pin 12, up to D8 on PB7 at pin 19.",
            ),
            (
                "Test the LEDs before programming",
                "Take the chip out for a moment. Switch the supply on and touch a jumper wire from +5 V to the free "
                "end of each 220 Ω resistor, where it met the chip. Each LED should light in turn. Switch off and put "
                "the chip back.",
                "warning",
                "Never touch +5 V to a resistor end while the chip is in the board: you would be driving a pin the "
                "chip may also be driving low.",
            ),
        ],
    )

    # ── Software ────────────────────────────────────────────────────────────
    pg.section("Build the program")
    pg.p("""
        This is the blink program from [Reading Your First Embedded C Program]({{t3}}). It makes all of port B
        an output, then switches every pin on for a quarter of a second and off for a quarter of a second,
        so the LEDs flash twice a second.
    """)
    pg.firmware("blink_all.c")
    pg.callout(
        "important",
        "Why F_CPU is 1 MHz",
        """
        `_delay_ms()` counts clock cycles, so `F_CPU` must match the speed the chip really runs at. A new
        ATtiny2313 runs from its internal 8 MHz oscillator divided by 8, because the **CKDIV8** fuse is set at
        the factory: **1 MHz**. If `F_CPU` said 8 MHz, every delay would last eight times longer than written.
        Leave the fuses as they are for this series. If you have cleared CKDIV8 on your chip, write
        `8000000UL` instead.
    """,
        4,
    )
    pg.procedure(
        "Compile it in Microchip Studio",
        [
            (
                "New project",
                "File › New › Project…, choose GCC C Executable Project, name it blink_all, and click OK.",
            ),
            (
                "Choose the chip",
                "In the device list, search for ATtiny2313A (or ATtiny2313, whichever is printed on your chip) and "
                "click OK.",
            ),
            ("Paste the code", "Replace everything in main.c with the program above."),
            (
                "Build",
                "Press F7 (Build › Build Solution). The Output window should end with Build succeeded. The file to "
                "program is blink_all.hex, in the project's Debug folder.",
            ),
        ],
    )

    # ── Program the chip ────────────────────────────────────────────────────
    pg.section("Write the program to the chip")
    pg.p("""
        An ISP (in-system programming) programmer writes to the chip's flash memory through four of its pins
        while it sits in your circuit. Most programmers have the standard 6-pin AVR ISP plug; wire it to the
        chip like this:
    """)
    pg.table(
        ["ISP plug pin", "Signal", "ATtiny2313 pin"],
        [
            ["1", "MISO", "18 (PB6)"],
            ["2", "VCC", "20 (sense, or power from the programmer)"],
            ["3", "SCK", "19 (PB7)"],
            ["4", "MOSI", "17 (PB5)"],
            ["5", "RESET", "1"],
            ["6", "GND", "10"],
        ],
        caption="Looking into the plug, pin 1 is marked with a triangle or a red wire.",
        h=8,
    )
    pg.callout(
        "note",
        "Shared pins",
        """
        PB5, PB6 and PB7 are also the programming lines, so LEDs D6, D7 and D8 flicker while the chip is being
        programmed. That is expected, and the 220 Ω resistors keep the LEDs from upsetting the signals.
    """,
        3,
    )
    pg.procedure(
        "Program it",
        [
            (
                "Power the circuit",
                "Switch on the breadboard's 5 V supply. Many programmers only sense the target's voltage; some, like "
                "the Pololu v2.1, can also supply it if you enable that in their settings.",
            ),
            (
                "Add the programmer (Pololu)",
                "The Pololu programmer appears to Microchip Studio as an STK500. Choose Tools › Add target…, select "
                "STK500 and the programmer's Programming Port COM port, and click Apply. Atmel-ICE users can skip this.",
            ),
            (
                "Read the signature",
                "Open Tools › Device Programming. Choose your programmer, device ATtiny2313A and interface ISP, and "
                "click Apply. Set the ISP clock below 250 kHz, then click Read next to Device signature. A signature "
                "appearing means the wiring is right.",
                "tip",
                "The ISP clock must be less than a quarter of the chip's clock. At 1 MHz that means under 250 kHz; "
                "a faster setting is the most common reason the signature can't be read.",
            ),
            (
                "Program",
                "Go to Memories, choose blink_all.hex from the Debug folder, and click Program. Wait for "
                "Verifying Flash…OK.",
            ),
        ],
    )
    pg.p(
        "Without Microchip Studio, the same two steps from a terminal with avr-gcc and avrdude:"
    )
    pg.code(
        """
avr-gcc -mmcu=attiny2313 -Os -o blink_all.elf blink_all.c
avr-objcopy -O ihex blink_all.elf blink_all.hex
avrdude -c stk500v2 -P COM5 -p t2313 -B 8 -U flash:w:blink_all.hex:i
""",
        filename="terminal",
        language="sh",
    )
    pg.p("""
        Change `-P COM5` to your programmer's port (`/dev/ttyACM0` on Linux), or use `-c usbasp` and leave
        out `-P` for a USBasp. `-B 8` slows the ISP clock to suit a chip running at 1 MHz.
    """)
    pg.callout(
        "note",
        "Using an ATtiny4313",
        """
        The programs and the wiring stay the same. Choose the device ATtiny4313 in Microchip Studio, both for the
        project and in Device Programming. In the terminal, use `-mmcu=attiny4313` and `-p t4313`.
    """,
    )

    # ── Check ───────────────────────────────────────────────────────────────
    pg.section("Check your result")
    pg.p("""
        **What you should see:** all eight LEDs flash together, on for a quarter of a second and off for a
        quarter of a second, twice a second. Press S1: the LEDs stop while you hold it and start again when
        you let go.
    """)
    pg.accordion(
        [
            (
                "No LED lights at all",
                [
                    pg.child_p("""
            Check the supply first: is there 5 V between pin 20 and pin 10? Then check that the programming
            step ended with *Verifying Flash…OK*. If you skipped the LED test, check that each LED's long leg
            faces its resistor.
        """)
                ],
            ),
            (
                "Some LEDs light, others don't",
                [
                    pg.child_p("""
            The program drives all eight pins the same way, so a dark LED is a wiring fault in that LED's row:
            an LED in backwards, a resistor in the wrong row, or a leg not pushed fully into the breadboard.
        """)
                ],
            ),
            (
                "The LEDs flash far too slowly or too fast",
                [
                    pg.child_p("""
            `F_CPU` doesn't match the chip's clock. Eight times too slow means `F_CPU` says 8 MHz on a 1 MHz
            chip; eight times too fast means the opposite. See *Why F_CPU is 1 MHz* above.
        """)
                ],
            ),
            (
                "The signature can't be read",
                [
                    pg.child_p("""
            Check the six ISP wires against the table, that the circuit is powered, and that the ISP clock is
            under 250 kHz. A missing ground between the programmer and the breadboard also stops it.
        """)
                ],
            ),
        ],
        h=4,
    )

    # ── Exercise ────────────────────────────────────────────────────────────
    pg.section("Your turn: blink alternate LEDs")
    pg.p("""
        Change the program so that the LEDs take turns: D8, D6, D4 and D2 light while the others are dark, then
        they swap. Only the two values written to `PORTB` in the loop need to change. Work out each value in
        binary first (bit 7 is PB7, on the left), then build, program and check it.
    """)
    pg.code(
        """
    while (1)
    {
        PORTB = 0b________;   /* PB7, PB5, PB3, PB1 on  */
        _delay_ms(250);
        PORTB = 0b________;   /* PB6, PB4, PB2, PB0 on  */
        _delay_ms(250);
    }
""",
        filename="blink_alternate.c (the loop to fill in)",
    )
    pg.accordion(
        [
            (
                "Show solution",
                [
                    pg.child_p("""
                Writing a 1 for each pin that should be on gives `0b10101010` (`0xAA`) for PB7, PB5, PB3 and PB1,
                and `0b01010101` (`0x55`) for PB6, PB4, PB2 and PB0. Each value is the other one inverted, so
                every LED is on for one half of the cycle.
            """),
                    pg.child_firmware("blink_alternate.c"),
                ],
            ),
        ]
    )

    pg.p("""
        **Next:** in [A Running Light in Embedded C]({{t5}}) you keep this circuit and make one lit LED run
        back and forth along the row.
    """)

    pg.quiz(
        "Check your understanding",
        [
            {
                "q": "Why is there a 220 Ω resistor in series with each LED?",
                "options": [
                    "To limit the current through the LED and the pin",
                    "To make the LED blink",
                    "To pull the pin up to 5 V",
                    "To protect the programmer",
                ],
                "answer": 0,
                "why": "Without it the LED would draw as much current as the pin can give.",
            },
            {
                "q": "What does pressing S1 do?",
                "options": [
                    "Erases the program",
                    "Holds RESET low, so the program stops and then starts again from the beginning",
                    "Switches the LEDs off permanently",
                    "Changes the clock speed",
                ],
                "answer": 1,
                "why": "RESET is active low; the 10 kΩ resistor keeps it high otherwise.",
            },
            {
                "q": "A new ATtiny2313 runs at which clock speed?",
                "options": ["8 MHz", "16 MHz", "1 MHz", "32 kHz"],
                "answer": 2,
                "why": "Internal 8 MHz oscillator divided by 8 (CKDIV8 is set at the factory).",
            },
            {
                "q": "Which value lights PB7, PB5, PB3 and PB1 only?",
                "options": ["0x55", "0xAA", "0xF0", "0x0F"],
                "answer": 1,
                "place": 3,
                "why": "0xAA = 0b10101010.",
            },
            {
                "q": "The programmer can't read the chip's signature. Which is the most likely cause?",
                "options": [
                    "The LEDs are the wrong colour",
                    "The ISP clock is set faster than a quarter of the chip's clock",
                    "F_CPU is set to 1 MHz",
                    "The program has a syntax error",
                ],
                "answer": 1,
                "why": "At 1 MHz the ISP clock must be under 250 kHz.",
            },
        ],
    )
    return pg
