# The physics behind the tutorial tools

The four tools describe a **two-seat motor glider**: a glider with a small piston engine,
similar to a Stemme S10 or a Diamond HK36. The models are deliberately simple, so you can
follow every formula by hand. Nevertheless, all units fit together, and the results are in the
range of real aircraft.

| Quantity | Symbol | Unit | Typical value |
|---|---|---|---|
| wing area (reference area) | S | m² | 15 |
| aspect ratio | AR = b²/S | – | 20 |
| span | b | m | 17.3 |
| payload (two persons) | m_payload | kg | 200 |
| maximum take-off mass | m_TO | kg | 850 (limit for powered sailplanes in CS-22) |
| fuel (what the masses leave) | m_fuel | kg | 70 (≈ 95 liters) |
| cruise speed | V | m/s | 40 (144 km/h) |
| altitude | h | m | 500 |

The tools run in this order. Each tool reads its inputs from the CPACS file and adds its
results to it:

```
AC Designer ──> Structures ──> Aerodynamics ──> Performance
geometry,       wing mass,     lift and drag     range,
masses,         empty mass,    coefficients      flight time
flight state    fuel
```

## 1. AC Designer: geometry and flight state

The tool starts from the wing of the Pilatus P-3, a training aircraft from the 1950s
(S ≈ 16 m², AR ≈ 6.2), and scales it with TiGL to the requested wing area S and aspect ratio AR.
With the start values above, the result is the much more slender wing of the motor glider. The tool
also writes payload, take-off mass, altitude and Mach number into the CPACS file.

The air at the given altitude follows the International Standard Atmosphere (ISA), valid up to 11 km:

    T   = 288.15 K − 0.0065 K/m · h
    p   = 101325 Pa · (T / 288.15 K)^5.256
    ρ   = p / (R · T)                  R = 287.05 J/(kg·K)
    a   = √(1.4 · R · T)               speed of sound
    Ma  = V / a

At h = 500 m: ρ ≈ 1.17 kg/m³, a ≈ 338 m/s, so V = 40 m/s gives Ma ≈ 0.12.

## 2. Structures: how heavy is the wing?

The wing has two parts.

**Skin, ribs and control surfaces** scale with the wing area:

    m_skin = 8 kg/m² · S

**The spar** carries the bending moment of the lift, like a diving board carries a person
standing at its end. With an elliptic lift distribution the bending moment at the wing root is

    M_root = n · W · b / (3π)

n = 5.3 · 1.5 ≈ 8 is the load factor. The wing must survive 5.3 times the weight W (gusts,
maneuvers), times a safety factor of 1.5. The spar is a beam whose height is the thickness of
the wing (t/c = 14 % of the mean chord S/b). Sizing it for carbon fiber (strength per density
σ/ρ ≈ 390 000 J/kg) gives

    m_spar = 2 · 2/(9π) · n · W · b³ / ((σ/ρ) · (t/c) · S)

The leading factor of 2 accounts for the spar web, joints and fittings.

The span enters with b³, so a wing twice as long needs a spar about eight times as heavy. This
is why slender wings with a high aspect ratio cost a lot of mass. The wing is sized for the maximum
take-off mass m_TO = 850 kg, the limit of the certification rule CS-22 for powered sailplanes.

The rest of the aircraft (fuselage, tail, engine, propeller, systems) is a fixed 400 kg. What
the empty aircraft and the payload leave of the take-off mass can be filled up with fuel:

    m_OEM  = m_wing + 400 kg               operating empty mass
    m_fuel = m_TO − m_OEM − m_payload      fuel

**Every kilogram of wing is a kilogram less fuel.** If nothing is left, the tool stops with an
error. Reference aircraft: m_wing ≈ 180 kg, m_OEM ≈ 580 kg, m_fuel ≈ 70 kg.

The tool also prints the span loading m_TO / b². CS-22 requires at most 3 kg/m² for powered
sailplanes, i.e. at least 16.8 m span at 850 kg. The reference aircraft has 2.8 kg/m².

## 3. Aerodynamics: lift and drag

In steady level flight, lift equals weight:

    CL = m_TO · g / (½ · ρ · V² · S)

Drag follows the parabolic drag polar:

    CD = CD0 + CL² / (π · e · AR)
         ────   ─────────────────
         zero-lift drag     induced drag

- CD0 = 0.02 is the drag of the aircraft without lift (friction, engine, landing gear). A pure
  glider reaches about 0.012.
- e = 0.8 is the Oswald factor. It describes how close the wing comes to the ideal elliptic lift
  distribution.
- The **induced drag** shrinks with the aspect ratio. This is why gliders have long, slender wings.

The glide ratio L/D = CL/CD of the reference aircraft is about 22.

If CL exceeds CL_max = 1.4, the wing would stall. The tool then prints a warning together
with the minimum speed V_min = √(2·W / (ρ·S·CL_max)).

## 4. Performance: how far can it fly?

The Breguet range equation for propeller aircraft:

    R = η / (g · bsfc) · (L/D) · ln(m_TO / (m_TO − m_fuel))

- η = 0.8: propeller efficiency
- bsfc = 285 g/kWh = 7.9·10⁻⁸ kg/J: fuel consumption of the engine per unit of energy (Rotax 912)

The fuel burns off during the flight, so the aircraft gets lighter and needs less lift. The
logarithm accounts for that. For a propeller aircraft the range depends on L/D, not directly
on the speed. The speed only determines the flight time t = R / V.

Reference aircraft: R ≈ 1960 km, t ≈ 13.6 h. Real motor gliders reach 1000–1800 km.

## Trade-off to explore in the workflows: the optimum aspect ratio

| Larger aspect ratio (same wing area) | Effect |
|---|---|
| less induced drag → higher L/D | range ↑ |
| larger span → heavier spar (b³) → less fuel | range ↓ |

At a small aspect ratio the aerodynamic gain wins, at a large one the mass penalty. In between
lies the **optimum** (S = 15 m², V = 40 m/s, payload 200 kg, m_TO = 850 kg):

| Aspect ratio | 6 | 8 | 10 | **11–12** | 14 | 16 | 20 | 24 |
|---|---|---|---|---|---|---|---|---|
| Fuel [kg] | 120 | 115 | 109 | **104** | 95 | 87 | 70 | 52 |
| Range [km] | 2150 | 2370 | 2470 | **2480** | 2420 | 2310 | 1960 | 1490 |

The optimum moves with the other inputs: at 30 m/s it lies at AR ≈ 14 (CL is higher, so the
induced drag matters more), with 12 m² wing area also at AR ≈ 14, with 18 m² at AR ≈ 9
(workflows `05_performance_I` and `05_performance_II`).

**Bonus: certification.** All these optima have a span loading above 3 kg/m², so CS-22 would not
allow them. With S = 15 m² the span must be at least 16.8 m (AR ≥ 18.9). The best permitted
aircraft therefore lies exactly on this limit (R ≈ 2070 km). This is the usual case in aircraft
design, where a requirement such as a certification limit often fixes the design.

## Limits of the models

- The flight speed is fixed. Real pilots fly at the speed of best L/D.
- The aircraft is optimized for range only. Real motor gliders also have to glide well with the
  engine off and climb in thermals. Both favor long wings.
- Climb, descent and reserves are ignored. All the fuel is burned in cruise.
- Fuselage and tail do not change when the wing changes.
- Only the bending of the wing is considered. Stiffness (flutter) and minimum thickness of
  the skin are not.

Each of these limits is a starting point for improving the tools yourself.
