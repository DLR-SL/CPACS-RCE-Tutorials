# The physics behind the tutorial tools

The four tools describe a **two-seat motor glider**: a glider with a small piston engine,
similar to a Stemme S10 or a Diamond HK36. The models are deliberately simple, so you can
follow every formula by hand. Nevertheless all units fit together, and the results are in the
range of real aircraft.

| Quantity | Symbol | Unit | Typical value |
|---|---|---|---|
| wing area (reference area) | S | m² | 15 |
| aspect ratio | AR = b²/S | – | 20 |
| span | b | m | 17.3 |
| payload (two persons) | m_payload | kg | 200 |
| fuel | m_fuel | kg | 70 (≈ 95 litres) |
| cruise speed | V | m/s | 40 (144 km/h) |
| altitude | h | m | 500 |

The tools run in this order. Each tool reads its inputs from the CPACS file and adds its
results to it:

```
AC Designer ──> Structures ──> Aerodynamics ──> Performance
geometry,       wing mass,     lift and drag     range,
masses,         empty mass     coefficients      flight time
flight state
```

## 1. AC Designer: geometry and flight state

The tool scales the wing of the CPACS model so that it has the requested wing area S and
aspect ratio AR (with TiGL). It also writes payload, fuel, altitude and Mach number into the
CPACS file.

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

n = 5.3 · 1.5 ≈ 8 is the load factor: the wing must survive 5.3 times the weight W (gusts,
manoeuvres), times a safety factor of 1.5. The spar is a beam whose height is the thickness of
the wing (t/c = 14 % of the mean chord S/b). Sizing it for carbon fibre (strength per density
σ/ρ ≈ 390 000 J/kg) gives

    m_spar = 2 · 2/(9π) · n · W · b³ / ((σ/ρ) · (t/c) · S)

The leading factor of 2 accounts for the spar web, joints and fittings.

What this means:
- **The span counts with b³.** A wing twice as long needs a spar about eight times as heavy.
  This is why slender wings with a high aspect ratio are expensive in mass.
- **The weight W itself depends on the wing mass.** A heavier wing makes the aircraft
  heavier, so the wing must become stronger and heavier again. The tool therefore iterates
  until the take-off mass no longer changes.

The rest of the aircraft (fuselage, tail, engine, propeller, systems) is a fixed 400 kg:

    m_OEM = m_wing + 400 kg             operating empty mass
    m_TO  = m_OEM + m_payload + m_fuel  take-off mass

Reference aircraft: m_wing ≈ 180 kg, m_OEM ≈ 580 kg, m_TO ≈ 850 kg.

## 3. Aerodynamics: lift and drag

In steady level flight, lift equals weight:

    CL = m_TO · g / (½ · ρ · V² · S)

Drag follows the parabolic drag polar:

    CD = CD0 + CL² / (π · e · AR)
         ────   ─────────────────
         zero-lift drag     induced drag

- CD0 = 0.02 is the drag of the aircraft without lift (friction, engine, landing gear). A pure
  glider reaches about 0.012.
- e = 0.8 is the Oswald factor: how close the wing comes to the ideal elliptic lift distribution.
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

Reference aircraft: R ≈ 1950 km, t ≈ 13.5 h. Real motor gliders reach 1000–1800 km.

## Trade-off to explore in the workflows

| Larger aspect ratio | Effect |
|---|---|
| less induced drag → higher L/D | range ↑ |
| larger span → heavier spar (b³) → heavier aircraft | range ↓ |

At first the aerodynamic advantage wins. Above AR ≈ 25 the range hardly increases any more,
because the heavier wing eats up the gain (workflows `04_aerodynamics` and `05_performance_II`).

## Limits of the models

- The flight speed is fixed. Real pilots fly at the speed of best L/D.
- Climb, descent and reserves are ignored. The whole fuel is burnt in cruise.
- Fuselage and tail do not change when the wing changes.
- Only the bending of the wing is considered. Stiffness (flutter) and minimum thickness of
  the skin are not.

These are good starting points for your own improvements of the tools.
