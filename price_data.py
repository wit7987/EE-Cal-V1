"""
Default price table — sourced from WAYZIM project supplier quotations (2026).
All prices in THB. Users can override these in the UI.
Sources: wiki/work/ee-wayzim-supplier-quotations.md, ee-wayzim-pricing-estimate.md
"""

# ─── Circuit Breakers ────────────────────────────────────────────────────────

# Schneider Easy9 / Acti9 MCB (1P/3P), list price × (1 - 0.60 discount)
# Approximate street prices for budgeting
MCB_1P_PRICE: dict[float, float] = {
    6:   85,
    10:  85,
    16:  95,
    20:  100,
    25:  110,
    32:  120,
    40:  140,
    50:  160,
    63:  200,
}

MCB_3P_PRICE: dict[float, float] = {
    6:   220,
    10:  220,
    16:  240,
    20:  260,
    25:  280,
    32:  320,
    40:  380,
    50:  440,
    63:  520,
}

# MPCB (Motor Protection Circuit Breaker) — estimated, 3P
MPCB_3P_PRICE: dict[float, float] = {
    # kW: price THB (GV2 series approx)
    0.37: 850,
    0.55: 900,
    0.75: 950,
    1.1:  1000,
    1.5:  1100,
    2.2:  1200,
    3.0:  1400,
    4.0:  1600,
    5.5:  1900,
    7.5:  2200,
    11.0: 2800,
    15.0: 3400,
    18.5: 4000,
    22.0: 4600,
    30.0: 5500,
    37.0: 6500,
    45.0: 7800,
    55.0: 9500,
}

# MCCB (Molded Case Circuit Breaker) 3P
MCCB_3P_PRICE: dict[float, float] = {
    80:   1800,
    100:  2200,
    125:  2600,
    150:  3000,
    200:  4500,
    250:  5500,
    300:  7000,
    400:  9000,
    500:  12000,
    630:  16000,
    800:  22000,
    1000: 30000,
}

# ─── Inverters (VSD/VFD) ────────────────────────────────────────────────────
# Schneider ATV320 — prices from WAYZIM Rev.2 negotiated quotation (2026-04)
# kW: price THB
INVERTER_PRICE: dict[float, float] = {
    0.18: 4500,
    0.37: 4800,
    0.55: 5100,
    0.75: 5500,
    1.1:  5900,
    1.5:  6100,   # ATV320U15N4C — Rev.2 price
    2.2:  7950,   # ATV320U22N4C — Rev.2 price
    3.0:  9200,
    4.0:  11500,
    5.5:  14000,
    7.5:  17500,
    11.0: 24000,
    15.0: 32000,
    18.5: 38000,
    22.0: 45000,
    30.0: 62000,
    37.0: 76000,
    45.0: 90000,
    55.0: 110000,
    75.0: 145000,
}

# ─── Inverter brands ─────────────────────────────────────────────────────────
# Sumitomo Optidrive E3 — actual WAYZIM purchase prices (1.5/2.2kW) +
# price-list -40% for other sizes (from wiki: ee-wayzim-pricing-estimate)
INVERTER_SUMITOMO_E3: dict[float, float] = {
    0.37: 5500,
    0.75: 5880,
    1.5:  6350,   # ราคาซื้อจริง WAYZIM
    2.2:  8260,   # ราคาซื้อจริง WAYZIM
    4.0:  9120,
    5.5:  12060,
    7.5:  13140,
    11.0: 22000,
    15.0: 30000,
    18.5: 36000,
    22.0: 43000,
}

# Brand table: explicit price dict, or price factor vs Schneider ATV320 base
INVERTER_BRANDS: dict[str, dict] = {
    "Schneider ATV320":   {"table": INVERTER_PRICE},
    "Sumitomo E3":        {"table": INVERTER_SUMITOMO_E3},
    "Mitsubishi FR-D700": {"factor": 1.05},
    "Delta MS300":        {"factor": 0.80},
    "ABB ACS355":         {"factor": 1.15},
    "Yaskawa V1000":      {"factor": 1.10},
    "INVT GD20":          {"factor": 0.65},
}

