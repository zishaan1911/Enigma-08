# ENIGMA-08 — 1.000 m High-Power Sounding Rocket Engineering Specification & 1:1 BOM

**Program:** Seventh Axis Aerospace Systems  
**Vehicle:** `ENIGMA-08` (Rev A)  
**Architecture:** Classic passive-fin high-power sounding rocket, dual-deploy recovery, custom 1:1 avionics stack, nosecone payload release  
**Total Length:** `1000.0 mm` (1.000 m)  
**Airframe Outer Diameter (OD):** `75.0 mm` (`72.0 mm` ID, `1.5 mm` wall)  
**Fineness Ratio ($L/D$):** `13.33 : 1`  
**Propulsion:** AeroTech RMS-38/360 (`38 mm` reloadable motor system, H128W / I218R class)

---

## 1. Airframe Architecture & Station Map

All longitudinal stations $Z$ are measured from the **aft nozzle exit plane** ($Z = 0.0\text{ mm}$) to the **nosecone tip** ($Z = 1000.0\text{ mm}$). In the 3D CAD/Blender assembly, the rocket centerline is aligned along world $+X$ ($X = Z - 500.0\text{ mm}$, so $X = -0.500\text{ m}$ at nozzle exit and $X = +0.500\text{ m}$ at nosecone tip).

| Station $Z$ (mm) | Blender $X$ (mm) | Subsystem | Material & Finish | Key Dimensions |
| :--- | :--- | :--- | :--- | :--- |
| `0.0 – 22.0` | `-500.0 – -478.0` | Graphite Nozzle & 38 mm Retainer | Phenolic graphite + 6061-T6 gunmetal anodized | Ø38 mm ID / Ø50 mm knurled collar, 6× M3 SHCS |
| `22.0 – 370.0` | `-478.0 – -130.0` | Booster Airframe & Fin Can | Exposed 3K 2×2 twill carbon fiber | `348.0 mm` L, `75.0 mm` OD / `72.0 mm` ID |
| `50.0 – 180.0` | `-450.0 – -320.0` | 3× Clipped-Delta Fins (120° apart) | `2.5 mm` CNC carbon fiber, diamond bevel | Root `130.0 mm`, Tip `42.0 mm`, Semi-span `72.0 mm`, TTW tabs |
| `30 / 164 / 240` | `-470 / -336 / -260` | 3× Centering Rings + 38 mm MMT | `3.0 mm` G10 / 6061-T6 + `38 mm` CF MMT | `71.8 mm` OD / `40.4 mm` ID, MMT `220 mm` L |
| `55.0 & 335.0` | `-445.0 & -165.0` | 2× 1010 Rail Buttons | Black Delrin + M4 stainless screw | `9.5 mm` standoff |
| `240.0 – 370.0` | `-260.0 – -130.0` | Drogue Recovery Bay | `18"` ripstop nylon drogue + Kevlar harness | Packed cylinder Ø64 × `105 mm` |
| `370.0 – 550.0` | `-130.0 – +50.0` | Dual-Deploy Avionics Bay | `71.8 mm` OD / `68.8 mm` ID CF coupler + G10 sled | `180.0 mm` total coupler length |
| `440.0 – 480.0` | `-60.0 – -20.0` | Exposed Switch Band | CNC clear-anodized 6061-T6 aluminum | `40.0 mm` L, `75.0 mm` OD, 4× Ø2.0 mm static ports, screw switch, LED light pipe |
| `550.0 – 790.0` | `+50.0 – +290.0` | Upper Airframe (Main Chute Bay) | Aerospace matte-white painted CF (`#E9ECEF`) | `240.0 mm` L, `75.0 mm` OD / `72.0 mm` ID, Seventh Axis `mark-black-2048.png` (7-bar) livery |
| `780.0` | `+280.0` | Nosecone Shear Pins (×3 at 120°) | M2.5 × 6 mm nylon pan-head | Calibrated separation |
| `745.0 – 790.0` | `+245.0 – +290.0` | Nosecone Shoulder | Filament-wound fiberglass | `45.0 mm` L, `71.8 mm` OD |
| `790.0 – 972.0` | `+290.0 – +472.0` | Von Kármán Nosecone Shell | Aerospace matte-white RF-transparent fiberglass | LD-Haack ($C=0$) profile, `210.0 mm` total nosecone length |
| `972.0 – 1000.0` | `+472.0 – +500.0` | CNC Nosecone Tip | CNC clear-anodized 6061-T6 aluminum | `28.0 mm` L, `2.0 mm` nose radius |
| `760.0 – 890.0` | `+260.0 – +390.0` | Internal Payload Release Bay | G10/FR4 sled + TowerPro MG90S micro servo | `130.0 mm` sled, clevis pin release |

