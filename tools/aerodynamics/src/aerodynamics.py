import math
from typing import Dict, Any, Tuple


class Aerodynamics:
    def __init__(self, tool_data: Dict[str, Any]) -> None:
        # Work on a copy of the input to avoid unwanted side-effects
        self.tool_data = tool_data.copy()

        # Constants
        self.g: float = 9.81  # gravitational acceleration [m/s²]
        self.tool_data["g"] = self.g  # store in tool_data if needed later
        self.e0: float = 0.8  # Oswald efficiency factor [-]
        # Zero-lift drag coefficient [-]: about 0.012 for a pure glider; engine,
        # propeller and landing gear of a motor glider add drag.
        self.cd0: float = 0.02
        # Maximum lift coefficient of the clean wing [-]. Above it the wing stalls.
        self.cl_max: float = 1.4

        # Operational parameters
        op = self.tool_data["operation"]
        self.h: float = op["altitude"]
        self.mach: float = op["machNumber"]

        # Atmosphere properties (only for h < 11000 m)
        self.rho, self.a = self._calc_isa(self.h)
        self.V: float = self.mach * self.a

        # Geometry parameters
        geo = self.tool_data["geometry"]
        self.S: float = geo["wingArea"]
        self.AR: float = geo["aspectRatio"]

    def _calc_isa(self, h: float) -> Tuple[float, float]:
        """
        Calculate air density (rho) and speed of sound (a) using the
        International Standard Atmosphere (ISA) model for the troposphere.
        """
        T0: float = 288.15  # Sea level standard temperature in Kelvin
        p0: float = 101325  # Sea level standard pressure in Pa
        R: float = 287.05  # Specific gas constant for air, J/(kg·K)
        L: float = 0.0065  # Temperature lapse rate in K/m
        gamma: float = 1.4

        if h < 11000:  # Only supporting the troposphere
            T = T0 - L * h
            p = p0 * (T / T0) ** (self.g / (R * L))
            rho = p / (R * T)
        else:
            raise ValueError(f"Heights above 11 km are not supported (given: {h} m)")

        a = math.sqrt(gamma * R * T)
        return rho, a

    def run(self) -> None:
        """
        Compute lift coefficient (cl) and drag coefficient (cd)
        and store them in the tool_data dictionary.
        """
        masses = self.tool_data["masses"]
        total_mass = masses["structure"] + masses["payload"] + masses["fuel"]
        weight = total_mass * self.g

        # Dynamic pressure: q = 0.5 * rho * V^2
        dynamic_pressure = 0.5 * self.rho * self.V**2
        cl = weight / (dynamic_pressure * self.S)
        cd = self.cd0 + cl**2 / (math.pi * self.e0 * self.AR)

        if cl > self.cl_max:
            stall_speed = math.sqrt(2 * weight / (self.rho * self.S * self.cl_max))
            print(
                f"WARNING: CL = {cl:.2f} > CL_max = {self.cl_max}: the aircraft cannot fly "
                f"at {self.V:.1f} m/s. Minimum speed is about {stall_speed:.1f} m/s."
            )

        # Ensure the results dictionary exists before updating it
        results = self.tool_data.get("results", {})
        results["cl"] = cl
        results["cd"] = cd
        self.tool_data["results"] = results

    def get_data(self) -> Dict[str, Any]:
        """Return the updated tool_data with computed results."""
        return self.tool_data
