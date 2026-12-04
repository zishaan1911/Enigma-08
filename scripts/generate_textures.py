"""
Generate 4K aerospace livery, switch band markings, 1:1 FC PCB silkscreen,
and tileable 3K 2x2 twill carbon fiber textures for ENIGMA-08.

Seventh Axis mark-ink.svg exact geometry (viewBox 0 0 64 64, even-odd):
  Polygon ("7"): (11.1,8), (52.9,8), (22.2,56), (16.0,56), (43.1,13.7), (11.1,13.7)
  Circle (XOR):  center (32.1, 34.2), radius 14.4
"""

import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = r"c:\Users\Zishaan\Documents\Enigma-08\textures"
os.makedirs(OUT_DIR, exist_ok=True)


def load_font(size, bold=True):
    candidates = (
        [
            r"C:\Windows\Fonts\bahnschrift.ttf",
            r"C:\Windows\Fonts\arialbd.ttf",
            r"C:\Windows\Fonts\consolab.ttf",
        ]
        if bold
        else [
            r"C:\Windows\Fonts\consola.ttf",
            r"C:\Windows\Fonts\arial.ttf",
        ]
    )
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return ImageFont.load_default()


def render_seventh_axis_mark(size_px: int, color=(11, 13, 18, 255)) -> Image.Image:
    """Load the new 7-bar Seventh Axis logo (mark-black-2048 / mark-white-2048)."""
    is_light = (color[0] + color[1] + color[2]) > 384
    logo_name = "mark-white-2048.png" if is_light else "mark-black-2048.png"
    logo_path = os.path.join(
        r"C:\Users\Zishaan\Documents\seventh-axis\next\design\logos\final\png",
        logo_name,
    )
    img = Image.open(logo_path).convert("RGBA")
    return img.resize((size_px, size_px), Image.LANCZOS)


