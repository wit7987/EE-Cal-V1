"""
Electrical Load Calculator — MCC / Motor Control Center
Python + Streamlit web UI
"""

import math
import streamlit as st
import pandas as pd

from calculations import (
    MotorLoad, SinglePhaseLoad, SensorDevice, sensor_io_counts,
    calculate_load_schedule, estimate_plc_io,
    STANDARD_CB_AT, THW_AMPACITY, ControlType,
    VOLTAGE_3PH, VOLTAGE_1PH, DEFAULT_PF, DEFAULT_EFF, DEFAULT_DF,
    wireway_for_cables, conduit_for_cable, wireway_inch_label,
    voltage_drop_v, vd_percent, cable_for_vd,
    VD_LIMIT_BRANCH, VD_LIMIT_TOTAL, main_cable_spec,
)
from price_data import (
    get_cb_price, get_inverter_price, get_contactor_price, get_cable_price_per_m,
    get_conduit_price_per_m, get_wireway_price_per_m,
    get_sensor_price, get_sensor_default_io, get_sensor_cable_price,
    get_single_core_price,
    SENSOR_TYPE_OPTIONS, SENSOR_IO_OPTIONS, SENSOR_CABLE_OPTIONS,
    TERMINAL_PRICE, PLC_PRICE, PANEL_PRICE, LABOUR_RATE,
    MPCB_3P_PRICE, CABLE_TYPE_OPTIONS,
    INVERTER_BRAND_OPTIONS, DEFAULT_VSD_BRAND, get_softstart_price,
    RELAY_RXG26BD_PRICE, SOCKET_RGZE08E_PRICE,
    ABB_E91_FUSE_PRICE, ABB_E9F10_LINK_PRICE, WOP4_PRICE,
)
from panel_layout import (
    build_panel_figure, ms116_model,
    mpcb_comp, contactor_comp, mcb3p_comp, mcb1p_comp, inverter_comp,
    softstart_comp, relay_comp, fuse_comp, wop4_comp, main_cb_comp,
    plc_cpu_comp, plc_sm_comp, ps_comp, terminal_comp,
)
from standards_data import (
    TABLE_4_1, TABLE_4_2, table_5_20_df, table_5_27_df, DESIGN_RULES,
    DEMAND_FACTORS, CORRECTION_FACTORS, thw_in_conduit_df,
)
from calculations import MVAM_3PH, MVAM_1PH
from wireway_data import (
    AREA_DATA, CABLE_TYPE_OPTIONS, CABLE_SIZE_OPTIONS, WIREWAY_SIZES,
    WIREWAY_FILL, CONDUIT_FILL, CONDUIT_SIZES, cable_area,
    select_wireway, select_conduit,
)

# ─── Page config ─────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="EE Load Calculator",
    page_icon="⚡",
    layout="wide",
)

# ─── Theme — single charcoal / minimal ───────────────────────────────────────
P = dict(
    bg="#161719", panel="#202125", panel2="#1a1b1e", border="#2e3036",
    text="#e6e7ea", muted="#9a9ca3", heading="#f5f6f8",
    accent="#f5b942", accent2="#ffd27a", accent_soft="rgba(245,185,66,.12)",
    shadow="rgba(0,0,0,.30)",
)
PANEL_THEME = "dark"

st.markdown(f"""
<style>
.stApp {{
  background:
    radial-gradient(1200px 540px at 50% -12%, rgba(245,185,66,.05) 0%, transparent 60%),
    {P['bg']};
  color: {P['text']};
}}
#MainMenu, footer, [data-testid="stToolbar"] {{ visibility: hidden; }}
.block-container {{ padding-top: 1.1rem; max-width: 1520px; }}
p, span, label, li, .stMarkdown {{ color: {P['text']}; }}
h1, h2, h3, h4 {{ color: {P['heading']} !important; letter-spacing: .2px; font-weight: 650; }}
[data-testid="stCaptionContainer"], .stCaption {{ color: {P['muted']} !important; }}
hr {{ border-color: {P['border']}; }}

/* Hero header */
.hero {{
  padding: 1.05rem 1.45rem; border-radius: 16px; margin-bottom: 1rem;
  background: linear-gradient(135deg, {P['panel']} 0%, {P['panel2']} 100%);
  border: 1px solid {P['border']}; position: relative; overflow: hidden;
}}
.hero::before {{
  content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 3px;
  background: linear-gradient(180deg, {P['accent']}, {P['accent2']});
}}
.hero h1 {{
  margin: 0; font-size: 1.62rem; font-weight: 700; color: {P['heading']};
  letter-spacing: .3px;
}}
.hero h1 .spark {{ color: {P['accent']}; -webkit-text-fill-color: {P['accent']}; }}
.hero p {{ margin: .32rem 0 0; color: {P['muted']}; font-size: .86rem; }}
.hero .badge {{
  display: inline-block; margin-left: .55rem; padding: 2px 11px; font-size: .68rem;
  font-weight: 600; border-radius: 99px; color: {P['accent']};
  border: 1px solid {P['accent']}55; background: {P['accent_soft']}; vertical-align: middle;
}}

/* Metric cards */
[data-testid="stMetric"] {{
  background: {P['panel']}; border: 1px solid {P['border']};
  border-radius: 13px; padding: 13px 16px; box-shadow: 0 2px 10px {P['shadow']};
  transition: border-color .15s ease;
}}
[data-testid="stMetric"]:hover {{ border-color: {P['accent']}66; }}
[data-testid="stMetricValue"] {{ color: {P['accent']}; font-weight: 700; }}
[data-testid="stMetricLabel"], [data-testid="stMetricDelta"] {{ color: {P['muted']} !important; }}

/* Tabs → minimal pill */
.stTabs [data-baseweb="tab-list"] {{ gap: 6px; border-bottom: none; flex-wrap: wrap; }}
.stTabs [data-baseweb="tab"] {{
  background: {P['panel2']}; border: 1px solid {P['border']};
  border-radius: 9px; padding: 8px 17px; color: {P['muted']}; font-weight: 500;
}}
.stTabs [aria-selected="true"] {{
  background: {P['accent_soft']}; border-color: {P['accent']}; color: {P['accent']};
}}
.stTabs [aria-selected="true"] * {{ color: {P['accent']} !important; }}
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] {{ display: none; }}

/* Tables / editors / charts */
[data-testid="stDataFrame"], [data-testid="stDataEditor"],
[data-testid="stPlotlyChart"] {{
  border: 1px solid {P['border']}; border-radius: 12px; overflow: hidden; background: {P['panel']};
}}

/* Sidebar */
[data-testid="stSidebar"] {{ background: {P['panel2']}; border-right: 1px solid {P['border']}; }}
[data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 {{ color: {P['heading']} !important; }}

/* Inputs */
[data-baseweb="select"] > div, [data-baseweb="input"] > div,
.stNumberInput input, .stTextInput input {{
  background: {P['panel']} !important; border-color: {P['border']} !important;
  color: {P['text']} !important; border-radius: 9px !important;
}}

/* Expanders */
[data-testid="stExpander"] {{
  border: 1px solid {P['border']}; border-radius: 12px; background: {P['panel']};
}}

/* Buttons */
.stDownloadButton button, .stButton button {{
  background: {P['accent']}; border: none; border-radius: 9px;
  color: #1a1304; font-weight: 700;
}}
.stDownloadButton button:hover, .stButton button:hover {{ filter: brightness(1.06); }}

[data-testid="stAlert"] {{ border-radius: 11px; }}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <h1><span class="spark">⚡</span> Electrical Load Schedule Calculator <span class="badge">วสท. Standard</span></h1>
  <p>MCC / Motor Control Center · Load Schedule · BOM · PLC I/O · Panel Layout · Standards — v1.2</p>
</div>
""", unsafe_allow_html=True)

# ─── Session state init ───────────────────────────────────────────────────────
if "price_overrides" not in st.session_state:
    st.session_state.price_overrides = {}

