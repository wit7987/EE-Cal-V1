"""
Electrical Load Schedule Calculations
Standards: วสท. (EIT) Thai Electrical Engineering Standard
"""

import math
from dataclasses import dataclass, field
from typing import Literal

# ─── Constants ──────────────────────────────────────────────────────────────
SQRT3 = math.sqrt(3)
VOLTAGE_3PH = 380  # V line-to-line
VOLTAGE_1PH = 230  # V line-to-neutral (single phase)
DEFAULT_PF = 0.85
DEFAULT_EFF = 0.90
DEFAULT_DF = 0.80  # Demand factor for main feeder (วสท. 6.3.22)

# วสท. ตาราง 5-20: THW (Cu/PVC 70°C) @40°C — กลุ่มที่ 2 (ในท่อในอากาศ),
# 3 ตัวนำกระแส, แกนเดียว (3-phase, single-core in conduit). หน่วย A.
THW_AMPACITY = {
    1.5: 13,
    2.5: 18,
    4.0: 24,
    6.0: 31,
    10.0: 44,
    16.0: 59,
    25.0: 77,
    35.0: 96,
    50.0: 117,
    70.0: 149,
    95.0: 180,
    120.0: 208,
    150.0: 228,
    185.0: 258,
    240.0: 301,
    300.0: 343,
    400.0: 406,
    500.0: 464,
}

# Standard circuit breaker AT ratings (A)
STANDARD_CB_AT = [6, 10, 16, 20, 25, 32, 40, 50, 63, 80, 100, 125, 150, 175,
                  200, 225, 250, 300, 350, 400, 500, 630, 800, 1000, 1250, 1600]

# ─── ตารางที่ 8.1: พิกัดกระแสโหลดเต็มที่มอเตอร์เหนี่ยวนำ (A) ─────────────────
# แหล่ง: หนังสือออกแบบ บทที่ 8 วงจรย่อยและสายป้อนมอเตอร์ หน้า 245 (ingest 2026-07-12)
# ใช้ค่าจากตารางสำหรับ sizing สาย/CB มอเตอร์ขนาดมาตรฐาน (แนวทาง วสท.);
# kW ที่ไม่ตรงตาราง → fallback เป็นสูตร
# มอเตอร์ 3 เฟส 4 ขั้ว 50 Hz — kW: (HP, A@230V, A@380V, A@400V)
MOTOR_FLC_3PH = {
    0.37: (0.5, 2.0, 1.0, 1.0),
    0.55: (0.75, 2.8, 1.6, 1.5),
    0.75: (1.0, 3.6, 2.0, 1.9),
    1.1: (1.5, 5.2, 2.6, 2.5),
    1.5: (2.0, 6.8, 3.5, 3.4),
    2.2: (3.0, 9.6, 5.0, 4.8),
    3.0: (4.0, 11.0, 6.6, 6.3),
    3.7: (5.0, 15.0, 7.7, 7.4),
    4.0: (5.5, 12.0, 8.5, 8.1),   # 230V=12 ตามหนังสือ — ผิดลำดับจาก 3.7kW=15A (ตรวจสอบต้นฉบับ)
    5.5: (7.5, 22.0, 11.0, 11.0),
    7.5: (10.0, 28.0, 15.0, 15.0),
    9.0: (12.0, 33.0, 18.0, 17.0),
    11.0: (15.0, 42.0, 22.0, 21.0),
    15.0: (20.0, 54.0, 30.0, 28.0),
    18.5: (25.0, 68.0, 37.0, 35.0),
    22.0: (30.0, 80.0, 44.0, 42.0),
    30.0: (40.0, 104.0, 59.0, 57.0),
    37.0: (50.0, 130.0, 72.0, 69.0),
    45.0: (60.0, 154.0, 85.0, 81.0),
    55.0: (75.0, 192.0, 104.0, 100.0),
    75.0: (100.0, 248.0, 138.0, 131.0),
    90.0: (125.0, 312.0, 170.0, 162.0),
    110.0: (150.0, 360.0, 205.0, 195.0),
    132.0: (180.0, 430.0, 245.0, 233.0),
    147.0: (200.0, 480.0, 273.0, 259.0),
    160.0: (220.0, 522.0, 300.0, 285.0),
    185.0: (250.0, 600.0, 342.0, 325.0),
    200.0: (270.0, 648.0, 370.0, 352.0),
}

