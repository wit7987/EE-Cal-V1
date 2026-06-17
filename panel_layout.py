"""
Panel Layout Generator — draws an MCC panel front view with Plotly.
Components are placed on DIN-rail rows with wiring ducts between rows,
sized from real device dimensions (mm).
"""

from dataclasses import dataclass

import plotly.graph_objects as go


# ─── Real component dimensions (W × H, mm) and colors ───────────────────────
@dataclass
class Comp:
    label: str          # short text drawn on the device
    hover: str          # full description for hover tooltip
    w: float
    h: float
    color: str
    text_color: str = "white"
    kind: str = "box"   # "box" | "drive" | "relay" | "plc" | ...
    accent: str = ""    # accent color for detail (display strip, fins)
    brandtag: str = ""  # small wordmark drawn on top strip of a "drive"
    tight: bool = False # modular DIN device — butts against neighbours (no gap)
    ports: int = 0      # PROFINET RJ45 ports (CPU only; 0 = signal module)
    sublabel: str = ""  # secondary line (e.g. "14DI/10DO·2AI")


def mpcb_comp(name: str, kw: float, model: str) -> Comp:
    """ABB MS116 manual motor starter (MPCB) — datasheet 45(W) × 90(H) mm.
    Charcoal body, rotary ON/OFF knob + current-setting dial, 3+3 screw terminals."""
    rating = model.replace("MS116-", "")
    return Comp(rating, f"ABB {model} MPCB — {name} ({kw}kW) · 45×90mm",
                45, 90, "#44474d", "white", kind="mpcb", accent="#e23b3b",
                brandtag=model, tight=True)


def contactor_comp(name: str, kw: float) -> Comp:
    return Comp("MC", f"Contactor {kw}kW — {name}", 45, 80, "#5a9bd5", tight=True)


def mcb3p_comp(name: str, at: float) -> Comp:
    return Comp(f"MCB<br>{at:.0f}A", f"MCB 3P {at:.0f}A — {name}", 54, 85, "#2ca02c",
                tight=True)


def mcb1p_comp(name: str, at: float) -> Comp:
    return Comp(f"{at:.0f}A", f"MCB 1P {at:.0f}A — {name}", 18, 85, "#98df8a", "black",
                tight=True)


# Invertek Optidrive E3 (= Sumitomo E3) real frame sizes, 3φ 400V (W × H mm)
# Source: ODE-3-240058-3F42 datasheet (Size 2) + Optidrive E3 catalog
OPTIDRIVE_E3_FRAMES = [  # (max_kW, W, H, frame_no)
    (1.5, 83, 173, 1),    # Size 1 confirmed by datasheet (1.5kW, ODE-3-140041)
    (4.0, 110, 221, 2),   # Size 2 confirmed by datasheet (2.2kW, ODE-3-240058)
    (11.0, 131, 261, 3),
    (22.0, 184, 333, 4),
]


def inverter_comp(name: str, kw: float, brand: str = "") -> Comp:
    """
    VSD front-view box. For Invertek/Sumitomo Optidrive E3 use real frame
    dimensions + charcoal body with cyan display (matches datasheet look);
    other brands use approximate frames.
    """
    is_optidrive = ("Sumitomo" in brand) or ("Invertek" in brand) or ("Optidrive" in brand)

    if is_optidrive:
        w = h = 0
        frame = 1
        for max_kw, fw, fh, fno in OPTIDRIVE_E3_FRAMES:
            if kw <= max_kw:
                w, h, frame = fw, fh, fno
                break
        else:
            w, h, frame = 184, 333, 4
        body, accent, txt = "#6d28d9", "#ff4d4d", "white"   # Optidrive aubergine purple + red LED
        label = f"E3 · {kw}kW"
        brandtag = "INVERTEK"
        hover = (f"Optidrive E3 (Size {frame}) {kw}kW — {name}<br>"
                 f"{w}×{h} mm · IP20 · {brand}")
    else:
        # Generic inverter frame (e.g. ATV320 / Delta / ABB) — approximate
        if kw <= 0.75:
            w, h = 60, 145
        elif kw <= 2.2:
            w, h = 75, 175
        elif kw <= 5.5:
            w, h = 110, 230
        elif kw <= 11:
            w, h = 140, 265
        else:
            w, h = 180, 310
        body, accent, txt = "#7c3aed", "#ffd9a8", "white"   # purple drive + amber display
        label = f"VSD · {kw}kW"
        brandtag = (brand.split()[0].upper() if brand else "VFD")
        hover = f"Inverter {kw}kW — {name}" + (f" · {brand}" if brand else "")

    return Comp(label, hover, w, h, body, txt, kind="drive", accent=accent, brandtag=brandtag)