# ─── Sidebar: System Settings ────────────────────────────────────────────────
with st.sidebar:
    st.header("⚙️ System Settings")
    voltage = st.number_input("Supply Voltage 3φ (V)", value=380, step=10)
    voltage_1ph = st.number_input("Voltage 1φ (L-N) (V)", value=VOLTAGE_1PH, step=10)
    pf      = st.slider("Power Factor (cos φ)", 0.70, 1.00, DEFAULT_PF, 0.01)
    eff     = st.slider("Motor Efficiency (η)", 0.70, 1.00, DEFAULT_EFF, 0.01)
    df      = st.slider("Demand Factor (MCC Feeder)", 0.50, 1.00, DEFAULT_DF, 0.05,
                         help="วสท. 6.3.22 demand factor for main feeder sizing")
    main_cable_len = st.number_input("Main feeder cable length (m)", value=50, min_value=1,
                                     help="ใช้คำนวณ voltage drop สายเมน และจำนวนสายใน BOM")

    st.divider()
    hdr_c1, hdr_c2 = st.columns([2, 1])
    hdr_c1.header("🏭 PLC Configuration")
    has_plc = hdr_c2.toggle("มี PLC", value=True, key="has_plc")
    if has_plc:
        plc_brand = st.selectbox("PLC Brand", ["Siemens", "Mitsubishi", "Omron", "Delta", "Other"])
        plc_model_options = {
            "Siemens": ["S7-1214C DC/DC/DC", "S7-1214C DC/DC/Relay",
                        "S7-1212C DC/DC/DC", "S7-1215C DC/DC/DC"],
            "Mitsubishi": ["FX5U-32MR", "FX5U-64MR", "FX5UC-32MT"],
            "Omron": ["CP1H-XA40DR", "CP1L-EM40DR"],
            "Delta": ["DVP32ES200R", "DVP64EH00R3"],
            "Other": ["Custom"],
        }
        plc_model = st.selectbox("PLC Model", plc_model_options.get(plc_brand, ["Custom"]))
        extra_di  = st.number_input("Extra DI (System signals)", value=4, min_value=0)
        extra_dq  = st.number_input("Extra DQ (System signals)", value=4, min_value=0)
    else:
        plc_brand, plc_model, extra_di, extra_dq = "—", "No PLC", 0, 0
        st.caption("ตู้แบบ hard-wired (ไม่มี PLC) — ใช้ relay/contactor logic")

    st.divider()
    st.header("🔧 Panel Settings")
    include_panel = st.checkbox("Include panel & enclosure in BOM", value=True)
    include_labour = st.checkbox("Include labour estimation", value=True)
    extra_relays = st.number_input(
        "Interface relays — extra (RXG26BD)", value=0, min_value=0,
        help="ขั้นต่ำ = จำนวน inverter (1 relay/VSD); ใส่เพิ่มได้สำหรับ stopper/aux",
    )
    main_cable_type = st.selectbox("Main feeder cable type", CABLE_TYPE_OPTIONS)
    default_motor_cable = st.selectbox(
        "Default motor cable type", CABLE_TYPE_OPTIONS, index=1,
        help="ใช้เป็นค่าเริ่มต้นของมอเตอร์ใหม่ในตาราง (เลือกแยกรายตัวได้)",
    )

# ─── Motor Input Table ────────────────────────────────────────────────────────
st.subheader("1️⃣  Motor Loads Input (3 เฟส)")

DEFAULT_MOTORS = pd.DataFrame([
    {"Description": "Motor 1.5kW", "kW": 1.5, "Qty": 3, "Control": "VSD",
     "Drive control": "Sumitomo E3",
     "Cable Type": default_motor_cable, "Cable Length (m)": 50,
     "PF": pf, "Efficiency": eff},
    {"Description": "Motor 2.2kW", "kW": 2.2, "Qty": 3, "Control": "VSD",
     "Drive control": "Sumitomo E3",
     "Cable Type": default_motor_cable, "Cable Length (m)": 50,
     "PF": pf, "Efficiency": eff},
])

motor_df = st.data_editor(
    DEFAULT_MOTORS,
    num_rows="dynamic",
    use_container_width=True,
    column_config={
        "Description": st.column_config.TextColumn("Description", width="medium"),
        "kW": st.column_config.NumberColumn("kW", min_value=0.1, max_value=1000.0, step=0.1, format="%.2f"),
        "Qty": st.column_config.NumberColumn("Qty", min_value=1, max_value=200, step=1),
        "Control": st.column_config.SelectboxColumn(
            "Control Type", options=["DOL", "VSD", "Y-D", "SS"], required=True,
            help="SS = Soft Start",
        ),
        "Drive control": st.column_config.SelectboxColumn(
            "Drive control", options=["-"] + INVERTER_BRAND_OPTIONS, width="medium",
            help="เลือกแบรนด์ inverter เฉพาะแถวที่ Control = VSD · DOL/Y-D ปล่อยเป็น \"-\"",
        ),
        "Cable Type": st.column_config.SelectboxColumn(
            "Cable Type", options=CABLE_TYPE_OPTIONS, required=True, width="medium",
        ),
        "Cable Length (m)": st.column_config.NumberColumn("Length (m)", min_value=1, step=5),
        "PF": st.column_config.NumberColumn("PF", min_value=0.5, max_value=1.0, step=0.01, format="%.2f"),
        "Efficiency": st.column_config.NumberColumn("η", min_value=0.5, max_value=1.0, step=0.01, format="%.2f"),
    },
    key="motor_editor",
)

# ─── Parse motors ─────────────────────────────────────────────────────────────
motors: list[MotorLoad] = []
if motor_df is not None and len(motor_df) > 0:
    for _, row in motor_df.iterrows():
        try:
            motors.append(MotorLoad(
                name=str(row.get("Description", "Motor")),
                kw=float(row["kW"]),
                qty=int(row["Qty"]),
                control=row["Control"],
                cable_length_m=float(row.get("Cable Length (m)", 50)),
                pf=float(row.get("PF", pf)),
                eff=float(row.get("Efficiency", eff)),
                cable_type=str(row.get("Cable Type", default_motor_cable)),
                vsd_brand=(
                    str(row["Drive control"])
                    if str(row.get("Drive control", "-")) in INVERTER_BRAND_OPTIONS
                    else DEFAULT_VSD_BRAND
                ),
            ))
        except Exception:
            pass

# ─── Single-Phase Load Input Table ───────────────────────────────────────────
sp_col1, sp_col2 = st.columns([3, 1])
sp_col1.subheader("2️⃣  Single-Phase Loads Input (1 เฟส)")
use_sp = sp_col2.toggle("ใช้งานโหลด 1 เฟส", value=True, key="use_sp")

sp_loads: list[SinglePhaseLoad] = []
if use_sp:
    st.caption("มอเตอร์ 1 เฟส, แสงสว่าง, เต้ารับ, ฮีตเตอร์ ฯลฯ · Phase = AUTO จะกระจายให้บาลานซ์")

    DEFAULT_SP = pd.DataFrame([
        {"Description": "Lighting", "Watt": 1000, "Qty": 4, "Is Motor": False,
         "Phase": "AUTO", "PF": 1.0, "Cable Type": "IEC53-G 2C", "Cable Length (m)": 30},
    ])

    sp_df = st.data_editor(
        DEFAULT_SP,
        num_rows="dynamic",
        use_container_width=True,
        column_config={
            "Description": st.column_config.TextColumn("Description", width="medium"),
            "Watt": st.column_config.NumberColumn("Watt (W)", min_value=1, max_value=50000, step=50),
            "Qty": st.column_config.NumberColumn("Qty", min_value=1, max_value=200, step=1),
            "Is Motor": st.column_config.CheckboxColumn("Motor?", help="มอเตอร์ 1 เฟส → CB 2.5×FLA"),
            "Phase": st.column_config.SelectboxColumn(
                "Phase", options=["AUTO", "L1", "L2", "L3"], required=True,
            ),
            "PF": st.column_config.NumberColumn("PF", min_value=0.3, max_value=1.0, step=0.01, format="%.2f"),
            "Cable Type": st.column_config.SelectboxColumn(
                "Cable Type", options=CABLE_TYPE_OPTIONS, required=True, width="medium",
            ),
            "Cable Length (m)": st.column_config.NumberColumn("Length (m)", min_value=1, step=5),
        },
        key="sp_editor",
    )

    # ─── Parse single-phase loads ────────────────────────────────────────────
    if sp_df is not None and len(sp_df) > 0:
        for _, row in sp_df.iterrows():
            try:
                sp_loads.append(SinglePhaseLoad(
                    name=str(row.get("Description", "Load")),
                    watt=float(row["Watt"]),
                    qty=int(row["Qty"]),
                    is_motor=bool(row.get("Is Motor", False)),
                    phase=str(row.get("Phase", "AUTO")),
                    voltage=float(voltage_1ph),
                    pf=float(row.get("PF", 1.0)),
                    eff=1.0,
                    cable_type=str(row.get("Cable Type", "IEC53-G 2C")),
                    cable_length_m=float(row.get("Cable Length (m)", 30)),
                ))
            except Exception:
                pass

# ─── Sensor / Input Device Table ─────────────────────────────────────────────
sn_col1, sn_col2 = st.columns([3, 1])
sn_col1.subheader("3️⃣  Sensors / Input Devices")
use_sensors = sn_col2.toggle("ใช้งาน Sensor / Scanner", value=True, key="use_sensors")