# มอเตอร์ 1 เฟส — kW: (HP, A@230V, A@240V)
MOTOR_FLC_1PH = {
    0.37: (0.5, 3.9, 3.6),
    0.55: (0.75, 5.2, 4.8),
    0.75: (1.0, 6.6, 6.1),
    1.1: (1.5, 9.6, 8.8),
    1.5: (2.0, 13.0, 12.0),
    1.8: (2.5, 16.0, 14.0),
    2.2: (3.0, 19.0, 17.0),
    3.0: (4.0, 24.0, 22.0),
    4.0: (5.5, 30.0, 27.0),
    4.4: (6.0, 35.0, 32.0),
    5.2: (7.0, 40.0, 36.0),
    5.5: (7.5, 42.0, 39.0),
    6.0: (8.0, 44.0, 41.0),
    7.0: (9.0, 49.0, 45.0),
    7.5: (10.0, 54.0, 50.0),
}

_FLC_3PH_VCOL = {230: 1, 380: 2, 400: 3}
_FLC_1PH_VCOL = {230: 1, 240: 2}


def _flc_lookup(table: dict, vcols: dict, kw: float, voltage: float) -> float | None:
    col = vcols.get(int(round(voltage)))
    if col is None:
        return None
    for k, row in table.items():
        if abs(k - kw) < 0.005:
            return float(row[col])
    return None


def motor_flc_3ph(kw: float, voltage: float = 380) -> float | None:
    """FLA มอเตอร์ 3 เฟส จากตาราง 8.1 — None ถ้า kW/แรงดันไม่อยู่ในตาราง"""
    return _flc_lookup(MOTOR_FLC_3PH, _FLC_3PH_VCOL, kw, voltage)


def motor_flc_1ph(kw: float, voltage: float = 230) -> float | None:
    """FLA มอเตอร์ 1 เฟส จากตาราง 8.1 — None ถ้า kW/แรงดันไม่อยู่ในตาราง"""
    return _flc_lookup(MOTOR_FLC_1PH, _FLC_1PH_VCOL, kw, voltage)

# ─── Voltage drop tables: mV/A/m, copper PVC 70°C (วสท. ตาราง ฐ.2 style) ────
# 3-phase (line-to-line) and 1-phase (line-neutral, ไป-กลับ)
MVAM_3PH = {
    1.5: 25.0, 2.5: 15.0, 4.0: 9.5, 6.0: 6.4, 10.0: 3.8, 16.0: 2.4,
    25.0: 1.50, 35.0: 1.10, 50.0: 0.81, 70.0: 0.57, 95.0: 0.43,
    120.0: 0.35, 150.0: 0.29, 185.0: 0.25, 240.0: 0.21,
}
MVAM_1PH = {
    1.5: 29.0, 2.5: 18.0, 4.0: 11.0, 6.0: 7.3, 10.0: 4.4, 16.0: 2.8,
    25.0: 1.75, 35.0: 1.25, 50.0: 0.94, 70.0: 0.66, 95.0: 0.50,
    120.0: 0.41, 150.0: 0.34, 185.0: 0.29, 240.0: 0.24,
}

VD_LIMIT_BRANCH = 3.0   # % — branch/feeder แต่ละช่วง (วสท.)
VD_LIMIT_TOTAL = 5.0    # % — รวมทั้งระบบ (กฎหมาย)