def relay_comp(name: str) -> Comp:
    """Schneider Harmony RXG26BD relay on RGZE08E socket — front view (face).
    Datasheet face = Width 16mm (rail pitch) × Length 69.6mm (73.3 max) tall,
    with 2×2 screw terminals at top (COM/NO) and bottom (COIL/A+).
    The 50.2mm 'Height' is the depth/projection toward the door (not in front view)."""
    return Comp("RXG2", f"Relay RXG26BD + Socket RGZE08E — {name}<br>"
                "24VDC · 2 C/O 5A · 16(W) × 73.3(H) × 50.2(D) mm",
                16, 73.3, "#aeb8c7", "black", kind="relay", accent="#22c55e",
                brandtag="RXG26BD", tight=True)


def fuse_comp(name: str) -> Comp:
    """ABB E 91/32 fuse switch disconnector (1-pole, 10×38mm cylindrical fuse).
    Datasheet: 18mm/1 module (W) × 85mm (H). 3φ uses 3 units side by side."""
    return Comp("FU", f"ABB E 91/32 fuse holder — {name}<br>"
                "1P · 10×38mm gG · 32A · 18×85mm",
                18, 85, "#cbd5e1", "black", kind="fuse", accent="#ef4444", tight=True)


def wop4_comp(name: str = "Phase Protector") -> Comp:
    """WIP W-OP4 3φ over/under/unbalance voltage protection relay + volt meter.
    Datasheet: 60(W) × 79.5(H) × 103.9(D) mm, DIN rail."""
    return Comp("W-OP4", f"WIP W-OP4 Protection Relay — {name}<br>"
                "3Ø OV/UV/UB + Volt Meter · DPDT 5A · 60×79.5mm",
                60, 79.5, "#8a1c1c", "white", kind="wop4", accent="#ff4d4d",
                brandtag="WIP")


def softstart_comp(name: str, kw: float) -> Comp:
    # ATS01/PSR-ish frame sizes
    if kw <= 4.0:
        w, h = 45, 130
    elif kw <= 11:
        w, h = 55, 160
    else:
        w, h = 90, 200
    return Comp(f"SS · {kw}kW", f"Soft Starter {kw}kW — {name}", w, h,
                "#d98324", "white", kind="drive", accent="#ffe3b0", brandtag="SOFT START")


def main_cb_comp(at: float, is_mccb: bool) -> Comp:
    if is_mccb:
        return Comp(f"MCCB<br>{at:.0f}A", f"Main MCCB 3P {at:.0f}A", 105, 165, "#8c564b")
    return Comp(f"MAIN<br>{at:.0f}A", f"Main MCB 3P {at:.0f}A", 54, 85, "#8c564b")


# Siemens S7-1200 product look (datasheet photo): desaturated blue-grey body,
# light hinged doors, dark removable terminal blocks top & bottom.
S71200_BODY = "#8a9099"
S71200_DOOR = "#9ba2aa"
S71200_TERM = "#3c4046"


def plc_cpu_comp(model: str) -> Comp:
    """Siemens S7-1200 CPU front view (datasheet dims).
    CPU 1214C = 110mm 1 PROFINET port (14DI/10DO/2AI);
    CPU 1215C = 130mm 2 PROFINET ports + 2AO."""
    if "1215" in model:
        w, ports, sub = 130, 2, "14DI/10DO·2AI/2AO"
    elif "1212" in model:
        w, ports, sub = 90, 1, "8DI/6DO·2AI"
    else:  # 1214C
        w, ports, sub = 110, 1, "14DI/10DO·2AI"
    import re
    m = re.search(r"(12\d{2}C)", model)            # extract "1214C" etc.
    short = m.group(1) if m else "CPU"
    return Comp(f"CPU<br>{short}", f"Siemens SIMATIC S7-1200 {model}<br>"
                f"{sub} · {w}×100×75mm · FW V4.7 · {ports} PROFINET",
                w, 100, S71200_BODY, "white", kind="plc",
                accent="#22c55e", brandtag="SIEMENS", ports=ports, sublabel=sub)


def plc_sm_comp(name: str) -> Comp:
    """Siemens S7-1200 signal module front view.
    SM1223 16DI/16DQ = 70mm; SM1221 16DI / 8-point SM = 45mm (datasheet)."""
    short = name.split()[0] if name else "SM"
    # Datasheet widths: SM1223 16DI/16DQ = 70mm; SM1221/SM1222/analog SM = 45mm
    w = 70 if "1223" in short else 45
    io = name.split(maxsplit=1)[1] if " " in name else ""
    return Comp(f"SM<br>{short.replace('SM','')}", f"Siemens S7-1200 {name}<br>"
                f"{w}×100×75mm · signal module",
                w, 100, S71200_BODY, "white", kind="plc",
                accent="#3b82f6", brandtag="SIEMENS", ports=0, sublabel=io)