sensors: list[SensorDevice] = []
if use_sensors:
    st.caption("Photosensor, Proximity, Barcode Scanner ฯลฯ · นับเข้า PLC I/O และ BOM อัตโนมัติ")

    DEFAULT_SENSORS = pd.DataFrame([
        {"Description": "Photosensor", "Type": "Photosensor (Pepperl ML100)",
         "Qty": 10, "I/O": "DI", "Cable Type": "FLEX-JZ 3G 0.75", "Cable Length (m)": 10},
        {"Description": "Barcode Scanner", "Type": "Barcode Scanner (industrial)",
         "Qty": 1, "I/O": "Comm", "Cable Type": "Shielded CY 4C 0.5", "Cable Length (m)": 15},
    ])

    sensor_df = st.data_editor(
        DEFAULT_SENSORS,
        num_rows="dynamic",
        use_container_width=True,
        column_config={
            "Description": st.column_config.TextColumn("Description", width="medium"),
            "Type": st.column_config.SelectboxColumn(
                "Sensor Type", options=SENSOR_TYPE_OPTIONS, required=True, width="large",
            ),
            "Qty": st.column_config.NumberColumn("Qty", min_value=1, max_value=500, step=1),
            "I/O": st.column_config.SelectboxColumn(
                "I/O", options=SENSOR_IO_OPTIONS, required=True,
                help="DI=digital input, AI=analog input, Comm=serial/ethernet",
            ),
            "Cable Type": st.column_config.SelectboxColumn(
                "Cable Type", options=SENSOR_CABLE_OPTIONS, required=True, width="medium",
            ),
            "Cable Length (m)": st.column_config.NumberColumn("Length (m)", min_value=0, step=1),
        },
        key="sensor_editor",
    )

    # ─── Parse sensors ───────────────────────────────────────────────────────
    if sensor_df is not None and len(sensor_df) > 0:
        for _, row in sensor_df.iterrows():
            try:
                stype = str(row.get("Type", ""))
                io = str(row.get("I/O", "") or get_sensor_default_io(stype))
                sensors.append(SensorDevice(
                    name=str(row.get("Description", "Sensor")),
                    sensor_type=stype,
                    qty=int(row["Qty"]),
                    io_type=io,
                    cable_length_m=float(row.get("Cable Length (m)", 10)),
                    cable_type=str(row.get("Cable Type", "FLEX-JZ 3G 0.75")),
                ))
            except Exception:
                pass
else:
    st.caption("ปิดการใช้งาน Sensor / Scanner — ไม่นับเข้า PLC I/O และ BOM")

sensor_di, sensor_ai, sensor_comm = sensor_io_counts(sensors)

# ─── Calculate ───────────────────────────────────────────────────────────────
if not motors and not sp_loads and not sensors:
    st.info("กรอกข้อมูลโหลด (3 เฟส / 1 เฟส / sensor) ด้านบนเพื่อเริ่มคำนวณ")
    st.stop()

results, sp_results, feeder, phase_totals = calculate_load_schedule(
    motors, sp_loads, demand_factor=df
)

# Interface relays (RXG26BD): minimum 1 per inverter (VSD) + user extras
n_vsd = sum(m.qty for m in motors if m.control == "VSD")
n_relays = n_vsd + int(extra_relays)

# ─── Tab layout ───────────────────────────────────────────────────────────────
tab_schedule, tab_bom, tab_plc, tab_layout, tab_wireway, tab_std = st.tabs(
    ["📊 Load Schedule", "💰 Bill of Materials (BOM)", "🔌 PLC I/O Estimate",
     "🗄️ Panel Layout", "📏 คำนวณราง Wireway", "📖 มาตรฐาน (วสท.)"]
)