# ─── PE (สายดินบริภัณฑ์) ตามขนาด CB — วสท. ตาราง 4-2 ─────────────────────────
PE_TABLE = [  # (max_CB_AT, PE_mm2)
    (16, 1.5), (20, 2.5), (40, 4.0), (70, 6.0), (100, 10.0),
    (200, 16.0), (400, 25.0), (500, 35.0), (800, 50.0),
    (1000, 70.0), (1250, 95.0), (2000, 120.0),
]


def pe_size_for_cb(cb_at: float) -> float:
    """PE conductor size from main CB AT (วสท. ตาราง 4-2)."""
    for limit, mm2 in PE_TABLE:
        if cb_at <= limit:
            return mm2
    return 120.0


def voltage_drop_v(mm2: float, current_a: float, length_m: float,
                   phases: int = 3) -> float:
    """VD (volts) = mV/A/m × I × L / 1000 — PF ไม่มีผล (คิดจากกระแสจริง)"""
    table = MVAM_3PH if phases == 3 else MVAM_1PH
    mvam = table.get(mm2)
    if mvam is None:  # nearest size fallback
        mvam = table[min(table, key=lambda k: abs(k - mm2))]
    return mvam * current_a * length_m / 1000.0


def vd_percent(vd_volts: float, phases: int = 3) -> float:
    base = VOLTAGE_3PH if phases == 3 else VOLTAGE_1PH
    return vd_volts / base * 100.0


def cable_for_vd(current_a: float, length_m: float, limit_pct: float = VD_LIMIT_BRANCH,
                 phases: int = 3, min_mm2: float = 2.5) -> float:
    """Smallest cable that keeps %VD within limit (suggestion helper)."""
    table = MVAM_3PH if phases == 3 else MVAM_1PH
    base = VOLTAGE_3PH if phases == 3 else VOLTAGE_1PH
    for mm2 in sorted(table):
        if mm2 < min_mm2:
            continue
        vd = table[mm2] * current_a * length_m / 1000.0
        if vd / base * 100.0 <= limit_pct:
            return mm2
    return max(table)

# ─── Conduit / Wireway sizing data ──────────────────────────────────────────
# Overall cross-sectional area of a single THW (60227 IEC 01, 450/750V 70°C)
# conductor incl. insulation, mm².  Used for raceway fill calculation.
# Values from R3 conduit-fill table (5.1 ตารางท่อร้อยสาย_R3.xlsx, sheet THW).
THW_OVERALL_AREA = {
    1.5: 8.55, 2.5: 12.56, 4.0: 16.61, 6.0: 21.23, 10.0: 35.24, 16.0: 47.76,
    25.0: 73.86, 35.0: 93.27, 50.0: 128.61, 70.0: 167.33, 95.0: 229.54,
    120.0: 277.45, 150.0: 342.9, 185.0: 426.17, 240.0: 555.43, 300.0: 687.79,
    400.0: 865.26, 500.0: 1133.54,
}

# Standard steel conduit (RSC/IMC) internal cross-section area, mm².
# (label, internal_area_mm2) — from R3 table (trade size ↔ ID mm: 1/2"=15 …
# 4"=100). R3 "40% FILLED" values = these areas × 0.40.
CONDUIT_SIZES = [
    ('1/2" (15mm)', 176.625),
    ('3/4" (20mm)', 314.0),
    ('1" (25mm)', 490.625),
    ('1-1/4" (32mm)', 803.84),
    ('1-1/2" (40mm)', 1256.0),
    ('2" (50mm)', 1962.5),
    ('2-1/2" (65mm)', 3316.625),
    ('3" (80mm)', 5024.0),
    ('3-1/2" (90mm)', 6358.5),
    ('4" (100mm)', 7850.0),
    ('5" (125mm)', 12265.625),
    ('6" (150mm)', 17662.5),
]