INVERTER_BRAND_OPTIONS = list(INVERTER_BRANDS.keys())
DEFAULT_VSD_BRAND = "Schneider ATV320"

# ─── Soft Starters (Schneider ATS01 / ABB PSR class, estimate) ──────────────
SOFTSTART_PRICE: dict[float, float] = {
    0.75: 4200,
    1.5:  4500,
    2.2:  4800,
    4.0:  5500,
    5.5:  6500,
    7.5:  7500,
    11.0: 9500,
    15.0: 12000,
    18.5: 14000,
    22.0: 16000,
    30.0: 21000,
    37.0: 26000,
    45.0: 32000,
    55.0: 40000,
}


def get_softstart_price(kw: float) -> float:
    return SOFTSTART_PRICE.get(kw, _nearest(SOFTSTART_PRICE, kw))

# ─── Contactors ─────────────────────────────────────────────────────────────
# Schneider LC1D series (24V DC coil), approx 60% off list
# kW: price THB
CONTACTOR_PRICE: dict[float, float] = {
    0.37: 380,
    0.55: 380,
    0.75: 380,
    1.1:  380,
    1.5:  400,
    2.2:  420,
    3.0:  450,
    4.0:  520,
    5.5:  620,
    7.5:  750,
    11.0: 1100,
    15.0: 1400,
    18.5: 1700,
    22.0: 2000,
    30.0: 2800,
    37.0: 3500,
    45.0: 4200,
    55.0: 5200,
}

# ─── Cables (THW) ────────────────────────────────────────────────────────────
# YAZAKI THW 60°C, ~45% off list. Prices per metre (3-core equivalent = 3×single)
# These are single-core prices; multiply ×3 for 3-phase circuit per metre run
THW_SINGLE_CORE_PER_M: dict[float, float] = {
    # mm²: THB/m (single core)
    1.5:  5.5,
    2.5:  8.0,
    4.0:  12.5,
    6.0:  18.0,
    10.0: 29.0,
    16.0: 45.0,
    25.0: 68.0,
    35.0: 95.0,
    50.0: 132.0,
    70.0: 185.0,
    95.0: 250.0,
    120.0: 318.0,
    150.0: 395.0,
    185.0: 490.0,
    240.0: 635.0,
}

# ─── Multi-core motor cables — price per metre of the COMPLETE cable (THB/m) ──
# These are sold per metre as one finished cable (not per single core).
# G = with green/yellow earth core.  Source: WAYZIM quotations + market 2026.
CABLE_CATALOG: dict[str, dict[float, float]] = {
    # IEC53-G (VSF flexible PVC, multicore + ground) — 3 core + ground
    "IEC53-G 3C": {
        0.5: 22.0, 0.75: 28.0, 1.0: 36.0, 1.5: 52.0, 2.5: 90.0,
        4.0: 135.0, 6.0: 195.0, 10.0: 310.0, 16.0: 470.0, 25.0: 720.0,
        35.0: 980.0, 50.0: 1320.0,
    },
    # IEC53-G 2 core + ground (single-phase / 2-wire motor)
    "IEC53-G 2C": {
        0.5: 16.0, 0.75: 20.0, 1.0: 26.0, 1.5: 37.0, 2.5: 62.0,
        4.0: 92.0, 6.0: 135.0, 10.0: 215.0, 16.0: 325.0, 25.0: 500.0,
    },
    # VCT-G (flexible PVC sheathed, multicore + ground) — 3 core + ground
    "VCT-G 3C": {
        1.0: 42.0, 1.5: 58.0, 2.5: 100.0, 4.0: 150.0, 6.0: 215.0,
        10.0: 345.0, 16.0: 525.0, 25.0: 800.0, 35.0: 1080.0, 50.0: 1450.0,
    },
    # VCT-G 4 core + ground
    "VCT-G 4C": {
        1.0: 55.0, 1.5: 75.0, 2.5: 130.0, 4.0: 195.0, 6.0: 280.0,
        10.0: 450.0, 16.0: 685.0, 25.0: 1040.0, 35.0: 1400.0, 50.0: 1880.0,
    },
    # ÖLFLEX JZ-500 (LAPP control cable, 4 core w/ green-yellow ground)
    "JZ-500 4G": {
        0.5: 32.0, 0.75: 40.0, 1.0: 52.0, 1.5: 60.0, 2.5: 77.0,
        4.0: 118.0, 6.0: 170.0, 10.0: 270.0, 16.0: 410.0, 25.0: 630.0,
    },
}

