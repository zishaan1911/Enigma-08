"""
Generate macro-photographic component & PCB textures for ENIGMA-08:
  - fc_pcb_top_uhd.png, fc_pcb_bump.png, fc_pcb_roughness.png (3072 x 1152)
  - teensy41_top.png (1024 x 320)
  - lora_shield_label.png (512 x 512)
  - gps_patch_top.png (512 x 512)
  - lipo_label.png (512 x 256)
  - esd_mat.png (1024 x 1024)
"""

import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

TEX_DIR = r"c:\Users\Zishaan\Documents\Enigma-08\textures"
LOGO_WHITE = r"C:\Users\Zishaan\Documents\seventh-axis\next\design\logos\final\png\mark-white-2048.png"
os.makedirs(TEX_DIR, exist_ok=True)


def load_font(size, mono=True, bold=True):
    candidates = (
        [r"C:\Windows\Fonts\consolab.ttf", r"C:\Windows\Fonts\consola.ttf"]
        if (mono and bold)
        else [r"C:\Windows\Fonts\consola.ttf", r"C:\Windows\Fonts\lucon.ttf"]
        if mono
        else [r"C:\Windows\Fonts\bahnschrift.ttf", r"C:\Windows\Fonts\arialbd.ttf"]
    )
    for p in candidates:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def make_fc_pcb_uhd():
    W, H = 3072, 1152
    rng = np.random.default_rng(404)
    # Matte black/deep emerald FR4 soldermask with subtle fiberglass weave noise
    weave = rng.normal(0, 1.5, (H, W, 1)).astype(np.float32)
    base = np.full((H, W, 3), [12, 22, 17], dtype=np.float32) + weave
    albedo = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB")
    bump = Image.new("L", (W, H), 100)
    rough = Image.new("L", (W, H), 135)

    da = ImageDraw.Draw(albedo)
    db = ImageDraw.Draw(bump)
    dr = ImageDraw.Draw(rough)

    gold = (218, 178, 56)
    trace_col = (24, 52, 36)
    silk = (238, 242, 246)
    orange = (232, 93, 34)

    f_title = load_font(48, mono=False, bold=True)
    f_lbl = load_font(28, mono=True, bold=True)
    f_pin = load_font(18, mono=True, bold=False)

    # Board border & 4 corner M3 mounting holes
    da.rectangle([16, 16, W - 16, H - 16], outline=(38, 66, 50), width=6)
    for hx, hy in [(86, 86), (W - 86, 86), (86, H - 86), (W - 86, H - 86)]:
        da.ellipse((hx - 42, hy - 42, hx + 42, hy + 42), fill=gold, outline=silk, width=3)
        da.ellipse((hx - 21, hy - 21, hx + 21, hy + 21), fill=(6, 8, 10))
        db.ellipse((hx - 42, hy - 42, hx + 42, hy + 42), fill=175)
        dr.ellipse((hx - 42, hy - 42, hx + 42, hy + 42), fill=38)

    # Dense 45-deg chamfered copper traces with physical bump relief
    for i, y in enumerate(range(160, H - 140, 24)):
        x_jog = 940 + (i % 5) * 30
        x_jog2 = 2120 + (i % 4) * 35
        pts = [(220, y), (x_jog, y), (x_jog + 32, y + 24), (x_jog2, y + 24), (x_jog2 + 32, y), (2860, y)]
        da.line(pts, fill=trace_col, width=6)
        db.line(pts, fill=185, width=6)
        dr.line(pts, fill=105, width=6)

    # Gold via stitching along perimeter & ground planes
    for vx in range(180, W - 180, 68):
        for vy in (44, H - 44):
            da.ellipse((vx - 9, vy - 9, vx + 9, vy + 9), fill=gold)
            da.ellipse((vx - 3, vy - 3, vx + 3, vy + 3), fill=(8, 10, 12))
            db.ellipse((vx - 9, vy - 9, vx + 9, vy + 9), fill=165)
            dr.ellipse((vx - 9, vy - 9, vx + 9, vy + 9), fill=35)

    # Teensy 4.1 footprint & 2x24 gold pads
    da.rectangle([330, 315, 1578, 750], outline=silk, width=4)
    da.text((345, 270), "U1: PJRC TEENSY 4.1 (ARM CORTEX-M7)", font=f_lbl, fill=silk)
    for i in range(24):
        px = 375 + i * 49.5
        for py in (345, 720):
            da.ellipse((px - 13, py - 13, px + 13, py + 13), fill=gold)
            db.ellipse((px - 13, py - 13, px + 13, py + 13), fill=180)
            dr.ellipse((px - 13, py - 13, px + 13, py + 13), fill=32)

    # Subtle glossy rosin flux residue smudges around hand-soldered header & pyro pads
    for fx, fy, rx, ry in [(950, 345, 580, 42), (950, 720, 580, 42), (2720, 880, 240, 120), (420, 860, 180, 85)]:
        dr.ellipse((fx - rx, fy - ry, fx + rx, fy + ry), fill=58)

    # Sensor & RF footprints
    da.rectangle([1665, 360, 1815, 510], outline=silk, width=3)
    da.text((1660, 330), "U2: BMI088", font=f_pin, fill=silk)
    da.rectangle([1665, 600, 1815, 750], outline=silk, width=3)
    da.text((1660, 570), "U3: MS5611", font=f_pin, fill=silk)

    da.rectangle([1905, 255, 2415, 765], outline=silk, width=4)
    da.text((1915, 215), "U4: MAX-M10S GNSS", font=f_lbl, fill=silk)

    da.rectangle([2475, 210, 2940, 690], outline=silk, width=4)
    da.text((2480, 170), "U5: SX1262 915MHz", font=f_lbl, fill=silk)

    # Pyro terminals
    da.rectangle([2520, 780, 2730, 990], outline=silk, width=4)
    da.text((2520, 1002), "J1: DROGUE", font=f_pin, fill=orange)
    da.rectangle([2760, 780, 2970, 990], outline=silk, width=4)
    da.text((2760, 1002), "J2: MAIN", font=f_pin, fill=orange)

    # Dense SMD designators & Test Points
    for i in range(1, 15):
        da.text((1640 + (i % 5) * 90, 790 + (i // 5) * 36), f"R{i}", font=f_pin, fill=silk)
        da.text((1960 + (i % 5) * 98, 820 + (i // 5) * 36), f"C{i}", font=f_pin, fill=silk)
    for idx, tpx in enumerate([210, 1740, 2430, 2880]):
        da.ellipse((tpx - 14, 1020 - 14, tpx + 14, 1020 + 14), fill=gold)
        dr.ellipse((tpx - 14, 1020 - 14, tpx + 14, 1020 + 14), fill=30)
        da.text((tpx + 18, 1012), f"TP{idx+1}", font=f_pin, fill=silk)

    # Seventh Axis 7-bar logo & PCB title
    albedo_rgba = albedo.convert("RGBA")
    if os.path.exists(LOGO_WHITE):
        mk = Image.open(LOGO_WHITE).convert("RGBA").resize((92, 92), Image.LANCZOS)
        albedo_rgba.alpha_composite(mk, (195, 92))
    da2 = ImageDraw.Draw(albedo_rgba)
    da2.text((310, 110), "SEVENTH AXIS  //  ENIGMA-08 FC REV 1.2", font=f_title, fill=silk)
    da2.text((310, 960), "2S LIPO 7.4V  |  5V 1A BUCK  |  DUAL PYRO 160A MOSFET", font=f_lbl, fill=gold)

    albedo_rgba.convert("RGB").save(os.path.join(TEX_DIR, "fc_pcb_top_uhd.png"))
    bump.save(os.path.join(TEX_DIR, "fc_pcb_bump.png"))
    rough.save(os.path.join(TEX_DIR, "fc_pcb_roughness.png"))
    print("Saved UHD FC PCB textures")


def make_teensy41_top():
    W, H = 1024, 320
    img = Image.new("RGB", (W, H), (8, 62, 24))
    d = ImageDraw.Draw(img)
    gold = (218, 178, 56)
    silk = (238, 242, 246)
    f_lg = load_font(22, mono=False, bold=True)
    f_sm = load_font(12, mono=True, bold=True)

    # Copper traces
    for y in range(60, H - 60, 14):
        d.line([(60, y), (960, y)], fill=(14, 82, 34), width=3)

    # 24 gold edge pads top & bottom
    for i in range(24):
        px = 52 + i * 39.5
        for py in (22, H - 22):
            d.ellipse((px - 10, py - 10, px + 10, py + 10), fill=gold)
            d.ellipse((px - 5, py - 5, px + 5, py + 5), fill=(40, 35, 25))
    d.text((380, 145), "Teensy 4.1", font=f_lg, fill=silk)
    d.text((380, 178), "PJRC.COM  //  i.MX RT1062", font=f_sm, fill=silk)
    img.save(os.path.join(TEX_DIR, "teensy41_top.png"))
    print("Saved teensy41_top.png")


def make_lora_shield():
    W, H = 512, 512
    rng = np.random.default_rng(915)
    # Brushed nickel-silver RF shield can
    streak = rng.normal(194, 5.0, (H, 32)).astype(np.float32)
    streak = np.repeat(streak, W // 32, axis=1)
    grain = rng.normal(0, 2.5, (H, W)).astype(np.float32)
    arr = np.clip(streak + grain, 165, 225).astype(np.uint8)
    img = Image.fromarray(np.stack([arr, arr, arr + 2], axis=-1), "RGB")
    d = ImageDraw.Draw(img)
    ink = (42, 46, 52)
    f1 = load_font(34, mono=False, bold=True)
    f2 = load_font(24, mono=True, bold=True)
    f3 = load_font(20, mono=True, bold=False)

    d.rectangle([18, 18, W - 18, H - 18], outline=(140, 145, 152), width=4)
    d.text((W // 2, 150), "EBYTE", font=f1, fill=ink, anchor="mm")
    d.text((W // 2, 210), "E22-900M30S", font=f2, fill=ink, anchor="mm")
    d.text((W // 2, 265), "SX1262  915MHz", font=f3, fill=ink, anchor="mm")
    d.text((W // 2, 315), "30dBm  LoRa", font=f3, fill=ink, anchor="mm")
    img.save(os.path.join(TEX_DIR, "lora_shield_label.png"))
    print("Saved lora_shield_label.png")


def make_gps_patch():
    W, H = 512, 512
    rng = np.random.default_rng(1575)
    # Warm ivory ceramic patch with micro-porosity
    base = np.full((H, W, 3), [214, 198, 164], dtype=np.float32)
    speck = rng.normal(0, 4.5, (H, W, 1)).astype(np.float32)
    img = Image.fromarray(np.clip(base + speck, 175, 238).astype(np.uint8), "RGB")
    d = ImageDraw.Draw(img)
    f = load_font(20, mono=True, bold=False)
    d.text((W // 2, 110), "M10Q-5883", font=f, fill=(135, 122, 98), anchor="mm")
    d.text((W // 2, 405), "1575R-A", font=f, fill=(135, 122, 98), anchor="mm")
    img.save(os.path.join(TEX_DIR, "gps_patch_top.png"))
    print("Saved gps_patch_top.png")


def make_lipo_label():
    W, H = 512, 256
    img = Image.new("RGB", (W, H), (16, 18, 22))
    d = ImageDraw.Draw(img)
    f1 = load_font(28, mono=False, bold=True)
    f2 = load_font(20, mono=True, bold=True)
    f3 = load_font(15, mono=True, bold=False)
    d.rectangle([14, 14, W - 14, H - 14], outline=(232, 93, 34), width=3)
    d.text((W // 2, 65), "SEVENTH AXIS POWER", font=f1, fill=(242, 244, 248), anchor="mm")
    d.text((W // 2, 125), "7.4V  2S  850mAh  45C", font=f2, fill=(232, 93, 34), anchor="mm")
    d.text((W // 2, 175), "6.29Wh  HIGH DISCHARGE LIPO", font=f3, fill=(180, 186, 196), anchor="mm")
    img.save(os.path.join(TEX_DIR, "lipo_label.png"))
    print("Saved lipo_label.png")


def make_esd_mat():
    W, H = 1024, 1024
    rng = np.random.default_rng(100)
    # Dark charcoal ESD workbench mat with micro-pebble grain & 10mm alignment grid
    pebble = rng.normal(24, 3.0, (H, W)).astype(np.float32)
    arr = np.stack([pebble, pebble + 1.5, pebble + 3.5], axis=-1)
    img = Image.fromarray(np.clip(arr, 14, 38).astype(np.uint8), "RGB")
    d = ImageDraw.Draw(img)
    for g in range(0, W, 64):
        d.line([(g, 0), (g, H)], fill=(38, 44, 52), width=1)
        d.line([(0, g), (W, g)], fill=(38, 44, 52), width=1)
    img.save(os.path.join(TEX_DIR, "esd_mat.png"))
    print("Saved esd_mat.png")


if __name__ == "__main__":
    make_fc_pcb_uhd()
    make_teensy41_top()
    make_lora_shield()
    make_gps_patch()
    make_lipo_label()
    make_esd_mat()