# Standard wireway / cable trunking — cross-section area, mm²
# (label WxH mm, area_mm2) — sorted ascending by area
WIREWAY_SIZES = [
    ("50×50", 2500),
    ("75×75", 5625),
    ("100×100", 10000),
    ("100×150", 15000),
    ("150×150", 22500),
    ("200×100", 20000),
    ("200×150", 30000),
    ("200×200", 40000),
    ("300×150", 45000),
    ("300×200", 60000),
    ("400×200", 80000),
]

# Multicore cable jacket/filler factor — overall bundle area vs sum of cores
MULTICORE_FACTOR = 1.4

# Raceway fill limits (วสท./NEC Ch.9)
FILL_1_COND = 0.53   # single cable
FILL_2_COND = 0.31   # 2 conductors
FILL_3_COND = 0.40   # ≥3 conductors
FILL_WIREWAY = 0.20  # wireway/trunking (≤30 conductors)

ControlType = Literal["DOL", "VSD", "Y-D", "SS"]


def wireway_inch_label(label: str) -> str:
    """Append inch equivalent to a mm wireway label, e.g. '200×150' → '200×150 mm (8\"×6\")'."""
    suffix = " (≥)" if "(≥)" in label else ""
    base = label.replace(" (≥)", "").strip()
    try:
        w, h = base.split("×")
        wi = round(int(w) / 25.4)
        hi = round(int(h) / 25.4)
        return f'{base} mm ({wi}"×{hi}"){suffix}'
    except Exception:
        return label


def cores_from_cable_type(cable_type: str) -> int:
    """Extract conductor count from a cable type name (e.g. '3C'→3, '4G'→4)."""
    import re
    m = re.search(r"(\d+)\s*[CG]", cable_type)
    return int(m.group(1)) if m else 3


def is_multicore(cable_type: str) -> bool:
    """True if the cable is a single jacketed multicore (not loose THW cores)."""
    return not cable_type.startswith("THW")


def cable_bundle_area(mm2: float, cable_type: str) -> float:
    """
    Total cross-section area (mm²) occupied by one motor's cable run.
    - THW: n single cores → n × THW_overall_area
    - Multicore: one jacketed cable → n × core_area × jacket factor
    """
    n = cores_from_cable_type(cable_type)
    core_area = THW_OVERALL_AREA.get(mm2, THW_OVERALL_AREA[max(THW_OVERALL_AREA)])
    if is_multicore(cable_type):
        return n * core_area * MULTICORE_FACTOR
    return n * core_area


def conduit_for_cable(mm2: float, cable_type: str) -> tuple[str, float]:
    """
    Pick the smallest standard conduit for one motor's cable.
    Returns (conduit_label, fill_percent_used).
    """
    n = cores_from_cable_type(cable_type)
    bundle = cable_bundle_area(mm2, cable_type)

    if is_multicore(cable_type):
        fill_limit = FILL_1_COND          # single jacketed cable
    elif n >= 3:
        fill_limit = FILL_3_COND
    elif n == 2:
        fill_limit = FILL_2_COND
    else:
        fill_limit = FILL_1_COND

    for label, area in CONDUIT_SIZES:
        if area * fill_limit >= bundle:
            used_pct = bundle / area * 100
            return label, used_pct
    # Larger than biggest standard — return biggest with actual %
    label, area = CONDUIT_SIZES[-1]
    return label + " (≥)", bundle / area * 100


def wireway_for_cables(items: list[tuple[float, str, int]]) -> tuple[str, float, float]:
    """
    Pick the smallest wireway holding ALL motor cables at 20% fill.
    items: list of (mm2, cable_type, qty)
    Returns (wireway_label, total_cable_area_mm2, fill_percent_used).
    """
    total_area = 0.0
    for mm2, cable_type, qty in items:
        total_area += cable_bundle_area(mm2, cable_type) * qty

    for label, area in sorted(WIREWAY_SIZES, key=lambda x: x[1]):
        if area * FILL_WIREWAY >= total_area:
            return label, total_area, total_area / area * 100
    label, area = sorted(WIREWAY_SIZES, key=lambda x: x[1])[-1]
    return label + " (≥)", total_area, total_area / area * 100