# List of selectable cable types (THW is computed from single cores)
CABLE_TYPE_OPTIONS = [
    "THW 3C (ในท่อ)",
    "IEC53-G 3C",
    "IEC53-G 2C",
    "VCT-G 3C",
    "VCT-G 4C",
    "JZ-500 4G",
]

# ─── Terminals & Accessories ─────────────────────────────────────────────────
# Phoenix Contact PT series (from WAYZIM quotation, IE supplier)
TERMINAL_PRICE: dict[str, float] = {
    "PT 2.5 (Phoenix)":    18.0,    # per piece
    "PT 4.0 (Phoenix)":    22.0,
    "PT 6.0 (Phoenix)":    28.0,
    "PT 10.0 (Phoenix)":   45.0,
    "PT 16.0 (Phoenix)":   68.0,
    "PT 25.0 (Phoenix)":   95.0,
    "PTPOWER 35 (Phoenix)": 140.0,
    "PTPOWER 50 (Phoenix)": 185.0,
    "D-PT 2.5 E/S (end)":  8.0,
    "TS 35 DIN rail/m":    75.0,
}

# Weidmuller A2T series (alternative)
TERMINAL_WEIDMULLER: dict[str, float] = {
    "A2T 2.5":  40.0,
    "A2T 4.0":  50.0,
    "A2T 6.0":  62.0,
    "A2T 10.0": 90.0,
}

# ─── Field Sensors & Input Devices ───────────────────────────────────────────
# Default I/O type and unit price (THB) — from WAYZIM data + market 2026
SENSOR_CATALOG: dict[str, dict] = {
    "Photosensor (Pepperl ML100)": {"io": "DI", "price": 1250},
    "Photoelectric retro-reflect": {"io": "DI", "price": 950},
    "Proximity sensor (inductive)": {"io": "DI", "price": 480},
    "Proximity sensor (capacitive)": {"io": "DI", "price": 650},
    "Fiber optic sensor + amp":     {"io": "DI", "price": 2600},
    "Limit switch":                 {"io": "DI", "price": 350},
    "Barcode Scanner (industrial)": {"io": "Comm", "price": 22000},
    "QR/2D Code Scanner":           {"io": "Comm", "price": 28000},
    "Area/Light curtain":           {"io": "DI", "price": 8500},
    "Pressure sensor (4-20mA)":     {"io": "AI", "price": 2800},
    "Temperature sensor (PT100)":   {"io": "AI", "price": 1200},
    "Load cell + transmitter":      {"io": "AI", "price": 4500},
    "Rotary encoder":               {"io": "DI", "price": 3500},
    "Reflector (for photosensor)":  {"io": "-",  "price": 180},
}

SENSOR_TYPE_OPTIONS = list(SENSOR_CATALOG.keys())
SENSOR_IO_OPTIONS = ["DI", "AI", "Comm", "-"]


def get_sensor_price(sensor_type: str) -> float:
    info = SENSOR_CATALOG.get(sensor_type)
    return info["price"] if info else 0.0


def get_sensor_default_io(sensor_type: str) -> str:
    info = SENSOR_CATALOG.get(sensor_type)
    return info["io"] if info else "DI"


# ─── PLC Siemens S7-1200 ─────────────────────────────────────────────────────
PLC_PRICE: dict[str, float] = {
    "S7-1212C DC/DC/DC":    8500,
    "S7-1214C DC/DC/DC":   12500,
    "S7-1214C DC/DC/Relay": 13500,
    "S7-1215C DC/DC/DC":   16500,
    "SM1223 16DI/16DQ":     7600,   # 6ES7223-1PL32 (datasheet, WAYZIM)
    "SM1221 16DI":          4800,   # 6ES7221-1BH32 (datasheet, WAYZIM)
    "SM1222 16DQ":          5200,
    "SM1234 4AI/2AQ":       8500,
    "SM1231 4AI":           7200,
    "KTP700 Basic HMI":    22000,
    "KTP1000 Basic HMI":   35000,
}