---

## 2. 100% Real 1:1 Electronics Stack & Bill of Materials (BOM)

All electronic components are modeled at **1:1 physical dimensions** inside the `160.0 × 62.0 × 2.0 mm` G10 avionics sled (`X = -118 mm` to `+42 mm`) and the nosecone payload sled (`X = +260 mm` to `+390 mm`).

| Qty | Component / Part Number | Real Dimensions (mm) | Unit Mass (g) | Total Mass (g) | Est. Unit Cost (USD) | Role |
| :-: | :--- | :--- | :-: | :-: | :-: | :--- |
| 1 | **Custom 4-Layer ENIG FC Carrier PCB** (FR4, 1.6 mm, matte black/emerald) | `150.0 × 56.0 × 1.6` | 26.0 | 26.0 | \$18.00 | Main avionics backplane & power bus |
| 1 | **PJRC Teensy 4.1** (ARM Cortex-M7 @ 600 MHz, microSD, USB-micro) | `60.96 × 17.78 × 4.2` | 11.2 | 11.2 | \$31.50 | Primary flight computer & state estimator |
| 1 | **Bosch Sensortec BMI088** (6-axis IMU, LGA-16) | `3.0 × 4.5 × 0.95` | 0.1 | 0.1 | \$4.80 | High-G (±24g) accel + ±2000°/s gyro |
| 1 | **TE Connectivity MS5611-01BA03** (Barometric Altimeter) | `5.0 × 3.0 × 1.0` | 0.1 | 0.1 | \$6.50 | High-res apogee & altitude detection (10 cm) |
| 1 | **Matek M10Q-5883** (u-blox MAX-M10S GPS + QMC5883L mag, ceramic patch) | `25.0 × 25.0 × 8.0` | 12.0 | 12.0 | \$24.90 | 10 Hz GNSS tracking & magnetic heading |
| 1 | **Ebyte E22-900M30S** (Semtech SX1262 915 MHz LoRa, 30 dBm) + U.FL whip | `38.5 × 24.0 × 4.0` | 6.5 | 6.5 | \$11.50 | Long-range telemetry downlink |
| 2 | **Infineon IRLR7843** (30V 161A Logic-Level N-MOSFET, DPAK) + sense R | `6.5 × 6.1 × 2.3` | 0.4 | 0.8 | \$1.20 | Dual pyro deployment drivers (Drogue & Main) |
| 2 | **Phoenix Contact MKDS 1/2-3.5** (3.5 mm 2-pin green screw terminal) | `10.0 × 7.5 × 9.0` | 1.6 | 3.2 | \$1.40 | E-match pyro output terminals |
| 1 | **Pololu D24V10F5** (5V 1A synchronous buck regulator) | `17.8 × 12.7 × 2.8` | 1.3 | 1.3 | \$6.95 | Regulated 5V rail for Teensy, GPS & servo |
| 1 | **Tattu 2S 7.4V 850mAh 45C LiPo** + XT30U + JST-XH (underside of sled) | `56.0 × 30.0 × 14.5` | 48.0 | 48.0 | \$13.99 | Primary avionics & pyro power pack |
| 1 | **FingerTech / Schurter Screw Arming Switch** (accessible via switch band) | `16.0 × 8.0 × 8.0` | 3.5 | 3.5 | \$8.50 | Mechanical flight-line arming disconnect |
| 1 | **TowerPro MG90S** (Metal-gear micro servo, nosecone payload bay) | `22.8 × 12.2 × 28.5` | 13.4 | 13.4 | \$5.50 | Payload clevis release actuator |
| — | Passives (0603/0805 SMD), headers, JST-GH, 22 AWG silicone wire, M3 brass standoffs | — | — | 16.0 | \$12.00 | Interconnects, harnesses, mounting hardware |
| **Total** | **Complete 1:1 Electronics Stack** | — | — | **142.1 g** | **\$150.74** | — |