@dataclass
class MotorLoad:
    name: str
    kw: float
    qty: int
    control: ControlType
    cable_length_m: float = 50.0
    pf: float = DEFAULT_PF
    eff: float = DEFAULT_EFF
    cable_type: str = "THW 3C (ในท่อ)"
    vsd_brand: str = "Schneider ATV320"   # used only when control == "VSD"
    voltage: float = VOLTAGE_3PH          # line-to-line system voltage

    @property
    def flc_table(self) -> float | None:
        """FLA จากตาราง 8.1 (230/380/400V) — None ถ้า kW ไม่ตรงขนาดมาตรฐาน"""
        return motor_flc_3ph(self.kw, self.voltage)

    @property
    def fla(self) -> float:
        """Full Load Ampere per motor (3-phase) — ตาราง 8.1 ก่อน, สูตร fallback"""
        t = self.flc_table
        if t is not None:
            return t
        return (self.kw * 1000) / (SQRT3 * self.voltage * self.eff * self.pf)

    @property
    def fla_source(self) -> str:
        return "ตาราง 8.1" if self.flc_table is not None else "สูตร"

    @property
    def branch_cb_at(self) -> float:
        """
        Branch CB sizing per motor:
        - DOL/Y-D: ≥ 2.5 × FLA (วสท. for motor starter, minimum)
        - VSD: ≥ 1.5 × FLA (inverter input protection)
        - SS (Soft Start): ≥ 2.0 × FLA (inrush limited ~3×FLA by ramp)
        Round up to next standard AT.
        """
        if self.control == "VSD":
            required = self.fla * 1.5
        elif self.control == "SS":
            required = self.fla * 2.0
        else:  # DOL, Y-D
            required = self.fla * 2.5
        return next_standard_cb(required)

    @property
    def branch_cable_mm2(self) -> float:
        """Branch cable: ampacity ≥ 1.25 × FLA, minimum 2.5 mm² (วสท. 6.3.1)"""
        required = max(self.fla * 1.25, 18.0)  # 18A = ampacity of 2.5 mm²
        return cable_for_current(required)

    @property
    def total_fla(self) -> float:
        return self.fla * self.qty


@dataclass
class SinglePhaseLoad:
    """Single-phase load: 1-phase motor, lighting, receptacle, heater, etc."""
    name: str
    watt: float                       # power in watts
    qty: int
    is_motor: bool = False
    phase: str = "AUTO"               # AUTO | L1 | L2 | L3
    voltage: float = VOLTAGE_1PH
    pf: float = 1.0
    eff: float = 1.0
    cable_type: str = "IEC53-G 2C"
    cable_length_m: float = 30.0

    @property
    def flc_table(self) -> float | None:
        """FLA มอเตอร์ 1φ จากตาราง 8.1 (230/240V) — เฉพาะ is_motor"""
        if not self.is_motor:
            return None
        return motor_flc_1ph(self.watt / 1000.0, self.voltage)

    @property
    def fla(self) -> float:
        """Full Load Ampere (single phase) — มอเตอร์ใช้ตาราง 8.1 ก่อน, สูตร fallback:
        I = P / (V × η × PF)"""
        t = self.flc_table
        if t is not None:
            return t
        return self.watt / (self.voltage * self.eff * self.pf)

    @property
    def fla_source(self) -> str:
        return "ตาราง 8.1" if self.flc_table is not None else "สูตร"

    @property
    def branch_cb_at(self) -> float:
        """1-phase motor: CB ≥ 2.5×FLA | general load: CB ≥ 1.25×FLA"""
        factor = 2.5 if self.is_motor else 1.25
        return next_standard_cb(self.fla * factor)

    @property
    def branch_cable_mm2(self) -> float:
        """Cable: ampacity ≥ 1.25 × FLA, minimum 2.5 mm²"""
        required = max(self.fla * 1.25, 18.0)
        return cable_for_current(required)

    @property
    def total_fla(self) -> float:
        return self.fla * self.qty