# ══════════════════════════════════════════════════════════════════════════════
# TAB 1 — Load Schedule
# ══════════════════════════════════════════════════════════════════════════════
with tab_schedule:
    st.subheader("Load Schedule Table")

    st.caption("แตกบรรทัดตามจำนวนโหลด · 3 เฟสลงทุกเฟส (L1=L2=L3=FLA) · 1 เฟสลงเฟสที่กำหนด · รวมแต่ละเฟสที่แถว TOTAL")

    sched_rows = []
    seq = 0
    worst_branch_vd = 0.0      # worst branch %VD (for summary)
    worst_branch_name = "-"
    # 3-phase motors — each unit loads all three phases equally
    for r in results:
        vd_v = voltage_drop_v(r.branch_cable_mm2, r.fla, r.motor.cable_length_m, 3)
        vd_p = vd_percent(vd_v, 3)
        for i in range(r.motor.qty):
            seq += 1
            name = r.motor.name if r.motor.qty == 1 else f"{r.motor.name} #{i + 1}"
            ph = round(r.fla, 2)
            if vd_p > worst_branch_vd:
                worst_branch_vd, worst_branch_name = vd_p, name
            sched_rows.append({
                "No.": seq,
                "Description": name,
                "Type": "3φ " + r.motor.control,
                "kW": r.motor.kw,
                "L1 (A)": ph,
                "L2 (A)": ph,
                "L3 (A)": ph,
                "Branch CB AT (A)": r.branch_cb_at,
                "Cable Type": r.motor.cable_type,
                "Cable (mm²)": r.branch_cable_mm2,
                "Conduit": r.conduit_size,
                "VD (V)": round(vd_v, 2),
                "VD %": round(vd_p, 2),
                "VD ✓": "✅" if vd_p <= VD_LIMIT_BRANCH else "⚠️",
            })

    # Single-phase loads — each unit loads only its assigned phase
    for sr in sp_results:
        vd_v = voltage_drop_v(sr.branch_cable_mm2, sr.fla, sr.load.cable_length_m, 1)
        vd_p = vd_percent(vd_v, 1)
        for i in range(sr.load.qty):
            seq += 1
            name = sr.load.name if sr.load.qty == 1 else f"{sr.load.name} #{i + 1}"
            assigned = sr.assigned_phases[i] if i < len(sr.assigned_phases) else "L1"
            cur = round(sr.fla, 2)
            ltype = "1φ Motor" if sr.load.is_motor else "1φ Load"
            if vd_p > worst_branch_vd:
                worst_branch_vd, worst_branch_name = vd_p, name
            sched_rows.append({
                "No.": seq,
                "Description": name,
                "Type": ltype + f" ({assigned})",
                "kW": round(sr.load.watt / 1000, 3),
                "L1 (A)": cur if assigned == "L1" else 0,
                "L2 (A)": cur if assigned == "L2" else 0,
                "L3 (A)": cur if assigned == "L3" else 0,
                "Branch CB AT (A)": sr.branch_cb_at,
                "Cable Type": sr.load.cable_type,
                "Cable (mm²)": sr.branch_cable_mm2,
                "Conduit": sr.conduit_size,
                "VD (V)": round(vd_v, 2),
                "VD %": round(vd_p, 2),
                "VD ✓": "✅" if vd_p <= VD_LIMIT_BRANCH else "⚠️",
            })

    # TOTAL row — per-phase totals from calculation
    total_kw = (sum(r.motor.kw * r.motor.qty for r in results)
                + sum(sr.load.watt * sr.load.qty for sr in sp_results) / 1000)
    sched_rows.append({
        "No.": "",
        "Description": "TOTAL",
        "Type": "",
        "kW": round(total_kw, 2),
        "L1 (A)": round(phase_totals["L1"], 2),
        "L2 (A)": round(phase_totals["L2"], 2),
        "L3 (A)": round(phase_totals["L3"], 2),
        "Branch CB AT (A)": "",
        "Cable Type": "",
        "Cable (mm²)": "",
        "Conduit": "",
        "VD (V)": "",
        "VD %": "",
        "VD ✓": "",
    })

    sched_df = pd.DataFrame(sched_rows)
    st.dataframe(sched_df, use_container_width=True, hide_index=True)

    # Per-phase total metrics + balance indicator
    p1, p2, p3, p4 = st.columns(4)
    p1.metric("Σ L1", f"{phase_totals['L1']:.1f} A")
    p2.metric("Σ L2", f"{phase_totals['L2']:.1f} A")
    p3.metric("Σ L3", f"{phase_totals['L3']:.1f} A")
    mx, mn = max(phase_totals.values()), min(phase_totals.values())
    imbalance = (mx - mn) / mx * 100 if mx > 0 else 0
    p4.metric("Phase Imbalance", f"{imbalance:.1f} %",
              help="(Imax − Imin)/Imax · ควร ≤ 20%")

    # Main feeder summary
    st.subheader("Main MCC Feeder")
    feeder_spec = main_cable_spec(feeder, main_cable_type)
    col1, col2, col3 = st.columns(3)
    col1.metric("Total Connected FLA", f"{feeder.total_fla:.1f} A")
    col2.metric("Design Current (วสท. 6.3.22)", f"{feeder.demand_fla:.1f} A")
    col3.metric("Main CB (MCCB)", f"{feeder.main_cb_at:.0f} A")

    # Main cable — per-conductor (แยกช่อง L1/L2/L3, N, PE)
    cab_t = main_cable_type.split()[0]
    st.markdown(f"**Main Cable — {cab_t}** &nbsp; `{feeder_spec}`")
    cc1, cc2, cc3, cc4, cc5 = st.columns(5)
    cc1.metric("L1", f"{feeder.main_cable_mm2:g} mm²")
    cc2.metric("L2", f"{feeder.main_cable_mm2:g} mm²")
    cc3.metric("L3", f"{feeder.main_cable_mm2:g} mm²")
    n_note = (f"Iunbal {feeder.neutral_i:.1f}A" if feeder.neutral_i > 0
              else "เต็มเฟส (เผื่อ harmonic)")
    cc4.metric("N", f"{feeder.neutral_mm2:g} mm²", n_note, delta_color="off")
    cc5.metric("PE / G", f"{feeder.pe_mm2:g} mm²",
               f"วสท.4-2 @{feeder.main_cb_at:.0f}A", delta_color="off")

    # Wireway sizing — based on ALL cables (3φ motors + 1φ loads) at 20% fill
    wireway_items = [
        (r.branch_cable_mm2, r.motor.cable_type, r.motor.qty) for r in results
    ] + [
        (sr.branch_cable_mm2, sr.load.cable_type, sr.load.qty) for sr in sp_results
    ]
    ww_label, ww_area, ww_pct = wireway_for_cables(wireway_items)

    st.subheader("Wireway / Cable Trunking (รวมทุกโหลด)")
    w1, w2, w3 = st.columns(3)
    w1.metric("Wireway Size", wireway_inch_label(ww_label))
    w2.metric("Total Cable Area", f"{ww_area:,.0f} mm²")
    w3.metric("Fill (limit 20%)", f"{ww_pct:.1f} %")

    st.caption("คอลัมน์ **Conduit** ในตาราง Load Schedule = ขนาดท่อร้อยสายต่อ 1 โหลด "
               "(THW fill 40% · ตาราง R3 ท่อร้อยสาย: 1/2\"=ID15mm … 4\"=ID100mm)")
    with st.expander("📏 ตาราง R3 — จำนวนสาย THW สูงสุดในท่อร้อยสาย (40% fill)"):
        st.caption("5.1 ตารางท่อร้อยสาย_R3 · IEC 60227 IEC 01 (450/750V 70°C) · "
                   "จำนวนเส้นสูงสุดต่อท่อแต่ละขนาด")
        st.dataframe(thw_in_conduit_df(), hide_index=True,
                     use_container_width=True, height=360)

    # ── Voltage Drop summary ──
    st.subheader("Voltage Drop (วสท. ≤3% ต่อช่วง / ≤5% รวม)")
    main_vd_v = voltage_drop_v(feeder.main_cable_mm2, feeder.demand_fla,
                               main_cable_len, 3)
    main_vd_p = vd_percent(main_vd_v, 3)
    total_vd_p = main_vd_p + worst_branch_vd

    v1, v2, v3, v4 = st.columns(4)
    v1.metric("Main Feeder VD", f"{main_vd_p:.2f} %",
              f"{main_vd_v:.1f} V @ {main_cable_len}m", delta_color="off")
    v2.metric("Worst Branch VD", f"{worst_branch_vd:.2f} %",
              worst_branch_name, delta_color="off")
    v3.metric("Total VD (Main + Branch)", f"{total_vd_p:.2f} %")
    v4.metric("Status",
              "✅ PASS" if (main_vd_p <= VD_LIMIT_BRANCH
                            and worst_branch_vd <= VD_LIMIT_BRANCH
                            and total_vd_p <= VD_LIMIT_TOTAL)
              else "⚠️ FAIL")

    # Warning details + suggested cable upsizing
    vd_warns = []
    if main_vd_p > VD_LIMIT_BRANCH:
        sug = cable_for_vd(feeder.demand_fla, main_cable_len, VD_LIMIT_BRANCH, 3,
                           min_mm2=feeder.main_cable_mm2)
        vd_warns.append(f"- **สายเมน** VD {main_vd_p:.2f}% > {VD_LIMIT_BRANCH}% "
                        f"→ แนะนำเพิ่มเป็น **{sug} mm²**")
    for r in results:
        vd_p = vd_percent(voltage_drop_v(r.branch_cable_mm2, r.fla,
                                         r.motor.cable_length_m, 3), 3)
        if vd_p > VD_LIMIT_BRANCH:
            sug = cable_for_vd(r.fla, r.motor.cable_length_m, VD_LIMIT_BRANCH, 3,
                               min_mm2=r.branch_cable_mm2)
            vd_warns.append(f"- **{r.motor.name}** ({r.branch_cable_mm2}mm², "
                            f"{r.motor.cable_length_m}m) VD {vd_p:.2f}% "
                            f"→ แนะนำเพิ่มเป็น **{sug} mm²**")
    for sr in sp_results:
        vd_p = vd_percent(voltage_drop_v(sr.branch_cable_mm2, sr.fla,
                                         sr.load.cable_length_m, 1), 1)
        if vd_p > VD_LIMIT_BRANCH:
            sug = cable_for_vd(sr.fla, sr.load.cable_length_m, VD_LIMIT_BRANCH, 1,
                               min_mm2=sr.branch_cable_mm2)
            vd_warns.append(f"- **{sr.load.name}** (1φ, {sr.branch_cable_mm2}mm², "
                            f"{sr.load.cable_length_m}m) VD {vd_p:.2f}% "
                            f"→ แนะนำเพิ่มเป็น **{sug} mm²**")
    if total_vd_p > VD_LIMIT_TOTAL and not vd_warns:
        vd_warns.append(f"- รวม Main+Branch = {total_vd_p:.2f}% > {VD_LIMIT_TOTAL}% "
                        f"→ เพิ่มขนาดสายเมนหรือสายย่อยที่ยาวที่สุด")
    if vd_warns:
        st.warning("**วงจรที่ VD เกินเกณฑ์:**\n" + "\n".join(vd_warns))

    with st.expander("ดูสูตรคำนวณ (Calculation Notes)"):
        st.markdown(f"""
**Motor FLA:**
```
FLA = P × 1000 / (√3 × V × η × cos φ)
    = P × 1000 / (1.732 × {voltage} × η × PF)
```

**Branch CB Sizing:**
- DOL / Y-Δ : CB ≥ 2.5 × FLA → ปัดขึ้น standard AT
- VSD : CB ≥ 1.5 × FLA → ปัดขึ้น standard AT
- SS (Soft Start) : CB ≥ 2.0 × FLA (กระแสสตาร์ทถูกจำกัด ~3×FLA)

**Branch Cable:**
- ต้องทนกระแส ≥ 1.25 × FLA (วสท. 5-20 THW 40°C)

**Main MCC Feeder (วสท. 6.3.22):**
```
I_design ≥ CB_largest + Σ(FLA_rest × {df:.2f})
Main cable ≥ I_design × 1.25
```

**ขนาดท่อร้อยสาย (Conduit Fill — วสท./NEC Ch.9):**
- THW ≥3 เส้น → fill ≤ **40%** | 2 เส้น → 31% | สาย multicore 1 เส้น → 53%
- พื้นที่สาย (รวมฉนวน) ÷ % fill → เลือกท่อมาตรฐานที่เล็กที่สุดที่พอ

**ขนาดรางไวร์เวย์ (Wireway Fill):**
- พื้นที่สายทุกโหลด (3φ + 1φ) รวมกัน ≤ **20%** ของหน้าตัดราง (≤30 เส้น)

**โหลด 1 เฟส:**
- FLA = W / (V × η × PF) | CB: motor 2.5×FLA, load 1.25×FLA
- Phase = AUTO → ลงเฟสที่กระแสน้อยสุด (balance) | Imbalance ควร ≤ 20%

**Voltage Drop (วสท. ตาราง ฐ. / คอร์ส 16.13):**
```
VD (V) = mV/A/m × I × L / 1000      ← mV/A/m จากตารางสาย Cu/PVC 70°C
%VD    = VD / V_base × 100          ← 3φ เทียบ 380V | 1φ เทียบ 230V
```
- เกณฑ์: Branch/Feeder แต่ละช่วง ≤ **3%** | รวมทั้งระบบ ≤ **5%** (กฎหมาย)
- PF ไม่มีผลต่อ VD — คิดจากกระแสที่ไหลจริง (FLA) ไม่ใช่ CB AT

**สายเมนแยกตัวนำ (L1,L2,L3 / N / PE):**
- **เฟส:** ampacity ≥ CB เมน (CB ป้องกันสาย)
- **N:** รับเฉพาะกระแส unbalance จากโหลด 1 เฟส → IN ≥ Iunbal_max ×1.25
  (ไม่มีโหลด 1 เฟส = ไม่ต้องเดิน N) | โหลด harmonic สูง (VFD/SMPS) → ควรใช้ N เต็มเฟส
- **PE/G:** ตามขนาด CB เมน — วสท. ตาราง 4-2 (เช่น 63A→6, 100A→10, 200A→16, 400A→25 mm²)
        """)

