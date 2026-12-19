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

The aircraft is designed for a fixed maximum take-off mass (MTOM), e.g. the
850 kg limit for powered sailplanes. Whatever the structure and the payload
leave of it can be filled up with fuel:

    m_fuel = MTOM - m_OEM - m_payload

A heavier wing therefore means less fuel, which is the trade-off behind the
optimum aspect ratio for the range.

The certification rule CS-22 limits the span loading of powered sailplanes:

    m_TO / b**2 <= 3 kg/m^2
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
SPAN_LOADING_LIMIT = 3.0  # CS-22 limit of m_TO / b^2 for powered sailplanes [kg/m^2]


class StructureMassCalculator:
    def __init__(self, span: float, wing_area: float, payload_mass: float, take_off_mass: float) -> None:
        """
        Args:
            span: wing span b [m]
            wing_area: reference wing area S [m^2]
            payload_mass: payload (crew and baggage) [kg]
            take_off_mass: maximum take-off mass the aircraft is designed for [kg]
        """
        self.span = span
        self.wing_area = wing_area
        self.payload_mass = payload_mass
        self.take_off_mass = take_off_mass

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

    def span_loading(self) -> float:
        """Span loading m_TO / b^2 [kg/m^2], limited by CS-22 to SPAN_LOADING_LIMIT."""
        return self.take_off_mass / self.span**2

    def run(self) -> dict:
        """Returns all masses in kg and the span loading in kg/m^2.

        Raises ValueError if no fuel is left.
        """
        m_wing = self.wing_mass(self.take_off_mass)
        m_oem = REST_MASS + m_wing
        m_fuel = self.take_off_mass - m_oem - self.payload_mass
        if m_fuel <= 0:
            raise ValueError(
                f"No fuel left: wing {m_wing:.0f} kg + rest {REST_MASS:.0f} kg + payload "
                f"{self.payload_mass:.0f} kg exceed the take-off mass of {self.take_off_mass:.0f} kg. "
                "Choose a smaller span (aspect ratio) or a higher take-off mass."
            )
        return {
            "wing": m_wing,
            "operating_empty": m_oem,
            "fuel": m_fuel,
            "take_off": self.take_off_mass,
            "span_loading": self.span_loading(),
            "span_loading_ok": self.span_loading() <= SPAN_LOADING_LIMIT,
        }