@dataclass
class SensorDevice:
    """Field sensor / input device: photosensor, proximity, barcode scanner, etc."""
    name: str
    sensor_type: str            # Photosensor, Proximity, Barcode Scanner, ...
    qty: int
    io_type: str = "DI"         # DI | AI | Comm
    cable_length_m: float = 10.0
    cable_type: str = "FLEX-JZ 3G 0.75"


def sensor_io_counts(sensors: list["SensorDevice"]) -> tuple[int, int, int]:
    """Return (DI, AI, Comm) totals contributed by sensors."""
    di = ai = comm = 0
    for s in sensors:
        if s.io_type == "AI":
            ai += s.qty
        elif s.io_type == "Comm":
            comm += s.qty
        else:
            di += s.qty
    return di, ai, comm


def next_standard_cb(required_a: float) -> float:
    """Return smallest standard CB AT ≥ required_a"""
    for at in STANDARD_CB_AT:
        if at >= required_a:
            return at
    return STANDARD_CB_AT[-1]


def cable_for_current(required_a: float) -> float:
    """Return smallest THW cable size whose ampacity ≥ required_a"""
    for size_mm2, ampacity in sorted(THW_AMPACITY.items()):
        if ampacity >= required_a:
            return size_mm2
    return max(THW_AMPACITY.keys())


@dataclass
class SystemSettings:
    voltage: float = VOLTAGE_3PH
    pf: float = DEFAULT_PF
    eff: float = DEFAULT_EFF
    demand_factor: float = DEFAULT_DF


@dataclass
class MotorResult:
    motor: MotorLoad
    fla: float
    total_fla: float
    branch_cb_at: float
    branch_cable_mm2: float
    branch_cable_ampacity: float
    conduit_size: str = ""
    conduit_fill_pct: float = 0.0


@dataclass
class SinglePhaseResult:
    load: SinglePhaseLoad
    fla: float
    branch_cb_at: float
    branch_cable_mm2: float
    branch_cable_ampacity: float
    conduit_size: str = ""
    conduit_fill_pct: float = 0.0
    assigned_phases: list[str] = field(default_factory=list)  # one phase per unit


@dataclass
class MainFeederResult:
    total_fla: float
    demand_fla: float          # total_fla × demand_factor
    main_cb_at: float
    main_cable_mm2: float
    main_cable_ampacity: float
    neutral_mm2: float = 0.0   # 0 = ไม่ต้องเดิน N (ไม่มีโหลด 1 เฟส)
    neutral_i: float = 0.0     # Iunbalance max (A) ที่ใช้คำนวณ N
    pe_mm2: float = 2.5        # สายดิน G ตาม วสท. ตาราง 4-2