# ══════════════════════════════════════════════════════════════════════════════
# TAB 2 — BOM
# ══════════════════════════════════════════════════════════════════════════════
with tab_bom:
    st.subheader("Bill of Materials")
    st.caption("ราคา default จากข้อมูล WAYZIM project 2026 · แก้ไขได้ในตารางด้านล่าง")

    bom_items: list[dict] = []

    def add_item(category: str, description: str, qty: int | float,
                 unit: str, unit_price: float, note: str = ""):
        bom_items.append({
            "Category":    category,
            "Description": description,
            "Qty":         qty,
            "Unit":        unit,
            "Unit Price":  unit_price,
            "Amount":      qty * unit_price,
            "Note":        note,
        })

    # 1. Branch CBs / MPCBs
    for r in results:
        ctrl = r.motor.control
        qty  = r.motor.qty
        kw   = r.motor.kw
        at   = r.branch_cb_at

        if ctrl == "VSD":
            # VSD: MCB 3P for input protection
            price = get_cb_price(at, poles=3, is_mccb=(at > 63))
            add_item("Circuit Breaker",
                     f"MCB 3P {at:.0f}A — {r.motor.name} (VSD input)",
                     qty, "EA", price)
        else:
            # DOL/Y-D: MPCB preferred for motor protection
            mpcb_keys = sorted(MPCB_3P_PRICE.keys())
            mpcb_kw = next((k for k in mpcb_keys if k >= kw), mpcb_keys[-1])
            price = MPCB_3P_PRICE[mpcb_kw]
            add_item("Circuit Breaker",
                     f"MPCB 3P {kw}kW — {r.motor.name}",
                     qty, "EA", price,
                     f"≥{at:.0f}A trip")

    # 1b. Single-phase branch CBs (MCB 1P)
    for sr in sp_results:
        at = sr.branch_cb_at
        price = get_cb_price(at, poles=1)
        add_item("Circuit Breaker",
                 f"MCB 1P {at:.0f}A — {sr.load.name}",
                 sr.load.qty, "EA", price,
                 "1φ motor" if sr.load.is_motor else "1φ load")

    # 2. Main MCCB
    main_is_mccb = feeder.main_cb_at > 63
    main_cb_price = get_cb_price(feeder.main_cb_at, poles=3, is_mccb=main_is_mccb)
    cb_label = "MCCB" if main_is_mccb else "MCB"
    add_item("Circuit Breaker",
             f"{cb_label} 3P {feeder.main_cb_at:.0f}A — Main MCC Feeder",
             1, "EA", main_cb_price)

    # 2b. Standard protection (every panel): 3× ABB fuse + W-OP4
    add_item("Protection", "ABB E 91/32 fuse holder (1P, 10×38mm) — L1/L2/L3",
             3, "EA", ABB_E91_FUSE_PRICE, "control/voltage-sensing fuses")
    add_item("Protection", "ABB E 9F10 fuse link (gG 10×38mm)",
             3, "EA", ABB_E9F10_LINK_PRICE, "for E 91/32 holder")
    add_item("Protection", "WIP W-OP4 Phase Protector (3Ø OV/UV/UB + Volt Meter)",
             1, "EA", WOP4_PRICE, "ทุกตู้")

    # 3. Contactors (DOL and Y-D)
    for r in results:
        if r.motor.control == "DOL":
            price = get_contactor_price(r.motor.kw)
            add_item("Contactor", f"Contactor {r.motor.kw}kW — {r.motor.name}",
                     r.motor.qty, "EA", price)
        elif r.motor.control == "Y-D":
            price = get_contactor_price(r.motor.kw)
            add_item("Contactor", f"Contactor {r.motor.kw}kW — {r.motor.name} (Y-Δ × 3)",
                     r.motor.qty * 3, "EA", price)

    # 4. Inverters (VSD) — price by selected brand
    for r in results:
        if r.motor.control == "VSD":
            brand = r.motor.vsd_brand
            price = get_inverter_price(r.motor.kw, brand)
            add_item("Inverter (VSD)",
                     f"Inverter {brand} {r.motor.kw}kW — {r.motor.name}",
                     r.motor.qty, "EA", price, brand)

    # 4b. Soft Starters (SS)
    for r in results:
        if r.motor.control == "SS":
            price = get_softstart_price(r.motor.kw)
            add_item("Soft Starter",
                     f"Soft Starter {r.motor.kw}kW — {r.motor.name}",
                     r.motor.qty, "EA", price,
                     "ATS01/PSR class approx.")

    # 4c. Interface relays (RXG26BD) + sockets (RGZE08E) — ≥ 1 per inverter
    if n_relays > 0:
        add_item("Relay", "Relay RXG26BD (24VDC, 2 C/O, 5A, LED)",
                 n_relays, "EA", RELAY_RXG26BD_PRICE,
                 f"≥ จำนวน VSD ({n_vsd}) + extra {extra_relays}")
        add_item("Relay", "Socket RGZE08E (for RXG2, screw-clamp)",
                 n_relays, "EA", SOCKET_RGZE08E_PRICE, "คู่กับ RXG26BD")

    # 5. Branch cables — each motor uses its own selected cable type
    for r in results:
        mm2   = r.branch_cable_mm2
        length = r.motor.cable_length_m
        ctype = r.motor.cable_type
        price_per_m = get_cable_price_per_m(mm2, ctype)
        add_item("Cable (Branch)",
                 f"{ctype} {mm2}mm² — {r.motor.name}",
                 length * r.motor.qty, "m", price_per_m,
                 f"Ampacity {r.branch_cable_ampacity}A")

    # 5b. Single-phase branch cables
    for sr in sp_results:
        mm2 = sr.branch_cable_mm2
        ctype = sr.load.cable_type
        price_per_m = get_cable_price_per_m(mm2, ctype)
        add_item("Cable (Branch)",
                 f"{ctype} {mm2}mm² — {sr.load.name} (1φ)",
                 sr.load.cable_length_m * sr.load.qty, "m", price_per_m,
                 f"Ampacity {sr.branch_cable_ampacity}A")

    # 6. Main cable — phase (L1,L2,L3) + N + PE/G แยกรายการ
    main_mm2 = feeder.main_cable_mm2
    main_price_per_m = get_cable_price_per_m(main_mm2, main_cable_type)
    add_item("Cable (Main)",
             f"{main_cable_type} 3×{main_mm2:g}mm² (L1,L2,L3) — Main Feeder",
             main_cable_len, "m", main_price_per_m,
             main_cable_spec(feeder, main_cable_type))
    if feeder.neutral_mm2 > 0:
        n_bom_note = (f"Iunbal ≈ {feeder.neutral_i:.1f}A จากโหลด 1 เฟส"
                      if feeder.neutral_i > 0 else "N เต็มเฟส (เผื่อ harmonic/unbalance)")
        add_item("Cable (Main)",
                 f"THW {feeder.neutral_mm2:g}mm² (N) — Main Feeder",
                 main_cable_len, "m", get_single_core_price(feeder.neutral_mm2),
                 n_bom_note)
    add_item("Cable (Main)",
             f"THW {feeder.pe_mm2:g}mm² (PE/G, เขียว-เหลือง) — Main Feeder",
             main_cable_len, "m", get_single_core_price(feeder.pe_mm2),
             f"วสท. ตาราง 4-2 จาก CB {feeder.main_cb_at:.0f}A")

    # 6b. Conduit per load (only for THW; multicore usually no conduit)
    for r in results:
        if r.motor.cable_type.startswith("THW"):
            cprice = get_conduit_price_per_m(r.conduit_size)
            add_item("Conduit",
                     f"Conduit {r.conduit_size} — {r.motor.name}",
                     r.motor.cable_length_m * r.motor.qty, "m", cprice,
                     f"Fill {r.conduit_fill_pct:.0f}%")
    for sr in sp_results:
        if sr.load.cable_type.startswith("THW"):
            cprice = get_conduit_price_per_m(sr.conduit_size)
            add_item("Conduit",
                     f"Conduit {sr.conduit_size} — {sr.load.name} (1φ)",
                     sr.load.cable_length_m * sr.load.qty, "m", cprice,
                     f"Fill {sr.conduit_fill_pct:.0f}%")

    # 6c. Wireway (all cables combined)
    ww_price = get_wireway_price_per_m(ww_label)
    add_item("Wireway",
             f"Wireway {wireway_inch_label(ww_label)} — main cable run",
             20, "m", ww_price,
             f"Fill {ww_pct:.0f}% (limit 20%); assume 20m")

    # 6d. Sensors + sensor signal cable
    for s in sensors:
        sprice = get_sensor_price(s.sensor_type)
        add_item("Sensor / Device",
                 f"{s.sensor_type} — {s.name}",
                 s.qty, "EA", sprice, f"I/O: {s.io_type}")
        if s.cable_length_m > 0:
            sc_price = get_sensor_cable_price(s.cable_type)
            add_item("Cable (Sensor)",
                     f"{s.cable_type} — {s.name}",
                     s.cable_length_m * s.qty, "m", sc_price,
                     "sensor signal cable")

    # 7. Panel (optional)
    if include_panel:
        total_circuits = sum(m.qty for m in motors) + sum(s.qty for s in sp_loads)
        if total_circuits <= 8:
            enc = "Wall-mount enclosure 800×600×250 (IP65)"
        elif total_circuits <= 16:
            enc = "Free-stand enclosure 1000×800×400 (IP54)"
        else:
            enc = "Free-stand enclosure 1600×800×400 (IP54)"
        add_item("Panel/Enclosure", enc, 1, "EA", PANEL_PRICE[enc])
        add_item("Panel/Enclosure", "Power supply 24VDC 5A", 1, "EA",
                 PANEL_PRICE["Power supply 24VDC 5A"])
        add_item("Panel/Enclosure", "Cable duct 60×60/m", 10, "m",
                 PANEL_PRICE["Cable duct 60×60/m"])
        add_item("Panel/Enclosure", "Meter (kWh, 3P Eastron SDM630)", 1, "EA",
                 PANEL_PRICE["Meter (kWh, 3P Eastron SDM630)"])

    # 8. Labour (optional)
    if include_labour:
        n_motors = sum(m.qty for m in motors)
        n_circuits = n_motors + sum(s.qty for s in sp_loads)
        total_branch_cable = (sum(r.motor.cable_length_m * r.motor.qty for r in results)
                              + sum(sr.load.cable_length_m * sr.load.qty for sr in sp_results))
        add_item("Labour", "Panel wiring (per circuit)",
                 n_circuits, "circuit", LABOUR_RATE["Panel wiring (per motor circuit)"])
        add_item("Labour", "Cable pulling (branch)",
                 total_branch_cable, "m", LABOUR_RATE["Cable pulling (per metre, branch)"])
        add_item("Labour", f"Cable pulling (main, {main_cable_len}m)",
                 main_cable_len, "m", LABOUR_RATE["Cable pulling (per metre, main)"])
        add_item("Labour", "Commissioning",
                 n_motors, "motor", LABOUR_RATE["Commissioning (per motor)"])
        if has_plc:
            add_item("Labour", "PLC programming",
                     3, "day", LABOUR_RATE["PLC programming (per day)"])

    # ── Editable BOM table ────────────────────────────────────────────────────
    bom_df_default = pd.DataFrame(bom_items)

    edited_bom = st.data_editor(
        bom_df_default,
        use_container_width=True,
        hide_index=True,
        num_rows="dynamic",
        column_config={
            "Category":    st.column_config.TextColumn(width="small"),
            "Description": st.column_config.TextColumn(width="large"),
            "Qty":         st.column_config.NumberColumn(format="%.1f", min_value=0),
            "Unit":        st.column_config.TextColumn(width="small"),
            "Unit Price":  st.column_config.NumberColumn("Unit Price (THB)", format="%.0f", min_value=0),
            "Amount":      st.column_config.NumberColumn("Amount (THB)", format="%.0f", disabled=True),
            "Note":        st.column_config.TextColumn(width="medium"),
        },
        key="bom_editor",
    )

    # Recalculate amounts from edited qty × unit price
    if edited_bom is not None:
        edited_bom["Amount"] = edited_bom["Qty"] * edited_bom["Unit Price"]
        total = edited_bom["Amount"].sum()

        # Category subtotals
        subtotals = (
            edited_bom.groupby("Category")["Amount"]
            .sum()
            .reset_index()
            .rename(columns={"Amount": "Subtotal (THB)"})
            .sort_values("Subtotal (THB)", ascending=False)
        )
        subtotals["Subtotal (THB)"] = subtotals["Subtotal (THB)"].map("{:,.0f}".format)

        col_a, col_b = st.columns([1, 2])
        with col_a:
            st.subheader(f"💵 Total: {total:,.0f} THB")
            st.dataframe(subtotals, hide_index=True, use_container_width=True)

        with col_b:
            # Category pie chart
            chart_data = (
                edited_bom.groupby("Category")["Amount"]
                .sum()
                .reset_index()
            )
            st.bar_chart(chart_data.set_index("Category")["Amount"])

    # Export button
    if edited_bom is not None:
        csv = edited_bom.to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            "⬇ Export BOM to CSV",
            data=csv,
            file_name="electrical_bom.csv",
            mime="text/csv",
        )