def ps_comp(label: str = "PS 24VDC") -> Comp:
    return Comp("PS<br>24V", label, 40, 125, "#7f7f7f")


def terminal_comp(n: int) -> Comp:
    w = max(80, min(600, n * 6))   # ~6 mm per terminal
    return Comp(f"TB ×{n}", f"Terminal blocks ×{n} (~6mm/pc)", w, 70, "#bcbd22", "black")


# MS116 selection by motor FLA (from ABB MS116 datasheet — setting ranges)
MS116_RANGES = [  # (upper_setting_A, model)
    (0.16, "MS116-0.16"), (0.25, "MS116-0.25"), (0.4, "MS116-0.4"),
    (0.63, "MS116-0.63"), (1.0, "MS116-1.0"), (1.6, "MS116-1.6"),
    (2.5, "MS116-2.5"), (4.0, "MS116-4.0"), (6.3, "MS116-6.3"),
    (10.0, "MS116-10"), (12.0, "MS116-12"), (16.0, "MS116-16"),
    (20.0, "MS116-20"), (25.0, "MS116-25"), (32.0, "MS116-32"),
]


def ms116_model(fla: float) -> str:
    """Pick the MS116 whose setting range covers the motor FLA."""
    for upper, model in MS116_RANGES:
        if fla <= upper:
            return model
    return "MS116-32"


# ─── Row packer ──────────────────────────────────────────────────────────────
GAP = 12          # mm between devices
DUCT_H = 60       # PVC trunking height (60×80 wireduct, real panel)
PLATE_INSET = 35  # enclosure → mounting plate gap
SIDE_DUCT_W = 45  # vertical PVC trunking width (left & right)
DEV_LEFT = PLATE_INSET + SIDE_DUCT_W   # device area left edge
SIDE_MARGIN = DEV_LEFT                  # back-compat alias
TOP_MARGIN = 40   # gap from plate top to the first (top) wireduct
CLEAR = 30        # clearance between a wireduct and the devices (each side)
SEC_LABEL_H = 20  # height reserved for a section title
BOTTOM_MARGIN = 30


def gap_between(prev: Comp, cur: Comp) -> float:
    """No gap between two modular DIN devices (they clip together); else GAP."""
    return 0.0 if (prev.tight and cur.tight) else GAP


def pack_rows(components: list[Comp], usable_w: float) -> list[list[Comp]]:
    """Greedy left-to-right packing into rows."""
    rows: list[list[Comp]] = []
    cur: list[Comp] = []
    x = 0.0
    for c in components:
        g = gap_between(cur[-1], c) if cur else 0.0
        need = c.w + g
        if cur and x + need > usable_w:
            rows.append(cur)
            cur, x = [], 0.0
            need = c.w
        cur.append(c)
        x += need
    if cur:
        rows.append(cur)
    return rows


STANDARD_PANELS = [  # (W, H) mm — wall-mount → free-stand
    (600, 800), (700, 1000), (800, 1200),
    (1000, 1500), (1200, 1800), (1200, 2000), (1600, 2000),
]

# Structural colors for the GA drawing (device colors stay product-accurate)
PANEL_THEMES = {
    "dark": {
        "enc_line": "#4a4d55", "enc_fill": "#1b1c20",
        "plate_line": "#34373e", "plate_fill": "#232429",
        "duct_line": "#34373e", "duct_fill": "#1a1b1e", "duct_text": "#6b6e76",
        "slot": "#2a2c31", "rail": "#5a5d65", "rail_dot": "#878a92",
        "section": "#f5b942", "title": "#cfd2d8",
        "dim_w": "#7f8289", "dim_h": "#7f8289", "dim_bg": "#1b1c20",
    },
    "light": {
        "enc_line": "#0891b2", "enc_fill": "#ffffff",
        "plate_line": "#94a3b8", "plate_fill": "#eef2f7",
        "duct_line": "#cbd5e1", "duct_fill": "#e2e8f0", "duct_text": "#94a3b8",
        "slot": "#cbd5e1", "rail": "#94a3b8", "rail_dot": "#64748b",
        "section": "#0e7490", "title": "#0e7490",
        "dim_w": "#16a34a", "dim_h": "#d97706", "dim_bg": "#ffffff",
    },
}