def calculate_load_schedule(
    motors: list[MotorLoad],
    sp_loads: list[SinglePhaseLoad] | None = None,
    demand_factor: float = DEFAULT_DF,
) -> tuple[list[MotorResult], list[SinglePhaseResult], MainFeederResult, dict[str, float]]:
    """
    Full load schedule calculation (3-phase motors + single-phase loads).

    Main CB sizing (วสท. 6.3.22):
      I_main ≥ CB_largest_branch + Σ(FLA_rest) × demand_factor

    Single-phase loads with phase="AUTO" are distributed to the least-loaded
    phase for balance. Returns per-phase current totals (L1/L2/L3).
    """
    sp_loads = sp_loads or []
    results: list[MotorResult] = []

    for m in motors:
        size = m.branch_cable_mm2
        conduit_label, conduit_pct = conduit_for_cable(size, m.cable_type)
        results.append(MotorResult(
            motor=m,
            fla=m.fla,
            total_fla=m.total_fla,
            branch_cb_at=m.branch_cb_at,
            branch_cable_mm2=size,
            branch_cable_ampacity=THW_AMPACITY[size],
            conduit_size=conduit_label,
            conduit_fill_pct=conduit_pct,
        ))

    # ── Phase totals: 3-phase motors load all three phases equally ──
    phase_totals = {"L1": 0.0, "L2": 0.0, "L3": 0.0}
    for r in results:
        for ph in phase_totals:
            phase_totals[ph] += r.total_fla

    # ── Single-phase loads: size + assign phase (balance) ──
    sp_results: list[SinglePhaseResult] = []
    sp_phase = {"L1": 0.0, "L2": 0.0, "L3": 0.0}  # 1φ-only current per phase (for N sizing)
    for sp in sp_loads:
        size = sp.branch_cable_mm2
        conduit_label, conduit_pct = conduit_for_cable(size, sp.cable_type)
        assigned: list[str] = []
        for _ in range(sp.qty):
            if sp.phase in ("L1", "L2", "L3"):
                ph = sp.phase
            else:  # AUTO → least-loaded phase
                ph = min(phase_totals, key=phase_totals.get)
            phase_totals[ph] += sp.fla
            sp_phase[ph] += sp.fla
            assigned.append(ph)
        sp_results.append(SinglePhaseResult(
            load=sp,
            fla=sp.fla,
            branch_cb_at=sp.branch_cb_at,
            branch_cable_mm2=size,
            branch_cable_ampacity=THW_AMPACITY[size],
            conduit_size=conduit_label,
            conduit_fill_pct=conduit_pct,
            assigned_phases=assigned,
        ))

    if not results and not sp_results:
        feeder = MainFeederResult(0, 0, 0, 2.5, THW_AMPACITY[2.5])
        return results, sp_results, feeder, phase_totals

    # ── Main feeder (วสท. 6.3.22): largest branch CB + Σ(rest FLA × DF) ──
    branches: list[tuple[float, float]] = []  # (branch_cb_at, fla_per_unit)
    for r in results:
        for _ in range(r.motor.qty):
            branches.append((r.branch_cb_at, r.fla))
    for sp in sp_loads:
        for _ in range(sp.qty):
            branches.append((sp.branch_cb_at, sp.fla))

    total_fla_all = sum(r.total_fla for r in results) + sum(s.total_fla for s in sp_loads)

    branches_sorted = sorted(branches, key=lambda x: x[0], reverse=True)
    largest_cb, _ = branches_sorted[0]
    remaining_fla = sum(b[1] for b in branches_sorted[1:])

    required_main_i = largest_cb + (remaining_fla * demand_factor)

    main_cb_at = next_standard_cb(required_main_i)
    main_cable_size = cable_for_current(main_cb_at)

    # ── Neutral: เดิน N เต็มเฟสเสมอ (เผื่อ unbalance จากโหลด 1 เฟส + harmonic
    #    จาก VFD/SMPS ซึ่งกระแสลำดับศูนย์ไหลรวมใน N) ──
    i_unbal = max(sp_phase.values()) if sp_loads else 0.0
    neutral_size = main_cable_size

    feeder = MainFeederResult(
        total_fla=total_fla_all,
        demand_fla=required_main_i,
        main_cb_at=main_cb_at,
        main_cable_mm2=main_cable_size,
        main_cable_ampacity=THW_AMPACITY[main_cable_size],
        neutral_mm2=neutral_size,
        neutral_i=i_unbal,
        pe_mm2=pe_size_for_cb(main_cb_at),
    )

    return results, sp_results, feeder, phase_totals


def main_cable_spec(feeder: MainFeederResult, cable_type_name: str = "THW") -> str:
    """Build spec string e.g. 'THW 4×25 / G-10 sq.mm' or 'THW 3×25 + N-10 / G-10 sq.mm'."""
    t = cable_type_name.split()[0]
    ph, n, pe = feeder.main_cable_mm2, feeder.neutral_mm2, feeder.pe_mm2
    if n >= ph:                       # N เท่าเฟส → นับรวมเป็น 4 เส้น
        return f"{t} 4×{ph:g} / G-{pe:g} sq.mm"
    if n > 0:                         # N เล็กกว่าเฟส → แยกระบุ
        return f"{t} 3×{ph:g} + N-{n:g} / G-{pe:g} sq.mm"
    return f"{t} 3×{ph:g} / G-{pe:g} sq.mm"