# ─── Sensor / Control signal cables — price per metre of complete cable (THB/m) ─
# G = with green/yellow earth.  ÖLFLEX FLEX-OZ (unnumbered) / FLEX-JZ (numbered),
# VCTF flexible, CY shielded.  Source: WAYZIM (IPT-Kabel) + market 2026.
SENSOR_CABLE_CATALOG: dict[str, float] = {
    "FLEX-OZ 2C 0.5":    10.5,
    "FLEX-OZ 3C 0.5":    13.37,   # WAYZIM quoted
    "FLEX-OZ 4C 0.5":    17.0,
    "FLEX-JZ 3G 0.75":   22.0,
    "FLEX-JZ 4G 0.75":   28.0,
    "FLEX-JZ 5G 0.75":   34.0,
    "FLEX-JZ 3G 1.0":    28.0,
    "FLEX-JZ 4G 1.0":    36.0,
    "FLEX-JZ 7G 1.0":    58.0,
    "FLEX-JZ 4G 1.5":    48.0,
    "VCTF 3C 0.75":      18.0,
    "VCTF 4C 0.75":      23.0,
    "Shielded CY 3C 0.5": 28.0,
    "Shielded CY 4C 0.5": 35.0,
}

SENSOR_CABLE_OPTIONS = list(SENSOR_CABLE_CATALOG.keys())
SENSOR_CABLE_PER_M = 22.0  # fallback default


def get_sensor_cable_price(cable_type: str) -> float:
    return SENSOR_CABLE_CATALOG.get(cable_type, SENSOR_CABLE_PER_M)


def get_single_core_price(mm2: float) -> float:
    """THW single-core price per metre (used for N and PE conductors)."""
    return THW_SINGLE_CORE_PER_M.get(mm2, _nearest(THW_SINGLE_CORE_PER_M, mm2))


# ─── Interface relays (Schneider Harmony RXG) ────────────────────────────────
RELAY_RXG26BD_PRICE = 220.0   # RXG26BD relay 24VDC 2C/O 5A w/ LED
SOCKET_RGZE08E_PRICE = 140.0  # RGZE08E screw-clamp socket for RXG2

# ─── Standard protection devices (every panel) ───────────────────────────────
ABB_E91_FUSE_PRICE = 185.0    # ABB E 91/32 fuse switch disconnector (1-pole holder)
ABB_E9F10_LINK_PRICE = 35.0   # E 9F10 cylindrical fuse link 10×38mm (gG)
WOP4_PRICE = 950.0            # WIP W-OP4 phase protection relay + volt meter

# ─── MCC Panel & Enclosure ───────────────────────────────────────────────────
PANEL_PRICE: dict[str, float] = {
    "Free-stand enclosure 1000×800×400 (IP54)":  8500,
    "Free-stand enclosure 1200×800×400 (IP54)": 10500,
    "Free-stand enclosure 1600×800×400 (IP54)": 13500,
    "Wall-mount enclosure 600×500×200 (IP65)":   3800,
    "Wall-mount enclosure 800×600×250 (IP65)":   5200,
    "Meter (kWh, 3P Eastron SDM630)":            2800,
    "Power supply 24VDC 5A":                     1800,
    "Power supply 24VDC 10A":                    2800,
    "Selector switch 3-position":                 320,
    "Pilot lamp LED 22mm":                        180,
    "E-stop 40mm mushroom":                       450,
    "Buzzer 24VDC":                               380,
    "Cable duct 40×40/m":                          45,
    "Cable duct 60×60/m":                          68,
    "Cable duct 80×80/m":                          90,
    "Copper busbar 25×3/m":                       350,
    "Copper busbar 40×5/m":                       680,
}