def build_panel_figure(
    sections: list[tuple[str, list[Comp]]],
    theme: str = "dark",
) -> tuple[go.Figure, tuple[int, int]]:
    """
    sections: list of (section_title, components) — each section packs into
    its own rows, separated by wiring ducts. Returns (figure, (panel_w, panel_h)).
    """
    # Try panel widths until height fits the matching standard size
    for panel_w, panel_h in STANDARD_PANELS:
        usable_w = panel_w - 2 * DEV_LEFT

        # Pack all sections.  Vertical flow (top→bottom):
        #   TOP_MARGIN · [top wireduct] · per section: label · per row:
        #   CLEAR · devices(row_h) · CLEAR · [wireduct]
        packed: list[tuple[str, list[list[Comp]]]] = []
        y = TOP_MARGIN + DUCT_H                    # top wireduct
        for title, comps in sections:
            if not comps:
                continue
            rows = pack_rows(comps, usable_w)
            packed.append((title, rows))
            y += SEC_LABEL_H
            for row in rows:
                y += CLEAR + max(c.h for c in row) + CLEAR + DUCT_H
        needed_h = y + BOTTOM_MARGIN
        if needed_h <= panel_h:
            break
    # (falls through with biggest panel if nothing fits)

    t = PANEL_THEMES.get(theme, PANEL_THEMES["dark"])
    fig = go.Figure()

    # ── Enclosure + mounting back-plate ──
    fig.add_shape(type="rect", x0=0, y0=0, x1=panel_w, y1=panel_h,
                  line=dict(color=t["enc_line"], width=3), fillcolor=t["enc_fill"])
    fig.add_shape(type="rect", x0=PLATE_INSET, y0=PLATE_INSET,
                  x1=panel_w - PLATE_INSET, y1=panel_h - PLATE_INSET,
                  line=dict(color=t["plate_line"], width=1.5), fillcolor=t["plate_fill"])

    # ── Vertical PVC trunking (left & right of device area) ──
    plate_top, plate_bot = panel_h - PLATE_INSET - 6, PLATE_INSET + 6
    for vx0 in (PLATE_INSET + 4, panel_w - PLATE_INSET - 4 - SIDE_DUCT_W):
        fig.add_shape(type="rect", x0=vx0, y0=plate_bot, x1=vx0 + SIDE_DUCT_W, y1=plate_top,
                      line=dict(color=t["duct_line"], width=1), fillcolor=t["duct_fill"])
        fig.add_annotation(x=vx0 + SIDE_DUCT_W / 2, y=panel_h / 2,
                           text="PVC TRUNKING 60×80", showarrow=False, textangle=-90,
                           font=dict(size=7, color=t["duct_text"]))

    # ── Dimension lines (W bottom / H left) ──
    fig.add_shape(type="line", x0=0, x1=panel_w, y0=-28, y1=-28,
                  line=dict(color=t["dim_w"], width=1))
    for dx in (0, panel_w):
        fig.add_shape(type="line", x0=dx, x1=dx, y0=-20, y1=-36,
                      line=dict(color=t["dim_w"], width=1))
    fig.add_annotation(x=panel_w / 2, y=-28, text=f"<b>{panel_w}</b>", showarrow=False,
                       font=dict(size=11, color=t["dim_w"]), bgcolor=t["dim_bg"])
    fig.add_shape(type="line", x0=-28, x1=-28, y0=0, y1=panel_h,
                  line=dict(color=t["dim_h"], width=1))
    for dy in (0, panel_h):
        fig.add_shape(type="line", x0=-20, x1=-36, y0=dy, y1=dy,
                      line=dict(color=t["dim_h"], width=1))
    fig.add_annotation(x=-28, y=panel_h / 2, text=f"<b>{panel_h}</b>", showarrow=False,
                       textangle=-90, font=dict(size=11, color=t["dim_h"]), bgcolor=t["dim_bg"])

    duct_x0, duct_x1 = PLATE_INSET + 4, panel_w - PLATE_INSET - 4

    def draw_hduct(top_y: float, label: str = "PVC TRUNKING 60×80") -> None:
        """Horizontal wireduct whose top edge sits `top_y` below the plate top."""
        sy1 = panel_h - top_y
        sy0 = panel_h - (top_y + DUCT_H)
        fig.add_shape(type="rect", x0=duct_x0, x1=duct_x1, y0=sy0, y1=sy1,
                      line=dict(color=t["duct_line"], width=1), fillcolor=t["duct_fill"])
        n_slot = int((duct_x1 - duct_x0) / 26)
        for k in range(1, n_slot):
            sx = duct_x0 + (duct_x1 - duct_x0) * k / n_slot
            fig.add_shape(type="line", x0=sx, x1=sx, y0=sy0 + 5, y1=sy1 - 5,
                          line=dict(color=t["slot"], width=1))
        fig.add_annotation(x=panel_w / 2, y=(sy0 + sy1) / 2, text=label,
                           showarrow=False, font=dict(size=7.5, color=t["duct_text"]),
                           bgcolor=t["duct_fill"])

    hover_x: list[float] = []
    hover_y: list[float] = []
    hover_text: list[str] = []

    y = TOP_MARGIN
    draw_hduct(y)                      # top wireduct (ข้างบนสุด)
    y += DUCT_H
    for title, rows in packed:
        # Section label band (above the section's first row)
        fig.add_annotation(x=DEV_LEFT, y=panel_h - y - SEC_LABEL_H / 2,
                           text=f"<b>{title}</b>", showarrow=False,
                           font=dict(size=10.5, color=t["section"]), xanchor="left")
        y += SEC_LABEL_H
        for row in rows:
            row_h = max(c.h for c in row)
            y += CLEAR                  # clearance below the upper wireduct
            # DIN rail (centred) — devices clip onto it at their vertical middle
            rail_y = panel_h - (y + row_h / 2)
            fig.add_shape(type="line", x0=DEV_LEFT - 8, x1=panel_w - DEV_LEFT + 8,
                          y0=rail_y, y1=rail_y, line=dict(color=t["rail"], width=5))
            fig.add_shape(type="line", x0=DEV_LEFT - 8, x1=panel_w - DEV_LEFT + 8,
                          y0=rail_y, y1=rail_y,
                          line=dict(color=t["rail_dot"], width=1, dash="dot"))
            x = DEV_LEFT
            for idx, c in enumerate(row):
                if idx > 0:
                    x += gap_between(row[idx - 1], c)
                x0, x1 = x, x + c.w
                # devices centred on the DIN rail (rail passes through middle)
                y0 = rail_y - c.h / 2
                y1 = rail_y + c.h / 2
                fig.add_shape(type="rect", x0=x0, y0=y0, x1=x1, y1=y1,
                              line=dict(color="#222", width=1.5), fillcolor=c.color)

                if c.kind == "drive":
                    # ── Realistic VFD front (Optidrive E3 look) ──
                    cw, ch = x1 - x0, c.h
                    cx = (x0 + x1) / 2
                    # subtle lighter highlight on left edge (3D feel)
                    fig.add_shape(type="rect", x0=x0, y0=y0, x1=x0 + cw * 0.10, y1=y1,
                                  line=dict(width=0),
                                  fillcolor="rgba(255,255,255,0.10)", layer="above")
                    # top logo/cap strip (darker shade of body)
                    fig.add_shape(type="rect", x0=x0, y0=y1 - ch * 0.10, x1=x1, y1=y1,
                                  line=dict(width=0), fillcolor="rgba(0,0,0,0.28)")
                    if c.brandtag:
                        fig.add_annotation(x=cx, y=y1 - ch * 0.05, text=c.brandtag,
                                           showarrow=False,
                                           font=dict(size=min(7, max(5, cw * 0.06)),
                                                     color="#e9d5ff"))
                    # LED display (dark window with red 7-seg style strip)
                    dw, dh = cw * 0.66, ch * 0.13
                    dx0, dx1 = cx - dw / 2, cx + dw / 2
                    dy1 = y1 - ch * 0.15
                    dy0 = dy1 - dh
                    fig.add_shape(type="rect", x0=dx0, y0=dy0, x1=dx1, y1=dy1,
                                  line=dict(color="#0a0a0a", width=1), fillcolor="#0a0a0a")
                    fig.add_annotation(x=cx, y=(dy0 + dy1) / 2, text="<b>50.0</b>",
                                       showarrow=False,
                                       font=dict(size=min(11, max(7, cw * 0.11)),
                                                 color=c.accent, family="monospace"))
                    # keypad buttons — 3 round keys under the display
                    by = dy0 - ch * 0.085
                    r = min(cw * 0.075, ch * 0.022)
                    for bx in (cx - dw * 0.30, cx, cx + dw * 0.30):
                        fig.add_shape(type="circle", x0=bx - r, y0=by - r,
                                      x1=bx + r, y1=by + r,
                                      line=dict(color="#c4b5fd", width=1),
                                      fillcolor="#5b21b6")
                    # green RUN led + red STOP led
                    ly = by - ch * 0.06
                    fig.add_shape(type="circle", x0=cx - dw*0.30 - r*0.5, y0=ly - r*0.5,
                                  x1=cx - dw*0.30 + r*0.5, y1=ly + r*0.5,
                                  line=dict(width=0), fillcolor="#22c55e")
                    fig.add_shape(type="circle", x0=cx + dw*0.30 - r*0.5, y0=ly - r*0.5,
                                  x1=cx + dw*0.30 + r*0.5, y1=ly + r*0.5,
                                  line=dict(width=0), fillcolor="#ef4444")
                    # heatsink fins at the bottom (vertical)
                    n_fin = max(5, int(cw / 14))
                    for k in range(1, n_fin):
                        fx = x0 + cw * k / n_fin
                        fig.add_shape(type="line", x0=fx, x1=fx,
                                      y0=y0 + ch * 0.03, y1=y0 + ch * 0.20,
                                      line=dict(color="rgba(0,0,0,0.30)", width=1))
                    # kW label on the smooth middle face
                    fig.add_annotation(x=cx, y=y0 + ch * 0.34, text=c.label,
                                       showarrow=False,
                                       font=dict(size=9, color=c.text_color))
                elif c.kind == "relay":
                    # ── RXG26BD + RGZE08E socket — FRONT VIEW (face 16 × 73.3) ──
                    # Tall narrow module: 2×2 screw terminals top (COM/NO) &
                    # bottom (COIL/A+); relay body + retaining clip in the middle.
                    cw, ch = x1 - x0, c.h
                    cx = (x0 + x1) / 2
                    band = ch * 0.23  # terminal cluster band (top & bottom)
                    for by0, by1 in ((y1 - band, y1), (y0, y0 + band)):
                        fig.add_shape(type="rect", x0=x0, y0=by0, x1=x1, y1=by1,
                                      line=dict(color="#222a36", width=0.5),
                                      fillcolor="#2b3242")
                        # 2 × 2 screw terminals
                        for tx in (x0 + cw * 0.30, x0 + cw * 0.70):
                            for ty in (by0 + (by1 - by0) * 0.30, by0 + (by1 - by0) * 0.70):
                                fig.add_shape(type="circle",
                                              x0=tx - 1.7, y0=ty - 1.7, x1=tx + 1.7, y1=ty + 1.7,
                                              line=dict(color="#7a6a30", width=0.5),
                                              fillcolor="#c9b568")
                    # relay body middle: round mounting hole
                    midy = (y0 + y1) / 2
                    rr = cw * 0.16
                    fig.add_shape(type="circle", x0=cx - rr, y0=midy - rr,
                                  x1=cx + rr, y1=midy + rr,
                                  line=dict(color="#6b7280", width=0.8), fillcolor="#39414f")
                    # status LED (green) just below the top terminal band
                    ly = y1 - band - ch * 0.06
                    fig.add_shape(type="circle", x0=cx - 2.2, y0=ly - 2.2,
                                  x1=cx + 2.2, y1=ly + 2.2,
                                  line=dict(width=0), fillcolor=c.accent)
                    # vertical model label between LED and hole
                    fig.add_annotation(x=cx, y=midy + ch * 0.16, text=c.brandtag,
                                       showarrow=False, textangle=-90,
                                       font=dict(size=6, color="#1f2937"))
                elif c.kind == "mpcb":
                    # ── ABB MS116 manual motor starter (45×90) ──
                    cw, ch = x1 - x0, c.h
                    cx = (x0 + x1) / 2
                    # line (top) & load (bottom) terminal bands — 3 screws each
                    bh = ch * 0.11
                    for by0, by1 in ((y1 - bh, y1), (y0, y0 + bh)):
                        fig.add_shape(type="rect", x0=x0, y0=by0, x1=x1, y1=by1,
                                      line=dict(width=0), fillcolor="#33363c")
                        for tx in (x0 + cw * 0.27, cx, x0 + cw * 0.73):
                            ty = (by0 + by1) / 2
                            fig.add_shape(type="circle", x0=tx - 1.6, y0=ty - 1.6,
                                          x1=tx + 1.6, y1=ty + 1.6,
                                          line=dict(color="#7a6a30", width=0.4),
                                          fillcolor="#c9b568")
                    # rotary ON/OFF actuator (upper-middle)
                    ky, kr = y0 + ch * 0.60, cw * 0.30
                    fig.add_shape(type="circle", x0=cx - kr, y0=ky - kr,
                                  x1=cx + kr, y1=ky + kr,
                                  line=dict(color="#23262b", width=1), fillcolor="#5b6068")
                    fig.add_shape(type="circle", x0=cx - kr * 0.6, y0=ky - kr * 0.6,
                                  x1=cx + kr * 0.6, y1=ky + kr * 0.6,
                                  line=dict(width=0), fillcolor="#23262b")
                    # knob indicator line (points up = ON)
                    fig.add_shape(type="line", x0=cx, x1=cx, y0=ky, y1=ky + kr * 0.55,
                                  line=dict(color="#e5e7eb", width=1.5))
                    # current-setting dial (below knob) with flathead slot
                    dy, dr = y0 + ch * 0.34, cw * 0.13
                    fig.add_shape(type="circle", x0=cx - dr, y0=dy - dr,
                                  x1=cx + dr, y1=dy + dr,
                                  line=dict(color="#6b7280", width=0.7), fillcolor="#2b2e33")
                    fig.add_shape(type="line", x0=cx - dr * 0.7, x1=cx + dr * 0.7,
                                  y0=dy, y1=dy, line=dict(color="#9aa0a8", width=1))
                    # TEST button (small red) beside the dial
                    fig.add_shape(type="rect", x0=cx + cw * 0.22, y0=dy - ch * 0.022,
                                  x1=cx + cw * 0.34, y1=dy + ch * 0.022,
                                  line=dict(width=0), fillcolor=c.accent)
                    # rating label (between dial and bottom terminals)
                    fig.add_annotation(x=cx, y=y0 + ch * 0.19, text=f"<b>{c.label}</b>",
                                       showarrow=False,
                                       font=dict(size=6.5, color="#e5e7eb"))
                elif c.kind == "fuse":
                    # ── ABB E 91/32 cylindrical fuse holder (1-pole, 18×85) ──
                    cw, ch = x1 - x0, c.h
                    cx = (x0 + x1) / 2
                    # pull-out carrier (darker centre strip)
                    fig.add_shape(type="rect", x0=x0 + cw * 0.22, y0=y0 + ch * 0.08,
                                  x1=x1 - cw * 0.22, y1=y1 - ch * 0.18,
                                  line=dict(color="#64748b", width=0.6), fillcolor="#94a3b8")
                    # blown-fuse / status indicator window (red) near top
                    iy = y1 - ch * 0.12
                    fig.add_shape(type="rect", x0=cx - cw * 0.16, y0=iy - ch * 0.035,
                                  x1=cx + cw * 0.16, y1=iy + ch * 0.035,
                                  line=dict(width=0), fillcolor=c.accent)
                    # screw terminals top & bottom
                    for ty in (y0 + ch * 0.04, y1 - ch * 0.04):
                        fig.add_shape(type="circle", x0=cx - 1.6, y0=ty - 1.6,
                                      x1=cx + 1.6, y1=ty + 1.6,
                                      line=dict(width=0), fillcolor="#c9b568")
                    fig.add_annotation(x=cx, y=(y0 + y1) / 2, text="FU",
                                       showarrow=False, textangle=-90,
                                       font=dict(size=7, color="#1f2937"))
                elif c.kind == "wop4":
                    # ── WIP W-OP4 phase protector + volt meter (60×79.5) ──
                    cw, ch = x1 - x0, c.h
                    cx = (x0 + x1) / 2
                    # brand strip top
                    fig.add_shape(type="rect", x0=x0, y0=y1 - ch * 0.13, x1=x1, y1=y1,
                                  line=dict(width=0), fillcolor="#5e1010")
                    fig.add_annotation(x=cx, y=y1 - ch * 0.065, text="W-OP4",
                                       showarrow=False,
                                       font=dict(size=7, color="#fca5a5"))
                    # digital volt-meter display (dark window, red digits)
                    dw, dh = cw * 0.56, ch * 0.24
                    dx0, dx1 = cx - dw / 2, cx + dw / 2
                    dy1 = y1 - ch * 0.20
                    dy0 = dy1 - dh
                    fig.add_shape(type="rect", x0=dx0, y0=dy0, x1=dx1, y1=dy1,
                                  line=dict(color="#0a0a0a", width=1), fillcolor="#0a0a0a")
                    fig.add_annotation(x=cx, y=(dy0 + dy1) / 2, text="<b>380</b>",
                                       showarrow=False,
                                       font=dict(size=10, color=c.accent, family="monospace"))
                    # status LEDs (green normal + red fault)
                    for lx, lc in ((cx - dw * 0.34, "#22c55e"), (cx + dw * 0.34, "#ef4444")):
                        fig.add_shape(type="circle", x0=lx - 2.0, y0=dy0 - ch * 0.085 - 2.0,
                                      x1=lx + 2.0, y1=dy0 - ch * 0.085 + 2.0,
                                      line=dict(width=0), fillcolor=lc)
                    # 3 buttons (▼ ▲ SET)
                    by = y0 + ch * 0.12
                    for bx, lbl in ((cx - cw * 0.27, "▼"), (cx, "▲"), (cx + cw * 0.27, "S")):
                        fig.add_shape(type="rect", x0=bx - cw * 0.10, y0=by - ch * 0.055,
                                      x1=bx + cw * 0.10, y1=by + ch * 0.055,
                                      line=dict(color="#7a2a2a", width=0.6), fillcolor="#b91c1c")
                        fig.add_annotation(x=bx, y=by, text=lbl, showarrow=False,
                                           font=dict(size=6, color="#fff"))
                elif c.kind == "plc":
                    # ── Siemens SIMATIC S7-1200 CPU / signal module ──
                    cw, ch = x1 - x0, c.h
                    cx = (x0 + x1) / 2
                    band = ch * 0.14   # removable terminal block height (top & bottom)
                    # top & bottom dark terminal blocks with brass screws
                    for by0, by1 in ((y1 - band, y1), (y0, y0 + band)):
                        fig.add_shape(type="rect", x0=x0, y0=by0, x1=x1, y1=by1,
                                      line=dict(color="#2a2d31", width=0.6),
                                      fillcolor=S71200_TERM)
                        n_term = max(5, int(cw / 8))
                        for k in range(n_term):
                            tx = x0 + cw * (k + 0.5) / n_term
                            ty = (by0 + by1) / 2
                            fig.add_shape(type="rect", x0=tx - 1.5, y0=ty - 1.5,
                                          x1=tx + 1.5, y1=ty + 1.5,
                                          line=dict(color="#7a6a30", width=0.4),
                                          fillcolor="#c9b568")
                    # centre hinged door (lighter panel)
                    dpad = cw * 0.10
                    door_y0, door_y1 = y0 + band + ch * 0.05, y1 - band - ch * 0.05
                    fig.add_shape(type="rect", x0=x0 + dpad, y0=door_y0,
                                  x1=x1 - dpad, y1=door_y1,
                                  line=dict(color="#6b7178", width=0.8), fillcolor=S71200_DOOR)
                    # SIEMENS wordmark on the door (top)
                    if cw >= 60:
                        fig.add_annotation(x=cx, y=door_y1 - ch * 0.06, text="SIEMENS",
                                           showarrow=False,
                                           font=dict(size=min(8, cw * 0.075), color="#2b2f34"))
                    # status LEDs (RUN green / ERROR red / MAINT amber) upper-left of door
                    ly = door_y1 - ch * 0.16
                    for k, lc in enumerate(("#22c55e", "#ef4444", "#f59e0b")):
                        lx = x0 + dpad + cw * 0.10 + k * cw * 0.11
                        fig.add_shape(type="circle", x0=lx - 1.6, y0=ly - 1.6,
                                      x1=lx + 1.6, y1=ly + 1.6,
                                      line=dict(width=0), fillcolor=lc)
                    # model label centred on the door
                    fig.add_annotation(x=cx, y=(door_y0 + door_y1) / 2 + ch * 0.02,
                                       text=c.label, showarrow=False,
                                       font=dict(size=8.5, color="#f4f6f8"))
                    if c.sublabel and cw >= 70:
                        fig.add_annotation(x=cx, y=door_y0 + ch * 0.06, text=c.sublabel,
                                           showarrow=False,
                                           font=dict(size=5.5, color="#d7dbe0"))
                    # PROFINET RJ-45 port(s) at the lower-left (CPU only)
                    if c.ports > 0:
                        pw = min(cw * 0.24, 11)
                        ph = ch * 0.08
                        for p in range(c.ports):
                            px0 = x0 + dpad + p * (pw + 2)
                            py0 = door_y0 + ch * 0.015
                            fig.add_shape(type="rect", x0=px0, y0=py0,
                                          x1=px0 + pw, y1=py0 + ph,
                                          line=dict(color="#0e1216", width=0.6),
                                          fillcolor="#1f2937")
                            # green link LED on the port
                            fig.add_shape(type="circle",
                                          x0=px0 + pw - 3, y0=py0 + ph - 2.4,
                                          x1=px0 + pw - 1, y1=py0 + ph - 0.4,
                                          line=dict(width=0), fillcolor="#22c55e")
                else:
                    fig.add_annotation(x=(x0 + x1) / 2, y=(y0 + y1) / 2, text=c.label,
                                       showarrow=False,
                                       font=dict(size=9, color=c.text_color))
                # collect hover point (one combined trace added after the loop)
                hover_x.append((x0 + x1) / 2)
                hover_y.append((y0 + y1) / 2)
                hover_text.append(c.hover)
                x = x1
            y += row_h + CLEAR          # devices + clearance above lower wireduct
            draw_hduct(y)               # wireduct under the row
            y += DUCT_H

    # Single invisible scatter trace carries every device's hover (much lighter
    # than one trace per device → faster browser render).
    if hover_x:
        fig.add_trace(go.Scatter(
            x=hover_x, y=hover_y, mode="markers",
            marker=dict(size=18, opacity=0),
            hovertext=hover_text, hovertemplate="%{hovertext}<extra></extra>",
            showlegend=False,
        ))

    fig.update_xaxes(visible=False, range=[-50, panel_w + 25])
    fig.update_yaxes(visible=False, range=[-50, panel_h + 25],
                     scaleanchor="x", scaleratio=1)
    fig.update_layout(
        height=min(950, int(panel_h * 0.48) + 150),
        margin=dict(l=10, r=10, t=40, b=10),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        title=dict(text=f"MCC Panel GA · {panel_w} × {panel_h} mm (front view)",
                   font=dict(size=14, color=t["title"])),
        hoverlabel=dict(bgcolor=t["enc_fill"], bordercolor=t["enc_line"]),
    )
    return fig, (panel_w, panel_h)