# ─── PLC I/O Estimation ─────────────────────────────────────────────────────

@dataclass
class PLCConfig:
    brand: str = "Siemens"
    model: str = "S7-1214C DC/DC/DC"
    di_needed: int = 0
    dq_needed: int = 0
    ai_needed: int = 0
    aq_needed: int = 0
    modules_needed: list[str] = field(default_factory=list)


def estimate_plc_io(
    motors: list[MotorLoad],
    brand: str = "Siemens",
    model: str = "S7-1214C DC/DC/DC",
    extra_di: int = 4,
    extra_dq: int = 4,
    sensor_di: int = 0,
    sensor_ai: int = 0,
) -> PLCConfig:
    """
    Estimate PLC I/O count based on motor list + field sensors.
    Per motor:  DOL/Y-D → 2 DI (run-FB, fault), 2 DQ (contactor coil(s))
                VSD     → 2 DI (run-FB, fault), 1 DQ (enable) + AQ for speed ref
    Sensors:    each DI sensor → 1 DI | each AI sensor → 1 AI
    System extras: 4 DI, 4 DQ minimum
    """
    di = extra_di
    dq = extra_dq
    ai = 0
    aq = 0

    for m in motors:
        count = m.qty
        if m.control == "VSD":
            di += 2 * count
            dq += 1 * count
            ai += 0
            aq += 1 * count  # speed reference 0-10V
        elif m.control == "Y-D":
            di += 2 * count
            dq += 3 * count  # main + star + delta contactors
        elif m.control == "SS":
            di += 2 * count  # run-FB (top-of-ramp), fault
            dq += 1 * count  # run command
        else:  # DOL
            di += 2 * count
            dq += 2 * count  # run + reverse or just run+auxiliary

    # Field sensors
    di += sensor_di
    ai += sensor_ai

    modules: list[str] = []

    # Siemens S7-1200 base module I/O capacity
    if brand == "Siemens":
        if "1214C" in model:
            base_di, base_dq, base_ai = 14, 10, 2
        elif "1212C" in model:
            base_di, base_dq, base_ai = 8, 6, 2
        elif "1215C" in model:
            base_di, base_dq, base_ai = 14, 10, 2
        else:
            base_di, base_dq, base_ai = 14, 10, 2

        rem_di = max(0, di - base_di)
        rem_dq = max(0, dq - base_dq)

        # Expansion via real 16-point modules (datasheet / WAYZIM config):
        #   SM1223 16DI/16DQ (70mm) when both DI & DQ still needed,
        #   SM1221 16DI (45mm) for DI-only, SM1222 16DQ for DQ-only.
        while rem_di > 0 or rem_dq > 0:
            if rem_di > 0 and rem_dq > 0:
                modules.append("SM1223 16DI/16DQ")
                rem_di -= 16
                rem_dq -= 16
            elif rem_di > 0:
                modules.append("SM1221 16DI")
                rem_di -= 16
            else:
                modules.append("SM1222 16DQ")
                rem_dq -= 16

        if aq > 0:
            modules.append(f"SM1234 4AI/2AQ (×{math.ceil(aq/2)})")

        # Analog input modules for AI sensors beyond onboard/AQ-module capacity
        rem_ai = max(0, ai - base_ai)
        if rem_ai > 0:
            modules.append(f"SM1231 4AI (×{math.ceil(rem_ai/4)})")

    return PLCConfig(
        brand=brand,
        model=model,
        di_needed=di,
        dq_needed=dq,
        ai_needed=ai,
        aq_needed=aq,
        modules_needed=modules,
    )
