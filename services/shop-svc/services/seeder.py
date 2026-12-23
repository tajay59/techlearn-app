# pyright: strict
"""
Seed the shop catalog with the canonical 20 products on first boot.
Idempotent: runs only when the collection is empty.
"""

from datetime import UTC, datetime

from pymongo.errors import BulkWriteError, OperationFailure

from db.mongodb import get_db
from techlearn_common.mongo import Document


def _now() -> datetime:
    return datetime.now(UTC)


SEED_PRODUCTS: list[Document] = [
    # ── Microcontrollers (4) ─────────────────────────────────────────────────
    {
        "sku": "TL-MCU-001",
        "category": "mcu",
        "name": "ESP32-S3 DevKit",
        "description": "Dual-core Xtensa, Wi-Fi, BLE 5. The go-to board for MQTT-over-Wi-Fi gauges in our IoT tutorials.",
        "tags": ["wifi", "ble", "mqtt"],
        "price": 18.50,
        "stock": "in_stock",
        "badge": "staff_pick",
        "tutorial_paths": ["realtime-mqtt-vue3", "edge-buffering"],
    },
    {
        "sku": "TL-MCU-002",
        "category": "mcu",
        "name": "Raspberry Pi Pico W",
        "description": "RP2040 with onboard Wi-Fi. Tiny, cheap, hackable. Pairs well with the edge-buffering tutorial.",
        "tags": ["wifi", "rp2040"],
        "price": 8.20,
        "stock": "in_stock",
        "tutorial_paths": ["edge-buffering"],
    },
    {
        "sku": "TL-MCU-003",
        "category": "mcu",
        "name": "Adafruit Feather M4 Express",
        "description": "SAMD51 Cortex-M4 at 120 MHz, LiPo charging, CircuitPython-ready.",
        "tags": ["samd51", "circuitpython"],
        "price": 22.95,
        "stock": "low",
        "stock_count": 7,
    },
    {
        "sku": "TL-MCU-004",
        "category": "mcu",
        "name": "Arduino Nano 33 IoT",
        "description": "Wi-Fi, BLE, 6-axis IMU. Drop-in for prototype sensor nodes.",
        "tags": ["wifi", "ble", "imu"],
        "price": 24.10,
        "stock": "in_stock",
    },
    # ── Sensors (6) ──────────────────────────────────────────────────────────
    {
        "sku": "TL-SEN-101",
        "category": "sensors",
        "name": "BME280 Temp / Humidity / Pressure",
        "description": "I²C environmental sensor. ±1°C, ±3% RH, ±1 hPa. Used in every gauge demo.",
        "tags": ["i2c", "env"],
        "price": 6.40,
        "stock": "in_stock",
        "badge": "best_seller",
        "tutorial_paths": ["realtime-mqtt-vue3", "edge-buffering"],
    },
    {
        "sku": "TL-SEN-102",
        "category": "sensors",
        "name": "INA219 Current Sensor",
        "description": "High-side bus current/voltage monitor. 0.1Ω shunt onboard, 26V max.",
        "tags": ["i2c", "power"],
        "price": 4.90,
        "stock": "in_stock",
        "tutorial_paths": ["edge-buffering"],
    },
    {
        "sku": "TL-SEN-103",
        "category": "sensors",
        "name": "MQ-135 Air Quality",
        "description": "Analog VOC/CO₂ proxy sensor. Cheap and noisy — good teaching material for filtering.",
        "tags": ["analog", "air"],
        "price": 3.80,
        "stock": "backorder",
        "tutorial_paths": ["sparse-time-series"],
    },
    {
        "sku": "TL-SEN-104",
        "category": "sensors",
        "name": "ADXL345 3-axis Accelerometer",
        "description": "±16 g 13-bit accelerometer. I²C or SPI, FIFO buffer.",
        "tags": ["i2c", "spi", "motion"],
        "price": 7.20,
        "stock": "in_stock",
    },
    {
        "sku": "TL-SEN-105",
        "category": "sensors",
        "name": "DS18B20 1-Wire Probe",
        "description": "Waterproof temperature probe on 1 m cable. -55 to 125 °C.",
        "tags": ["1-wire", "temp"],
        "price": 5.10,
        "stock": "in_stock",
        "tutorial_paths": ["realtime-mqtt-vue3"],
    },
    {
        "sku": "TL-SEN-106",
        "category": "sensors",
        "name": "VL53L0X Time-of-Flight",
        "description": "Laser ranging up to 2 m, accurate to mm. I²C.",
        "tags": ["i2c", "distance"],
        "price": 9.40,
        "stock": "in_stock",
    },
    # ── PCBs & kits (4) ──────────────────────────────────────────────────────
    {
        "sku": "TL-PCB-201",
        "category": "pcbs",
        "name": "TechLearn IoT Carrier v2",
        "description": "Carrier board for ESP32-S3 with BME280, INA219, headers and a screw-terminal MQTT-bus.",
        "tags": ["carrier", "mqtt-bus"],
        "price": 28.00,
        "stock": "in_stock",
        "badge": "new",
        "tutorial_paths": ["realtime-mqtt-vue3", "edge-buffering"],
    },
    {
        "sku": "TL-PCB-202",
        "category": "pcbs",
        "name": "Vue 3 IoT Starter Kit",
        "description": "Everything for the realtime-MQTT-vue3 tutorial: ESP32-S3, BME280, INA219, carrier, USB-C cable, jumper kit.",
        "tags": ["bundle", "starter"],
        "price": 64.00,
        "stock": "in_stock",
        "badge": "bundle_savings",
        "bundle_savings": 9,
        "tutorial_paths": ["realtime-mqtt-vue3"],
    },
    {
        "sku": "TL-PCB-203",
        "category": "pcbs",
        "name": "8-relay HAT (Pi)",
        "description": "8 × isolated SPDT relays addressable over I²C. Includes mounting standoffs.",
        "tags": ["i2c", "relay"],
        "price": 19.50,
        "stock": "in_stock",
    },
    {
        "sku": "TL-PCB-204",
        "category": "pcbs",
        "name": "Breakout Bench",
        "description": "Half-size solderable breadboard PCB. Power rails, fused USB, and 40 GPIO breakout for ESP32.",
        "tags": ["proto", "breadboard"],
        "price": 14.00,
        "stock": "low",
        "stock_count": 5,
    },
    # ── Cables & power (3) ───────────────────────────────────────────────────
    {
        "sku": "TL-ACC-301",
        "category": "cables",
        "name": "USB-C ↔ USB-C 1 m",
        "description": "60W rated, data-capable. Black braided.",
        "tags": ["usb-c"],
        "price": 5.00,
        "stock": "in_stock",
    },
    {
        "sku": "TL-ACC-302",
        "category": "cables",
        "name": "5V 2.5A bench supply",
        "description": "Regulated 5V supply with screw terminals and 5.5/2.1 mm barrel. CE marked.",
        "tags": ["power"],
        "price": 12.40,
        "stock": "in_stock",
    },
    {
        "sku": "TL-ACC-303",
        "category": "cables",
        "name": "Dupont jumper kit (120 pc)",
        "description": "M/M, M/F, F/F — 20 cm each. Rainbow.",
        "tags": ["jumpers", "proto"],
        "price": 6.20,
        "stock": "in_stock",
    },
    # ── Tools (3) ────────────────────────────────────────────────────────────
    {
        "sku": "TL-TLS-401",
        "category": "tools",
        "name": "TS101 Soldering Iron",
        "description": "USB-C PD soldering iron, 65W. Pinecil-class with metric build quality.",
        "tags": ["solder"],
        "price": 89.00,
        "stock": "in_stock",
        "badge": "workshop_favourite",
    },
    {
        "sku": "TL-TLS-402",
        "category": "tools",
        "name": "Logic Analyzer",
        "description": "8-ch 24 MS/s, Saleae-compatible. Comes with grabber clips and a hard case.",
        "tags": ["debug", "logic"],
        "price": 22.00,
        "stock": "in_stock",
        "tutorial_paths": ["mqtt-qos-deep-dive"],
    },
    {
        "sku": "TL-TLS-403",
        "category": "tools",
        "name": "Precision driver set",
        "description": "24 bits including JIS, Torx, Pentalobe. Magnetic shaft, anti-roll grip.",
        "tags": ["tools"],
        "price": 18.50,
        "stock": "in_stock",
    },
]


