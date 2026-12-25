"""The site's tracks, as the home page and Search show them.

A track gathers the published tutorials whose category is the track's name
(case aside; utils/home_counts.py). These six match the categories of the
tutorials seed_tutorials.py writes and of the Vue and Security tutorials that
scripts/data/home_tracks_2026_12.py submits for review. The home page shows a
track only once it has a published tutorial, so none of them promises
tutorials nobody has written.

The service adds them to a new site, one that has no tracks at all (main.py).
After that they are the admins': one that is changed or deleted stays so. Renaming a track here
does not rename it on a running site; scripts/data/home_tracks_2026_12.py does
that once, and retires RETIRED_TRACKS.
"""

NAVY = "#133250"

DEFAULT_TRACKS = [
    {
        "name": "Electronics Basics",
        "slug": "electronics-basics",
        "color": NAVY,
        "order": 1,
        "description": "Ohm’s law, capacitors, RC timing, LEDs and logic gates: the circuit ideas every build starts from.",
    },
    {
        "name": "IoT",
        "slug": "iot",
        "color": NAVY,
        "order": 2,
        "description": "Connecting devices: ESP32 and MQTT, LoRaWAN, edge-to-cloud design, real-time operating systems and feedback control.",
    },
    {
        "name": "MQTT",
        "slug": "mqtt",
        "color": NAVY,
        "order": 3,
        "description": "The publish-subscribe protocol behind most IoT projects: topics, quality of service and securing a broker.",
    },
    {
        "name": "Computer Algorithms",
        "slug": "computer-algorithms",
        "color": NAVY,
        "order": 4,
        "description": "Searching, sorting, graphs, dynamic programming and the Fourier transform, with the reasoning behind each.",
    },
    {
        "name": "Vue",
        "slug": "vue",
        "color": NAVY,
        "order": 5,
        "description": "Browser dashboards with Vue 3: reactive state, components and live data from your devices.",
    },
    {
        "name": "Security",
        "slug": "security",
        "color": NAVY,
        "order": 6,
        "description": "Protecting devices and the services they talk to: passwords, tokens, encrypted links and access control.",
    },
]

# Tracks about TechLearn itself rather than about something a reader builds.
RETIRED_TRACKS = ["pedagogy", "writing", "platform"]