def draw_panel_band(canvas: Image.Image, y_center: int, band_h: int, rotate_180: bool = False):
    """Draw one side's livery (4096 x band_h) and paste centered at y_center."""
    W = canvas.width
    panel = Image.new("RGBA", (W, band_h), (0, 0, 0, 0))
    d = ImageDraw.Draw(panel)

    ink = (11, 13, 18, 255)
    slate = (68, 76, 88, 255)
    orange = (232, 93, 34, 255)
    subtle_line = (185, 192, 200, 255)

    # Subtle aerospace panel seam lines
    d.line([(int(W * 0.04), 18), (int(W * 0.04), band_h - 18)], fill=subtle_line, width=3)
    d.line([(int(W * 0.90), 18), (int(W * 0.90), band_h - 18)], fill=subtle_line, width=3)

    # Seventh Axis mark (left-forward of center, scaled for 2632x2000 physical 1.316:1 cylinder)
    mark_size = int(band_h * 0.44)
    mark = render_seventh_axis_mark(mark_size, color=ink)
    mx = int(W * 0.14)
    my = (band_h - mark_size) // 2 - int(band_h * 0.02)
    panel.alpha_composite(mark, (mx, my))

    # Wordmark: SEVENTH AXIS
    f_brand = load_font(int(band_h * 0.155), bold=True)
    f_sub = load_font(int(band_h * 0.068), bold=True)
    f_micro = load_font(int(band_h * 0.044), bold=False)

    tx = mx + mark_size + int(W * 0.018)
    ty = int(band_h * 0.30)
    d.text((tx, ty), "SEVENTH AXIS", font=f_brand, fill=ink)
    d.text((tx + 2, ty + int(band_h * 0.21)), "AEROSPACE SYSTEMS  //  ENIGMA-08", font=f_sub, fill=slate)

    # Orange accent bar under brand block
    d.rectangle([tx, ty + int(band_h * 0.175), tx + int(W * 0.31), ty + int(band_h * 0.188)], fill=orange)

    # Right-side vehicle designation & technical stencils
    rx = int(W * 0.67)
    d.text((rx, int(band_h * 0.28)), "ENIGMA-08", font=load_font(int(band_h * 0.155), bold=True), fill=ink)
    d.text((rx, int(band_h * 0.48)), "1000MM  //  OD 75MM  //  DUAL-DEPLOY", font=f_micro, fill=slate)
    d.text((rx, int(band_h * 0.56)), "MAIN CHUTE BAY  •  SHEAR PIN x3", font=f_micro, fill=orange)

    # CG / Station fiduciary crosshair near aft end
    cx, cy = int(W * 0.08), int(band_h * 0.50)
    r = int(band_h * 0.065)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=ink, width=4)
    d.pieslice((cx - r, cy - r, cx + r, cy + r), 0, 90, fill=ink)
    d.pieslice((cx - r, cy - r, cx + r, cy + r), 180, 270, fill=ink)

    if rotate_180:
        panel = panel.rotate(180)

    canvas.alpha_composite(panel, (0, y_center - band_h // 2))


def make_airframe_upper_livery():
    W, H = 2632, 2000
    # Slightly off-white aerospace ceramic paint (#E2E5E8) with subtle grain/weathering
    rng = np.random.default_rng(7)
    base = np.full((H, W, 3), [226, 229, 232], dtype=np.float32)
    grain = rng.normal(0, 2.2, (H, W, 1)).astype(np.float32)
    # Subtle handling grime near aft joint (left edge u < 0.10) & shear pin band (u ~ 0.94)
    x_norm = np.linspace(0.0, 1.0, W, dtype=np.float32)[None, :, None]
    aft_grime = np.exp(-x_norm / 0.05) * 14.0
    fwd_grime = np.exp(-((x_norm - 0.94) ** 2) / 0.0008) * 10.0
    arr = np.clip(base + grain - aft_grime - fwd_grime, 195, 240).astype(np.uint8)
    img = Image.fromarray(arr, "RGB").convert("RGBA")
    d = ImageDraw.Draw(img)

    # Fine micro-scratches & panel wear
    for _ in range(90):
        sx = int(rng.integers(0, W - 80))
        sy = int(rng.integers(0, H))
        sl = int(rng.integers(15, 75))
        d.line([(sx, sy), (sx + sl, sy + int(rng.integers(-3, 4)))], fill=(190, 194, 198, 110), width=1)

    # Optical roll-tracking checkerboard stripe near forward end (u = 0.92 .. 0.96)
    x0, x1 = int(W * 0.92), int(W * 0.96)
    rows = 8
    rh = H // rows
    for r in range(rows):
        y0 = r * rh
        y1 = (r + 1) * rh if r < rows - 1 else H
        c1 = (15, 18, 24, 255) if r % 2 == 0 else (233, 236, 239, 255)
        c2 = (233, 236, 239, 255) if r % 2 == 0 else (15, 18, 24, 255)
        xm = (x0 + x1) // 2
        d.rectangle([x0, y0, xm, y1], fill=c1)
        d.rectangle([xm, y0, x1, y1], fill=c2)

    # Thin international orange trim band at aft edge (u = 0.015 .. 0.028)
    d.rectangle([int(W * 0.015), 0, int(W * 0.028), H], fill=(232, 93, 34, 255))

    # UV mapping: v=0.5 is -Y (front camera side), v=0.0/1.0 is +Y (back side).
    # In Pillow y = (1 - v) * H:
    #   -Y side is centered at y = H * 0.50 (upright!)
    #   +Y side is centered at y = 0 / H (split wrap) -> put rotated 180 deg at y = 0 and H, or at v=0.0
    draw_panel_band(img, y_center=H // 2, band_h=int(H * 0.42), rotate_180=False)

    # For +Y side (v near 0 and 1), render once and paste top/bottom halves wrapped
    back_panel = Image.new("RGBA", (W, int(H * 0.42)), (0, 0, 0, 0))
    draw_panel_band(back_panel, y_center=back_panel.height // 2, band_h=back_panel.height, rotate_180=True)
    half = back_panel.height // 2
    img.alpha_composite(back_panel.crop((0, half, W, back_panel.height)), (0, 0))
    img.alpha_composite(back_panel.crop((0, 0, W, half)), (0, H - half))

    out = os.path.join(OUT_DIR, "airframe_upper_livery.png")
    img.convert("RGB").save(out, quality=95)
    print("Saved:", out)


def make_switch_band_livery():
    W, H = 2048, 512
    # Brushed clear-anodized 6061-T6 aluminum base
    rng = np.random.default_rng(42)
    streak = rng.normal(202, 4.5, (H, 64)).astype(np.float32)
    streak = np.repeat(streak, W // 64, axis=1)
    # Add fine vertical brush grain
    grain = rng.normal(0, 2.5, (H, W)).astype(np.float32)
    base = np.clip(streak + grain, 180, 224).astype(np.uint8)
    rgb = np.stack([base, base + 2, base + 5], axis=-1)
    img = Image.fromarray(rgb, "RGB")
    d = ImageDraw.Draw(img)

    ink = (22, 26, 32)
    orange = (232, 93, 34)
    f_big = load_font(34, bold=True)
    f_sm = load_font(22, bold=True)

    # Markings at -Y side (y ~ H/2)
    d.text((160, H // 2 - 42), "ENIGMA-08 // AV-BAY", font=f_big, fill=ink)
    d.text((160, H // 2 + 8), "STATIC PORT x4   •   ARM / SAFE", font=f_sm, fill=ink)
    d.rectangle([120, H // 2 - 42, 138, H // 2 + 34], fill=orange)

    # Repeat on +Y side
    d.text((1120, 48), "SEVENTH AXIS", font=f_big, fill=ink)
    d.text((1120, 92), "75MM CNC 6061-T6", font=f_sm, fill=ink)

    out = os.path.join(OUT_DIR, "switch_band_livery.png")
    img.save(out)
    print("Saved:", out)


def make_fc_pcb_textures():
    W, H = 2048, 768
    # Matte black / deep emerald aerospace ENIG solder mask
    albedo = Image.new("RGB", (W, H), (14, 24, 20))
    rough = Image.new("L", (W, H), 125)
    da = ImageDraw.Draw(albedo)
    dr = ImageDraw.Draw(rough)

    gold = (212, 175, 55)
    copper_trace = (24, 46, 34)
    silk = (236, 240, 244)
    f_title = load_font(34, bold=True)
    f_lbl = load_font(20, bold=True)
    f_pin = load_font(14, bold=False)

    # Board outline & mounting holes (4 corners)
    da.rectangle([12, 12, W - 12, H - 12], outline=(40, 65, 52), width=4)
    for hx, hy in [(58, 58), (W - 58, 58), (58, H - 58), (W - 58, H - 58)]:
        da.ellipse((hx - 28, hy - 28, hx + 28, hy + 28), fill=gold, outline=silk, width=2)
        da.ellipse((hx - 14, hy - 14, hx + 14, hy + 14), fill=(8, 10, 12))
        dr.ellipse((hx - 28, hy - 28, hx + 28, hy + 28), fill=45)

    # Copper routing traces across board
    for y in range(120, H - 100, 22):
        da.line([(160, y), (620, y), (680, y + 18), (1450, y + 18), (1510, y), (1880, y)], fill=copper_trace, width=4)
        dr.line([(160, y), (620, y), (680, y + 18), (1450, y + 18), (1510, y), (1880, y)], fill=95, width=4)

    # Gold via stitching along perimeter
    for vx in range(120, W - 120, 48):
        for vy in (32, H - 32):
            da.ellipse((vx - 6, vy - 6, vx + 6, vy + 6), fill=gold)
            dr.ellipse((vx - 6, vy - 6, vx + 6, vy + 6), fill=40)

    # Silkscreen component outlines (matched to 150 x 56 mm layout)
    # Teensy 4.1 footprint (left-center)
    da.rectangle([220, 210, 1052, 500], outline=silk, width=3)
    da.text((240, 174), "U1: PJRC TEENSY 4.1 (CORTEX-M7 600MHz)", font=f_lbl, fill=silk)
    # Dual 24-pin gold header pads
    for i in range(24):
        px = 250 + i * 33
        for py in (230, 480):
            da.ellipse((px - 8, py - 8, px + 8, py + 8), fill=gold)
            dr.ellipse((px - 8, py - 8, px + 8, py + 8), fill=38)

    # BMI088 & MS5611 footprints
    da.rectangle([1110, 240, 1210, 340], outline=silk, width=3)
    da.text((1105, 212), "U2: BMI088", font=f_pin, fill=silk)
    da.rectangle([1110, 400, 1210, 500], outline=silk, width=3)
    da.text((1105, 372), "U3: MS5611", font=f_pin, fill=silk)

    # Matek M10Q GPS
    da.rectangle([1270, 170, 1610, 510], outline=silk, width=3)
    da.text((1275, 138), "U4: MAX-M10S GNSS", font=f_lbl, fill=silk)

    # Ebyte SX1262 LoRa
    da.rectangle([1650, 140, 1960, 460], outline=silk, width=3)
    da.text((1655, 108), "U5: SX1262 915MHz", font=f_lbl, fill=silk)

    # Pyro terminals
    da.rectangle([1680, 520, 1820, 660], outline=silk, width=3)
    da.text((1680, 668), "J1: DROGUE", font=f_pin, fill=(232, 93, 34))
    da.rectangle([1840, 520, 1980, 660], outline=silk, width=3)
    da.text((1840, 668), "J2: MAIN", font=f_pin, fill=(232, 93, 34))

    # Additional dense silkscreen designators, test pads & secondary headers
    for i in range(1, 13):
        da.text((1090 + (i % 4) * 58, 520 + (i // 4) * 28), f"R{i}", font=f_pin, fill=silk)
        da.text((1300 + (i % 4) * 72, 540 + (i // 4) * 28), f"C{i}", font=f_pin, fill=silk)
    for tpx in (140, 1180, 1620, 1920):
        da.ellipse((tpx - 10, 680 - 10, tpx + 10, 680 + 10), fill=gold)
        dr.ellipse((tpx - 10, 680 - 10, tpx + 10, 680 + 10), fill=40)
    da.text((1080, 668), "J3: UART1  J4: SERVO  L1: 4.7uH", font=f_pin, fill=silk)

    # Seventh Axis mark & title on PCB silkscreen
    mark_white = render_seventh_axis_mark(64, color=(236, 240, 244, 255))
    albedo_rgba = albedo.convert("RGBA")
    albedo_rgba.alpha_composite(mark_white, (130, 62))
    da2 = ImageDraw.Draw(albedo_rgba)
    da2.text((210, 74), "SEVENTH AXIS  //  ENIGMA-08 FLIGHT COMPUTER REV 1.0", font=f_title, fill=silk)
    da2.text((210, 640), "2S LIPO 7.4V  |  5V BUCK  |  DUAL PYRO 160A MOSFET", font=f_lbl, fill=gold)

    out_a = os.path.join(OUT_DIR, "fc_pcb_top.png")
    out_r = os.path.join(OUT_DIR, "fc_pcb_roughness.png")
    albedo_rgba.convert("RGB").save(out_a)
    rough.save(out_r)
    print("Saved:", out_a, "and", out_r)


def make_carbon_twill_textures():
    S = 1024
    # 2x2 twill carbon weave: 16x16 repeats across 1024px (64px per cell)
    cell = 16
    y_idx, x_idx = np.mgrid[0:S, 0:S]
    u = (x_idx // cell) % 4
    v = (y_idx // cell) % 4
    # 2x2 twill pattern: warp over weft when (u - v) % 4 < 2
    warp = ((u - v) % 4) < 2

    # Fine fiber strand shading inside each tow
    fx = (x_idx % cell) / float(cell)
    fy = (y_idx % cell) / float(cell)
    warp_shade = 0.5 + 0.5 * np.sin(fx * np.pi)
    weft_shade = 0.5 + 0.5 * np.sin(fy * np.pi)

    val = np.where(warp, 20 + 28 * warp_shade, 12 + 18 * weft_shade).astype(np.uint8)
    albedo = np.stack([val, val + 1, val + 2], axis=-1)

    rough = np.where(warp, 75 + 25 * (1.0 - warp_shade), 105 + 25 * (1.0 - weft_shade)).astype(np.uint8)
    bump = np.where(warp, 150 + 80 * warp_shade, 90 + 60 * weft_shade).astype(np.uint8)

    Image.fromarray(albedo, "RGB").save(os.path.join(OUT_DIR, "carbon_twill_albedo.png"))
    Image.fromarray(rough, "L").save(os.path.join(OUT_DIR, "carbon_twill_roughness.png"))
    Image.fromarray(bump, "L").save(os.path.join(OUT_DIR, "carbon_twill_bump.png"))
    print("Saved carbon twill textures in", OUT_DIR)


if __name__ == "__main__":
    make_airframe_upper_livery()
    make_switch_band_livery()
    make_fc_pcb_textures()
    make_carbon_twill_textures()