async def ensure_indexes() -> None:
    db = get_db()
    # A part number belongs to one product of the shop; a deleted product, kept
    # as inactive, gives its number back. Made before the older index goes, so
    # that two products can't take one number in between.
    await db.shop_products.create_index(
        "sku",
        unique=True,
        partialFilterExpression={"is_active": True},
        name="sku_active",
    )
    try:
        await db.shop_products.drop_index("sku_1")  # unique over every product
    except OperationFailure as exc:
        if exc.code not in (26, 27):  # no such collection or index: gone already
            raise
    await db.shop_products.create_index("badge")
    await db.shop_products.create_index("is_active")
    # Compound index covering the most common admin filter combos (category + stock + sort fields)
    await db.shop_products.create_index([("category", 1), ("stock", 1), ("sku", 1)])
    await db.shop_products.create_index([("category", 1), ("stock", 1), ("price", 1)])
    await db.shop_products.create_index([("category", 1), ("stock", 1), ("name", 1)])
    # Full-text index for search with custom weights.
    # Drop the old auto-named index if it exists so we can create the weighted one.
    try:
        await db.shop_products.drop_index("name_text_description_text_tags_text")
    except Exception:
        pass  # index didn't exist or already gone
    await db.shop_products.create_index(
        [("name", "text"), ("description", "text"), ("sku", "text"), ("tags", "text")],
        weights={"name": 10, "sku": 8, "tags": 4, "description": 1},
        name="products_text_search",
    )


async def seed_products() -> None:
    db = get_db()
    existing = await db.shop_products.count_documents({})
    if existing > 0:
        return

    now = _now()
    docs: list[Document] = []
    for p in SEED_PRODUCTS:
        docs.append(
            {
                **p,
                "tags": p.get("tags", []),
                "tutorial_paths": p.get("tutorial_paths", []),
                "stock_count": p.get("stock_count"),
                "badge": p.get("badge"),
                "bundle_savings": p.get("bundle_savings"),
                "is_active": True,
                "created_at": now,
                "updated_at": now,
            }
        )
    if not docs:
        return
    # Every uvicorn worker runs this at startup. On an empty database they race
    # past the count check above; the unique sku index keeps one copy and the
    # loser's duplicate-key errors are expected. Anything else still raises.
    try:
        await db.shop_products.insert_many(docs, ordered=False)
    except BulkWriteError as exc:
        details = exc.details or {}
        only_duplicates = all(
            e.get("code") == 11000 for e in details.get("writeErrors", [])
        )
        if not only_duplicates or details.get("writeConcernErrors"):
            raise