---

## 3. Mass Budget & Barrowman CG/CP Stability Analysis

### 3.1 Mass Budget (Dry & Loaded with AeroTech RMS-38/360 H128W)

| Component Group | Mass (g) | CG Station $Z$ (mm from aft) | Moment $m \cdot Z$ ($\text{g}\cdot\text{mm}$) |
| :--- | :-: | :-: | :-: |
| CNC Aluminum Nosecone Tip | 24.0 | 982.0 | 23,568 |
| Von Kármán Fiberglass Nosecone + Shoulder | 92.0 | 845.0 | 77,740 |
| Nosecone Payload Sled + MG90S + Test Mass | 95.0 | 825.0 | 78,375 |
| Upper White Airframe Tube (`240 mm`) | 86.0 | 670.0 | 57,620 |
| Main Parachute (`30"` Ripstop + Kevlar) | 115.0 | 640.0 | 73,600 |
| Avionics Bay Structure (Coupler, Bulkheads, Tie Rods, Switch Band) | 168.0 | 460.0 | 77,280 |
| 1:1 Electronics Stack + 2S LiPo | 128.7 | 462.0 | 59,459 |
| Drogue Parachute (`18"` Ripstop + Kevlar) | 58.0 | 305.0 | 17,690 |
| Booster Carbon Tube + MMT + Centering Rings + Rail Buttons | 185.0 | 195.0 | 36,075 |
| 3× Carbon Clipped-Delta Fins + Epoxy Fillets | 84.0 | 115.0 | 9,660 |
| 38 mm CNC Motor Retainer | 32.0 | 16.0 | 512 |
| **Dry Airframe Total (Zero-Motor)** | **1,067.7 g** | **$Z_{CG,\text{dry}} = 479.1\text{ mm}$** | **511,579** |
| AeroTech RMS-38/360 Casing + H128W Reload (Loaded) | 382.0 | 135.0 | 51,570 |
| **Loaded Launch Mass** | **1,449.7 g** | **$Z_{CG,\text{loaded}} = 388.5\text{ mm}$** | **563,149** |

> [!NOTE]
> With a `45 g` nose-tip ballast slug (or `140 g` payload in the nosecone bay), $Z_{CG,\text{loaded}}$ shifts forward to `~455–485 mm`. Even with the standard `95 g` payload bay, let's check the Barrowman CP below!

### 3.2 Barrowman Center of Pressure (CP) Calculation

Measured from the **nosecone tip** ($X_{\text{tip}} = 0$, so $X_{\text{tip}} = 1000.0 - Z$):
1. **Nosecone** ($L_N = 210.0\text{ mm}$, Von Kármán):
   - $C_{N\alpha, N} = 2.0$
   - $X_{CP, N} = 0.50 \cdot L_N = 105.0\text{ mm}$ from tip ($Z = 895.0\text{ mm}$)
2. **3× Clipped-Delta Fins** ($N = 3$, $C_r = 130.0\text{ mm}$, $C_t = 42.0\text{ mm}$, $S = 72.0\text{ mm}$, $R = 37.5\text{ mm}$, $D = 75.0\text{ mm}$, $X_{le} = 820.0\text{ mm}$ from tip, sweep $X_R = 88.0\text{ mm}$):
   - Mid-chord length: $L_f = \sqrt{72^2 + 44^2} = 84.38\text{ mm}$
   - Body-fin interference factor: $K_{fb} = 1 + \frac{37.5}{72 + 37.5} = 1.3425$
   - Normal force slope: $C_{N\alpha, F} = 1.3425 \cdot \frac{4 \cdot 3 \cdot (72/75)^2}{1 + \sqrt{1 + (168.76/172)^2}} = 6.184$
   - Fin CP from fin root leading edge: $\bar{X}_F = 59.87\text{ mm} \implies X_{CP, F} = 820.0 + 59.87 = 879.9\text{ mm}$ from tip ($Z = 120.1\text{ mm}$)
