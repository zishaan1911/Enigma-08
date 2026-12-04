# ENIGMA-08

**Seventh Axis Aerospace Systems** — `75 mm` OD, `1000 mm` LOA high-power dual-deploy sounding rocket CAD assembly, printable/CNC STL components, 1:1 avionics stack, and engineering documentation.

---

## Vehicle Overview

- **Length / Diameter:** `1000.0 mm` LOA × `75.0 mm` OD (`13.33 : 1` fineness ratio)
- **Propulsion:** AeroTech RMS-38/360 (`38 mm` reloadable motor system, H128W / I218R class) with CNC 6061-T6 retainer and graphite nozzle
- **Airframe & Recovery:** Von Kármán fiberglass nosecone with 6061-T6 aluminum tip, matte-white CF upper airframe (main chute bay), CNC aluminum switch band (`4×` static ports + screw arming switch), slotted CF avionics coupler, and 3K 2×2 twill carbon booster with `3×` clipped-delta fins
- **Avionics (1:1 Hardware Stack):** PJRC Teensy 4.1 (`i.MX RT1062` @ `600 MHz`), Bosch BMI088 6-DOF IMU, TE MS5611 barometer, Matek M10Q-5883 GNSS, Ebyte E22-900M30S (`SX1262` `915 MHz` LoRa), dual `IRLR7843` pyro MOSFETs (`Drogue` + `Main`), Pololu `D24V10F5` `5V` buck, `2S 7.4V 850mAh` LiPo, and TowerPro `MG90S` nosecone payload release servo

Full station map, Barrowman CP/CG stability calculations, mass budget, BOM, and Teensy 4.1 pinout are documented in [`docs/ENIGMA-08_SPEC_AND_BOM.md`](docs/ENIGMA-08_SPEC_AND_BOM.md).

---

## Repository Structure

```text
Enigma-08/
├── docs/
│   └── ENIGMA-08_SPEC_AND_BOM.md        # Full specification, BOM, mass & stability analysis
├── cad/
│   ├── ENIGMA-08.blend                  # Master 3D CAD assembly (Blender 2.93)
│   └── stl/                             # Exported CNC / 3D-printable STL part files
├── textures/                            # Airframe livery, 3K twill carbon, & 1:1 PCB silkscreens
└── scripts/
    ├── generate_textures.py             # Generates airframe livery & carbon PBR maps
    ├── generate_electronics_textures.py # Generates FC PCB, Teensy, GNSS, LoRa, & LiPo textures
    └── build_enigma08.py                # Parametric Blender CAD assembly & STL exporter
```

---

## Manufacturable STL Parts (`cad/stl/`)

| File | Part | Material / Process |
| :--- | :--- | :--- |
| `nosecone_von_karman.stl` | Von Kármán nosecone shell + shoulder | Filament-wound fiberglass / composite |
| `nosecone_tip_alu.stl` | Machined nosecone tip (`2.0 mm` tip R) | CNC 6061-T6 aluminum |
| `switch_band_75mm.stl` | Switch band (`4×` static ports, arming port) | CNC 6061-T6 aluminum |
| `fin_clipped_delta.stl` | Through-the-wall clipped-delta fin (`×3`) | `2.5 mm` CNC carbon fiber |
| `centering_ring_72_38.stl` | `72 mm` → `38 mm` centering ring (`×3`) | `3.0 mm` G10 / 6061-T6 |
| `motor_retainer_38mm.stl` | `38 mm` knurled motor retainer collar | CNC 6061-T6 aluminum |
| `avionics_bulkhead_fwd.stl` | Forward avionics bay bulkhead | CNC G10 / 6061-T6 |
| `avionics_bulkhead_aft.stl` | Aft avionics bay bulkhead | CNC G10 / 6061-T6 |
| `avionics_sled_1to1.stl` | `160 × 62 × 2 mm` avionics sled | CNC G10 / FR4 |
| `payload_sled_mg90s.stl` | Nosecone payload sled for MG90S servo | CNC G10 / FR4 |

---

## Rebuilding CAD & Textures

Requires **Python 3** (`numpy`, `Pillow`) and **Blender 2.93+**:

```powershell
# 1. Regenerate airframe livery, carbon twill, and electronics PCB/label textures
python scripts/generate_textures.py
python scripts/generate_electronics_textures.py

# 2. Rebuild cad/ENIGMA-08.blend and export all STL files
blender --background --python scripts/build_enigma08.py
```