# ══════════════════════════════════════════════════════════════════════════════
# TAB 3 — PLC I/O Estimate
# ══════════════════════════════════════════════════════════════════════════════
with tab_plc:
    st.subheader("PLC I/O Estimation")

    if not has_plc:
        st.info("ตู้นี้ตั้งค่าเป็น **ไม่มี PLC** (hard-wired) — เปิด \"มี PLC\" ใน sidebar "
                "เพื่อคำนวณ I/O และเลือกรุ่น PLC")
    else:
        plc_cfg = estimate_plc_io(
            motors,
            brand=plc_brand,
            model=plc_model,
            extra_di=int(extra_di),
            extra_dq=int(extra_dq),
            sensor_di=sensor_di,
            sensor_ai=sensor_ai,
        )

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("DI Required", plc_cfg.di_needed,
                  help=f"รวมจาก sensor {sensor_di} DI")
        c2.metric("DQ Required", plc_cfg.dq_needed)
        c3.metric("AI Required", plc_cfg.ai_needed,
                  help=f"รวมจาก sensor {sensor_ai} AI")
        c4.metric("AQ Required", plc_cfg.aq_needed)

        if sensor_comm > 0:
            st.info(f"📡 อุปกรณ์สื่อสาร (Comm) {sensor_comm} ตัว เช่น Barcode Scanner — "
                    f"ต่อผ่าน Ethernet/Serial ไม่นับเป็น DI/AI (อาจต้องใช้ switch hub หรือ CM module)")

        st.markdown(f"**Selected CPU:** `{plc_cfg.model}` ({plc_cfg.brand})")

        if plc_cfg.modules_needed:
            st.markdown("**Expansion Modules Needed:**")
            for mod in plc_cfg.modules_needed:
                st.markdown(f"- `{mod}`")
        else:
            st.success("CPU base unit I/O is sufficient — no expansion modules needed.")

        # PLC BOM sub-table
        st.subheader("PLC Equipment List")
        plc_bom_rows = []

        cpu_key = f"{plc_cfg.model}"
        cpu_price = PLC_PRICE.get(cpu_key, 0)
        plc_bom_rows.append({
            "Item": f"PLC CPU — {plc_cfg.brand} {plc_cfg.model}",
            "Qty": 1, "Unit": "EA",
            "Unit Price (THB)": cpu_price,
            "Amount (THB)": cpu_price,
        })

        from collections import Counter
        mod_counts = Counter(plc_cfg.modules_needed)
        for mod, cnt in mod_counts.items():
            mod_key = mod.split(" (×")[0]  # strip multiplier suffix
            mprice = PLC_PRICE.get(mod_key, 0)
            plc_bom_rows.append({
                "Item": mod,
                "Qty": cnt, "Unit": "EA",
                "Unit Price (THB)": mprice,
                "Amount (THB)": cnt * mprice,
            })

        plc_bom_df = pd.DataFrame(plc_bom_rows)
        edited_plc_bom = st.data_editor(
            plc_bom_df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Unit Price (THB)": st.column_config.NumberColumn(format="%.0f", min_value=0),
                "Amount (THB)":     st.column_config.NumberColumn(format="%.0f", disabled=True),
            },
            key="plc_bom_editor",
        )

        if edited_plc_bom is not None:
            plc_total = (edited_plc_bom["Qty"] * edited_plc_bom["Unit Price (THB)"]).sum()
            st.metric("PLC Equipment Total", f"{plc_total:,.0f} THB")

        with st.expander("I/O Assignment Logic"):
            io_rows = []
            for m in motors:
                if m.control == "VSD":
                    io_rows.append({
                        "Motor": m.name, "kW": m.kw, "Qty": m.qty,
                        "DI/unit": 2, "DQ/unit": 1, "AQ/unit": 1,
                        "Notes": "Run-FB, Fault | Enable | Speed ref 0-10V"
                    })
                elif m.control == "Y-D":
                    io_rows.append({
                        "Motor": m.name, "kW": m.kw, "Qty": m.qty,
                        "DI/unit": 2, "DQ/unit": 3, "AQ/unit": 0,
                        "Notes": "Run-FB, Fault | Main+Star+Delta contactors"
                    })
                elif m.control == "SS":
                    io_rows.append({
                        "Motor": m.name, "kW": m.kw, "Qty": m.qty,
                        "DI/unit": 2, "DQ/unit": 1, "AQ/unit": 0,
                        "Notes": "Top-of-ramp FB, Fault | Run command"
                    })
                else:
                    io_rows.append({
                        "Motor": m.name, "kW": m.kw, "Qty": m.qty,
                        "DI/unit": 2, "DQ/unit": 2, "AQ/unit": 0,
                        "Notes": "Run-FB, Fault | Run, Reverse"
                    })
            st.dataframe(pd.DataFrame(io_rows), hide_index=True, use_container_width=True)
            st.markdown(f"**+ System extras:** {extra_di} DI, {extra_dq} DQ "
                        f"(E-stop, door interlock, alarm reset, etc.)")

