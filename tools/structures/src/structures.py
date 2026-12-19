"""Very simple wing mass estimation for a two-seat motor glider.

The wing mass consists of two parts:

1. Skin, ribs and control surfaces scale with the wing area S:

       m_skin = AREAL_MASS * S

2. The spar has to carry the bending moment of the lift. For an elliptic lift
   distribution the root bending moment of one half wing is

       M_root = n * W * b / (3 * pi)

   (n: ultimate load factor, W: weight, b: span). The spar caps are a beam of
   height h = t/c * c_mean with c_mean = S / b. Sizing the caps to the material
   strength sigma and integrating along the span gives

       m_spar = SPAR_FACTOR * 2 / (9 * pi) * n * W * b**3 / ((sigma / rho) * t/c * S)

   A large span is heavy (b**3), a large or thick wing makes the spar lighter.

The weight W depends on the wing mass itself (a heavier wing makes the aircraft
heavier, which needs a stronger wing ...). The calculator therefore iterates
until the take-off mass no longer changes.
"""

import math

G = 9.81  # gravitational acceleration [m/s^2]

# Assumptions for a two-seat motor glider (certification basis CS-22)
LOAD_FACTOR_ULTIMATE = 5.3 * 1.5  # limit load factor 5.3 times safety factor 1.5 [-]
SPECIFIC_STRENGTH = 3.9e5  # allowable stress / density of carbon fibre spar caps,
#                            600 MPa / 1550 kg/m^3 [J/kg = m^2/s^2]
THICKNESS_RATIO = 0.14  # airfoil thickness / chord [-]
SPAR_FACTOR = 2.0  # spar web, joints and fittings roughly double the cap mass [-]
AREAL_MASS = 8.0  # skin, ribs, control surfaces per m^2 wing area [kg/m^2]
REST_MASS = 400.0  # fuselage, tail, engine, propeller and systems [kg]


class StructureMassCalculator:
    def __init__(self, span: float, wing_area: float, payload_mass: float, fuel_mass: float) -> None:
        """
        Args:
            span: wing span b [m]
            wing_area: reference wing area S [m^2]
            payload_mass: payload (crew and baggage) [kg]
            fuel_mass: fuel at take-off [kg]
        """
        self.span = span
        self.wing_area = wing_area
        self.payload_mass = payload_mass
        self.fuel_mass = fuel_mass

    def wing_mass(self, take_off_mass: float) -> float:
        """Wing mass [kg] for a given take-off mass [kg]."""
        b, S = self.span, self.wing_area
        weight = take_off_mass * G
        m_skin = AREAL_MASS * S
        m_spar = (
            SPAR_FACTOR * 2.0 / (9.0 * math.pi) * LOAD_FACTOR_ULTIMATE * weight * b**3
            / (SPECIFIC_STRENGTH * THICKNESS_RATIO * S)
        )
        return m_skin + m_spar

    def run(self) -> dict:
        """Iterate wing mass and take-off mass. Returns all masses in kg."""
        fixed = REST_MASS + self.payload_mass + self.fuel_mass
        take_off_mass = fixed
        for _ in range(100):
            m_wing = self.wing_mass(take_off_mass)
            new_take_off_mass = fixed + m_wing
            if abs(new_take_off_mass - take_off_mass) < 1e-6:
                break
            take_off_mass = new_take_off_mass
        else:
            raise RuntimeError("Wing mass iteration did not converge (wing too slender?)")

        return {
            "wing": m_wing,
            "operating_empty": REST_MASS + m_wing,
            "take_off": take_off_mass,
        }