# ─── Conduit & Wireway (per metre, THB) ──────────────────────────────────────
# Steel conduit EMT/IMC by trade size label
CONDUIT_PRICE_PER_M: dict[str, float] = {
    '1/2" (15mm)':    35,
    '3/4" (20mm)':    45,
    '1" (25mm)':      62,
    '1-1/4" (32mm)':  88,
    '1-1/2" (40mm)':  110,
    '2" (50mm)':      155,
    '2-1/2" (65mm)':  235,
    '3" (80mm)':      330,
    '4" (100mm)':     520,
}

# Wireway / cable trunking (galvanized) by W×H size, per metre
WIREWAY_PRICE_PER_M: dict[str, float] = {
    "50×50":   180,
    "75×75":   260,
    "100×100": 380,
    "100×150": 480,
    "150×150": 620,
    "200×100": 560,
    "200×150": 720,
    "200×200": 880,
    "300×150": 980,
    "300×200": 1180,
    "400×200": 1480,
}


def get_conduit_price_per_m(label: str) -> float:
    return CONDUIT_PRICE_PER_M.get(label.replace(" (≥)", ""), 0.0)


def get_wireway_price_per_m(label: str) -> float:
    return WIREWAY_PRICE_PER_M.get(label.replace(" (≥)", ""), 0.0)


# ─── Labour & Installation ────────────────────────────────────────────────────
LABOUR_RATE: dict[str, float] = {
    "Panel wiring (per CB/contactor)":   250,
    "Panel wiring (per motor circuit)":  800,
    "Cable pulling (per metre, branch)":  25,
    "Cable pulling (per metre, main)":    35,
    "Conduit install (per metre)":        40,
    "Cable lug crimping (per lug)":       30,
    "Panel assembly (per day/person)":  2500,
    "PLC programming (per day)":        4500,
    "Commissioning (per motor)":        1200,
}


def get_cb_price(at: float, poles: int = 3, is_mccb: bool = False) -> float:
    """Look up CB price by AT and pole count."""
    if is_mccb or at > 63:
        return MCCB_3P_PRICE.get(at, _nearest(MCCB_3P_PRICE, at))
    if poles == 3:
        return MCB_3P_PRICE.get(at, _nearest(MCB_3P_PRICE, at))
    return MCB_1P_PRICE.get(at, _nearest(MCB_1P_PRICE, at))


def get_inverter_price(kw: float, brand: str = DEFAULT_VSD_BRAND) -> float:
    """Inverter price by kW and brand (explicit table, or factor vs ATV320 base)."""
    info = INVERTER_BRANDS.get(brand, INVERTER_BRANDS[DEFAULT_VSD_BRAND])
    if "table" in info:
        table = info["table"]
        return table.get(kw, _nearest(table, kw))
    base = INVERTER_PRICE.get(kw, _nearest(INVERTER_PRICE, kw))
    return round(base * info.get("factor", 1.0))


def get_contactor_price(kw: float) -> float:
    return CONTACTOR_PRICE.get(kw, _nearest(CONTACTOR_PRICE, kw))


def get_cable_price_per_m(mm2: float, cable_type: str = "THW 3C (ในท่อ)") -> float:
    """
    Price per metre of a complete motor circuit cable.
    - "THW 3C (ในท่อ)" → 3 × single-core THW (L1,L2,L3 in conduit)
    - other types     → looked up from CABLE_CATALOG (price = whole cable/metre)
    """
    if cable_type.startswith("THW"):
        unit = THW_SINGLE_CORE_PER_M.get(mm2, _nearest(THW_SINGLE_CORE_PER_M, mm2))
        return unit * 3
    catalog = CABLE_CATALOG.get(cable_type)
    if catalog is None:
        # Fallback to THW if an unknown type is passed
        unit = THW_SINGLE_CORE_PER_M.get(mm2, _nearest(THW_SINGLE_CORE_PER_M, mm2))
        return unit * 3
    return catalog.get(mm2, _nearest(catalog, mm2))


def _nearest(price_dict: dict, key: float) -> float:
    """Return value for the nearest key ≥ requested key."""
    for k in sorted(price_dict.keys()):
        if k >= key:
            return price_dict[k]
    return price_dict[max(price_dict.keys())]