# ══════════════════════════════════════════════════════════════════════════════
# TAB 4 — Panel Layout (graphic front view)
# ══════════════════════════════════════════════════════════════════════════════
with tab_layout:
    st.subheader("MCC Panel Layout — Front View")
    st.caption("จัดวางอัตโนมัติจากข้อมูล motor input · ขนาดอุปกรณ์เป็นมิลลิเมตรตามจริง · "
               "ชี้เมาส์ที่อุปกรณ์เพื่อดูรายละเอียด")

    # Panel drawing is heavy (hundreds of plotly shapes). Build it only when the
    # user asks — so editing values in other tabs doesn't rebuild/redraw it.
    lay_c1, lay_c2 = st.columns([1, 2])
    if lay_c1.button("🔄 สร้าง / อัพเดท Panel Layout", type="primary",
                     use_container_width=True):
        st.session_state.show_layout = True
    lay_c2.caption("⚡ แยกการวาดผังออกจากการแก้ค่า — กดปุ่มนี้เมื่อต้องการดู/อัพเดทผัง "
                   "(ช่วยให้การแก้ค่าในแท็บอื่นไม่หน่วง)")

    if not st.session_state.get("show_layout"):
        st.info("กดปุ่ม **🔄 สร้าง / อัพเดท Panel Layout** ด้านบนเพื่อแสดงผังตู้ — "
                "ผังมีอุปกรณ์จำนวนมาก จึงวาดเมื่อกดปุ่มเท่านั้นเพื่อความเร็ว")
    else:
        # ── Section 1: Incoming — Main CB + 3× ABB fuse + W-OP4 + Power Supply ──
        main_is_mccb_l = feeder.main_cb_at > 63
        sec_incoming = [
            main_cb_comp(feeder.main_cb_at, main_is_mccb_l),
            fuse_comp("L1"), fuse_comp("L2"), fuse_comp("L3"),
            wop4_comp("Phase Protector"),
            ps_comp("Power supply 24VDC 5A"),
        ]

        # ── Section 2: PLC — CPU + expansion modules ──
        sec_plc: list = []
        if has_plc:
            plc_cfg_l = estimate_plc_io(
                motors, brand=plc_brand, model=plc_model,
                extra_di=int(extra_di), extra_dq=int(extra_dq),
                sensor_di=sensor_di, sensor_ai=sensor_ai,
            )
            sec_plc = [plc_cpu_comp(f"{plc_brand} {plc_model}")]
            for mod in plc_cfg_l.modules_needed:
                sec_plc.append(plc_sm_comp(mod))

        # ── Section 3: Inverters (VSD motors) ──
        sec_vsd: list = []
        for r in results:
            if r.motor.control == "VSD":
                for i in range(r.motor.qty):
                    nm = r.motor.name if r.motor.qty == 1 else f"{r.motor.name} #{i+1}"
                    sec_vsd.append(inverter_comp(nm, r.motor.kw, r.motor.vsd_brand))
            elif r.motor.control == "SS":
                for i in range(r.motor.qty):
                    nm = r.motor.name if r.motor.qty == 1 else f"{r.motor.name} #{i+1}"
                    sec_vsd.append(softstart_comp(nm, r.motor.kw))

        # ── Section 4: Motor branch — MPCB (MS116) for every motor incl. VSD ──
        sec_branch: list = []
        for r in results:
            for i in range(r.motor.qty):
                nm = r.motor.name if r.motor.qty == 1 else f"{r.motor.name} #{i+1}"
                model = ms116_model(r.fla)
                sec_branch.append(mpcb_comp(nm, r.motor.kw, model))
                if r.motor.control == "DOL":
                    sec_branch.append(contactor_comp(nm, r.motor.kw))
                elif r.motor.control == "Y-D":
                    for _ in range(3):
                        sec_branch.append(contactor_comp(nm, r.motor.kw))
                # VSD / SS: no line contactor (drive/bypass handles switching)

        # ── Section 5: Single-phase MCB 1P ──
        sec_sp: list = []
        for sr in sp_results:
            for i in range(sr.load.qty):
                nm = sr.load.name if sr.load.qty == 1 else f"{sr.load.name} #{i+1}"
                sec_sp.append(mcb1p_comp(nm, sr.branch_cb_at))

        # ── Section 6: Interface relays (RXG26BD + socket), ≥ จำนวน inverter ──
        sec_relay: list = []
        for i in range(n_relays):
            tag = f"VSD interface #{i+1}" if i < n_vsd else f"Aux relay #{i+1}"
            sec_relay.append(relay_comp(tag))

        # ── Section 7: Terminals (2 per motor phase-set + sensors) ──
        n_term = (sum(m.qty for m in motors) * 4
                  + sum(s.qty for s in sp_loads) * 2
                  + sensor_di * 2 + sensor_ai * 2)
        sec_term = [terminal_comp(n_term)] if n_term else []

        sections = [
            ("INCOMING / CONTROL", sec_incoming),
            ("PLC", sec_plc),
            ("MOTOR BRANCH (MPCB + MC)", sec_branch),   # MPCB อยู่เหนือ VSD
            ("DRIVES (VSD / SOFT START)", sec_vsd),
            ("1-PHASE BRANCH (MCB 1P)", sec_sp),
            (f"INTERFACE RELAYS (RXG26BD ×{n_relays})", sec_relay),
            ("TERMINALS", sec_term),
        ]

        fig, (pw, ph) = build_panel_figure(sections, theme=PANEL_THEME)
        st.plotly_chart(fig, use_container_width=True)

        # Summary metrics + legend
        n_dev = sum(len(s[1]) for s in sections)
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Recommended Panel (W×H)", f"{pw} × {ph} mm")
        m2.metric("Total Devices", n_dev)
        m3.metric("Interface Relays", f"{n_relays}", f"VSD {n_vsd} + extra {extra_relays}",
                  delta_color="off")
        m4.metric("Terminals", n_term)

        st.markdown("""
**Legend:**
🟫 Main CB · ◻ ABB E91/32 Fuse ×3 · 🟥 WIP W-OP4 (Phase Protector + Volt Meter) · ⬛ Power Supply · 🟪 PLC/SM ·
🟣 VSD (สีม่วง = Optidrive E3 จริง — มีจอ LED แดง + ปุ่มกด) · 🟧 Soft Starter ·
🟦 MPCB (MS116) / Contactor · 🟩 MCB · ◽ Relay RXG26BD (เทา + LED เขียว) · 🟨 Terminal Blocks

> 🔎 VSD ที่เลือกแบรนด์ **Sumitomo E3 / Invertek** จะวาดด้วยขนาดเฟรมจริงจาก datasheet
> (Size 1: 83×173 · Size 2: 110×221 · Size 3: 131×261 · Size 4: 184×333 mm) + หน้าจอ LED

> ⚠️ เป็น layout เบื้องต้นสำหรับประเมินขนาดตู้ — ยังไม่คิดความลึก (depth),
> การระบายความร้อน, และระยะ clearance เฉพาะรุ่น (เช่น MS116 ต้องห่างแนวตั้ง 150mm)
    """)