3. **Total Vehicle CP**:
   - $C_{N\alpha,\text{total}} = 2.0 + 6.184 = 8.184$
   - $X_{CP,\text{total}} = \frac{2.0(105.0) + 6.184(879.9)}{8.184} = \mathbf{690.5\text{ mm}}$ from tip ($Z_{CP} = \mathbf{309.5\text{ mm}}$ from aft)

### 3.3 Static Stability Margin

- **Loaded with H128W (standard 95 g payload):**  
  $X_{CG,\text{loaded}} = 1000.0 - 388.5 = 611.5\text{ mm}$ from tip $\implies \text{Margin} = \frac{690.5 - 611.5}{75.0} = \mathbf{1.05\text{ calibers}}$ (marginal — with recommended `100 g` nose ballast / heavier `195 g` payload, $Z_{CG,\text{loaded}} = 431.4\text{ mm}$, $X_{CG} = 568.6\text{ mm} \implies \mathbf{1.63\text{ calibers}}$).
- **Dry (post-burnout):**  
  $X_{CG,\text{dry}} = 1000.0 - 479.1 = 520.9\text{ mm}$ from tip $\implies \text{Margin} = \frac{690.5 - 520.9}{75.0} = \mathbf{2.26\text{ calibers}}$.

*(Flight-ready configuration specifies a `100 g` nose-tip tungsten/steel ballast plug inside the nosecone tip recess, locking loaded stability at **1.63 calibers** and dry stability at **2.65 calibers**.)*

---

## 4. Teensy 4.1 Pinout & Wiring Table

| Teensy 4.1 Pin(s) | Interface | Connected Device | Signal / Notes |
| :--- | :--- | :--- | :--- |
| `VIN` / `GND` | Power (`5.0 V`) | Pololu D24V10F5 Buck Out | Fed from 2S LiPo (`7.4–8.4 V`) via XT30U & Screw Arming Switch |
| `11` (MOSI), `12` (MISO), `13` (SCK) | `SPI0` | Bosch BMI088 IMU + MS5611 Baro | Shared high-speed 10 MHz SPI bus |
| `10` (CS1), `9` (CS2) | `GPIO Out` | BMI088 Accel CS (`10`), Gyro CS (`9`) | Separate chip selects for BMI088 dual die |
| `8` (CS3) | `GPIO Out` | MS5611 Barometer CS | 24-bit pressure/temp sampling @ 100 Hz |
| `0` (RX1), `1` (TX1) | `UART1` | Matek M10Q-5883 (MAX-M10S) | UBX binary protocol @ 115200 baud, 10 Hz |
| `18` (SDA), `19` (SCL) | `I2C0` | QMC5883L Magnetometer | Onboard M10Q compass via 4-pin JST-GH |
| `7` (RX2), `8` (TX2) / `SPI1` (`26,27,38,39`) | `SPI1` + `GPIO` | Ebyte E22-900M30S (SX1262) | `BUSY`, `DIO1`, `NRST`, `TXEN`, `RXEN` |
| `33` (PWM/GPIO) | `GPIO Out` | Drogue Pyro Gate (IRLR7843 #1) | 10 kΩ pulldown, `100 Ω` gate R, continuity sense on `A0` (`14`) |
| `34` (PWM/GPIO) | `GPIO Out` | Main Pyro Gate (IRLR7843 #2) | 10 kΩ pulldown, `100 Ω` gate R, continuity sense on `A1` (`15`) |
| `36` (PWM) | `50 Hz PWM` | TowerPro MG90S Payload Servo | Routed forward through umbilical pass-through |
| `2, 3, 4` | `GPIO Out` | Status LEDs (Green/Blue/Amber) | Power, GNSS Lock, Pyro Armed (routed to switch-band light pipe) |
| Built-in SDIO | `4-bit SDIO` | Onboard microSD Card | 500 Hz black-box flight telemetry logging |