# ══════════════════════════════════════════════════════════════════════════════
# TAB 5 — Standards reference (วสท.)
# ══════════════════════════════════════════════════════════════════════════════
with tab_wireway:
    st.subheader("📏 คำนวณขนาดราง Wireway / ท่อร้อยสาย (Conduit)")
    st.caption(
        "เลือก **ชนิดสาย + ขนาด + จำนวนเส้น** ในตารางด้านล่าง แล้วกด **ยืนยันและคำนวณ** → "
        "โปรแกรมรวมพื้นที่หน้าตัดสาย แล้วเลือก **ราง Wireway** (สาย ≤ 20%) และ **ท่อร้อยสาย** "
        "(สาย ≤ 40%) ที่เล็กที่สุดที่พอดี (เกณฑ์ วสท. / NEC)"
    )

    if "wireway_rows" not in st.session_state:
        st.session_state.wireway_rows = pd.DataFrame([
            {"ชนิดสาย": "THW (IEC01)", "ขนาด (mm²)": 2.5, "จำนวน (เส้น)": 12},
            {"ชนิดสาย": "VCT-3C", "ขนาด (mm²)": 2.5, "จำนวน (เส้น)": 6},
        ])

    # ── Input form: edits commit only when the confirm button is pressed ──
    with st.form("wireway_form"):
        edited = st.data_editor(
            st.session_state.wireway_rows,
            num_rows="dynamic",
            use_container_width=True,
            hide_index=True,
            key="wireway_editor",
            column_config={
                "ชนิดสาย": st.column_config.SelectboxColumn(
                    "ชนิดสาย", options=CABLE_TYPE_OPTIONS, required=True,
                    help="THW/NYY/CV = สายกำลัง · VCT/CVV/VTF/YSLY-JZ/VCT-G = สายคอนโทรล/สื่อสาร"),
                "ขนาด (mm²)": st.column_config.SelectboxColumn(
                    "ขนาด (mm²)", options=CABLE_SIZE_OPTIONS, required=True),
                "จำนวน (เส้น)": st.column_config.NumberColumn(
                    "จำนวน (เส้น)", min_value=0, step=1, format="%d", required=True),
            },
        )
        confirmed = st.form_submit_button("✅ ยืนยันและคำนวณ", type="primary",
                                          use_container_width=True)

    if confirmed:
        st.session_state.wireway_rows = edited.reset_index(drop=True)
        st.session_state.wireway_done = True

    if not st.session_state.get("wireway_done"):
        st.info("👆 กรอกรายการสายแล้วกด **ยืนยันและคำนวณ** เพื่อหาขนาดราง/ท่อ")
    else:
        rows = st.session_state.wireway_rows
        detail_rows = []
        total_area = 0.0
        warnings = []
        for _, row in rows.iterrows():
            ctype = row["ชนิดสาย"]
            size = row["ขนาด (mm²)"]
            qty = int(row["จำนวน (เส้น)"]) if pd.notna(row["จำนวน (เส้น)"]) else 0
            if not ctype or pd.isna(size) or qty <= 0:
                continue
            area1 = cable_area(ctype, float(size))
            if area1 is None:
                warnings.append(f"{ctype} ขนาด {size:g} mm² — ไม่มีในตาราง (ข้ามแถวนี้)")
                continue
            line_area = area1 * qty
            total_area += line_area
            detail_rows.append({
                "ชนิดสาย": ctype, "ขนาด (mm²)": f"{float(size):g}", "จำนวน": qty,
                "พื้นที่/เส้น (mm²)": round(area1, 2),
                "พื้นที่รวม (mm²)": round(line_area, 2),
            })

        for w in warnings:
            st.warning("⚠️ " + w)

        ww_label, ww_area, ww_pct = select_wireway(total_area)
        cd_label, cd_area, cd_pct = select_conduit(total_area)

        c1, c2, c3 = st.columns(3)
        c1.metric("พื้นที่สายรวม", f"{total_area:,.0f} mm²")
        c2.metric("ราง Wireway (≤20%)", ww_label or "—",
                  f"{ww_pct:.1f}% ของหน้าตัด" if ww_label else None)
        c3.metric("ท่อร้อยสาย Conduit (≤40%)", cd_label or "—",
                  f"{cd_pct:.1f}% ของหน้าตัด" if cd_label else None)

        if ww_label:
            st.success(
                f"✅ **ราง Wireway: {ww_label} mm** (หน้าตัด {ww_area:,.0f} mm²) — "
                f"ต้องการหน้าตัด ≥ {total_area / WIREWAY_FILL:,.0f} mm² (สาย ≤ 20%)\n\n"
                f"✅ **ท่อร้อยสาย: {cd_label}** (หน้าตัด {cd_area:,.0f} mm²) — "
                f"ต้องการหน้าตัด ≥ {total_area / CONDUIT_FILL:,.0f} mm² (สาย ≤ 40%)"
            )

        if detail_rows:
            st.markdown("#### รายละเอียดการคำนวณ")
            st.dataframe(pd.DataFrame(detail_rows), hide_index=True,
                         use_container_width=True)

    with st.expander("📋 ตารางขนาดราง Wireway (20%) และ ท่อร้อยสาย (40%)"):
        cw1, cw2 = st.columns(2)
        with cw1:
            st.markdown("**Wireway W×H (mm)**")
            st.dataframe(pd.DataFrame([
                {"ขนาดราง (mm)": lbl, "หน้าตัด (mm²)": f"{a:,.0f}",
                 "ใช้ได้ 20% (mm²)": f"{a * WIREWAY_FILL:,.0f}"}
                for lbl, a in WIREWAY_SIZES
            ]), hide_index=True, use_container_width=True, height=340)
        with cw2:
            st.markdown("**Conduit (ท่อร้อยสาย)**")
            st.dataframe(pd.DataFrame([
                {"ขนาดท่อ": lbl, "หน้าตัด (mm²)": f"{a:,.0f}",
                 "ใช้ได้ 40% (mm²)": f"{a * CONDUIT_FILL:,.0f}"}
                for lbl, a in CONDUIT_SIZES
            ]), hide_index=True, use_container_width=True, height=340)

    with st.expander("📐 ตารางพื้นที่หน้าตัดสาย (mm² ต่อเส้น — รวมฉนวน)"):
        area_df = pd.DataFrame(
            {t: AREA_DATA[t] for t in CABLE_TYPE_OPTIONS}
        ).T
        area_df = area_df.reindex(columns=CABLE_SIZE_OPTIONS)
        area_df.index.name = "ชนิดสาย \\ ขนาด (mm²)"
        st.dataframe(area_df, use_container_width=True, height=420)

    st.info("📌 เกณฑ์: พื้นที่หน้าตัดสายรวม ≤ **20%** ของราง Wireway · ≤ **40%** ของท่อร้อยสาย · "
            "พื้นที่สายรวมฉนวน (OD) จากตารางผู้ผลิต — POWER: THW/NYY/CV · "
            "CONTROL/COMM: VCT/CVV/VTF/YSLY-JZ(OZ)/VCT-G")

# ══════════════════════════════════════════════════════════════════════════════
with tab_std:
    st.subheader("📖 ตารางมาตรฐานการออกแบบไฟฟ้า (วสท. / EIT 2564)")
    st.caption("ตารางอ้างอิงสำหรับการออกแบบ — ตรวจสอบกับมาตรฐาน วสท. ฉบับจริงก่อนใช้งานจริง")

    st.markdown("#### ตารางที่ 5-20 — สาย THW / IEC01 (Cu, PVC 70°C) · เดินในท่อร้อยสายในอากาศ")
    st.caption("พิกัดกระแส (A) @ตัวนำ 70°C, รอบ 40°C · แบ่งหมวด: **กลุ่มที่ 1 / กลุ่มที่ 2** × "
               "**จำนวนตัวนำกระแส 2 / 3** × **ลักษณะตัวนำ แกนเดียว / หลายแกน** · "
               "โปรแกรมใช้คอลัมน์ กลุ่ม 2 · 3 ตัวนำ · แกนเดียว (3 เฟส)")
    st.dataframe(table_5_20_df(), use_container_width=True, height=360)

    st.markdown("#### ตารางที่ 5-27 — สาย CV / XLPE (Cu, 90°C) · เดินในท่อร้อยสายในอากาศ")
    st.caption("พิกัดกระแส (A) @ตัวนำ 90°C, รอบ 40°C · แบ่งหมวดเดียวกับ 5-20 "
               "(กลุ่ม 1/2 × 2/3 ตัวนำ × แกนเดียว/หลายแกน) · IEC 60502-1 · "
               "XLPE ทนกระแสสูงกว่า PVC")
    st.dataframe(table_5_27_df(), use_container_width=True, height=360)

    cstd1, cstd2 = st.columns(2)
    with cstd1:
        st.markdown("#### ตารางที่ 4-1 — สายต่อหลักดิน (Grounding Electrode)")
        st.caption("ตามขนาดตัวนำประธานรวม (Cu)")
        st.dataframe(pd.DataFrame(TABLE_4_1), hide_index=True, use_container_width=True)
    with cstd2:
        st.markdown("#### ตารางที่ 4-2 — สายดินบริภัณฑ์ (Equipment Ground)")
        st.caption("ตามพิกัด CB / OCP (AT)")
        st.dataframe(pd.DataFrame(TABLE_4_2), hide_index=True, use_container_width=True)

    st.divider()
    c3, c4 = st.columns(2)
    with c3:
        st.markdown("#### แรงดันตก mV/A/m (Cu, PVC 70°C) — ตาราง ฐ.2")
        st.caption("VD = mV/A/m × I × L / 1000")
        df_vd = pd.DataFrame([
            {"ขนาด (mm²)": k, "3 เฟส": MVAM_3PH[k], "1 เฟส": MVAM_1PH.get(k, "-")}
            for k in sorted(MVAM_3PH.keys())
        ])
        st.dataframe(df_vd, hide_index=True, use_container_width=True, height=300)

        st.markdown("#### พิกัดเบรกเกอร์มาตรฐาน (AT)")
        st.caption("ขนาด standard ที่ใช้ปัดขึ้น")
        st.dataframe(pd.DataFrame({"AT (A)": STANDARD_CB_AT}),
                     hide_index=True, use_container_width=True, height=240)

    with c4:
        st.markdown("#### สูตร / เกณฑ์การออกแบบ (สรุป)")
        st.dataframe(pd.DataFrame(DESIGN_RULES), hide_index=True, use_container_width=True, height=420)

        st.markdown("#### Demand Factor ตามประเภทโหลด")
        st.dataframe(pd.DataFrame(DEMAND_FACTORS), hide_index=True, use_container_width=True)

        st.markdown("#### ตัวคูณปรับค่า (Ca / Cg)")
        st.dataframe(pd.DataFrame(CORRECTION_FACTORS), hide_index=True, use_container_width=True)

    st.info("📌 ตารางเหล่านี้เป็นค่าอ้างอิงเพื่อความสะดวก · มาตรฐานเต็มดูได้จาก วสท. "
            "(Thai Electrical Code 2021 / EIT 022001-22)")

