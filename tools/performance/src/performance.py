import math
from typing import Dict, Any

G = 9.81  # gravitational acceleration [m/s^2]


class Performance:
    """Range of a propeller aircraft with the Breguet range equation.

        R = eta / (g * bsfc) * (L/D) * ln(m0 / (m0 - m_fuel))

    eta:   propeller efficiency [-]
    bsfc:  brake specific fuel consumption of the engine [kg/J]
    L/D:   lift-to-drag ratio [-]
    m0:    take-off mass [kg], m_fuel: fuel burnt [kg]

    For a propeller aircraft the range does not depend on the flight speed
    directly (only via L/D). The speed is used for the flight time.
    """

    def __init__(self, tool_data: Dict[str, Any]) -> None:
        """
        Args:
            tool_data: dictionary with the keys
                - "cl_cd": lift-to-drag ratio [-]
                - "m0": take-off mass [kg]
                - "mt": fuel mass burnt during the flight [kg]
                - "velocity": cruise speed [m/s]
        """
        self.tool_data: Dict[str, Any] = tool_data.copy()
        self.cl_cd: float = self.tool_data["cl_cd"]
        self.m0: float = self.tool_data["m0"]
        self.mt: float = self.tool_data["mt"]
        self.V: float = self.tool_data["velocity"]

        # Constants for a small piston engine (e.g. Rotax 912)
        self.eta: float = 0.8  # propeller efficiency [-]
        self.bsfc: float = 285e-3 / 3.6e6  # 285 g/kWh converted to [kg/J]

        self.tool_data["range"] = None
        self.tool_data["flight_time"] = None

    def run(self) -> None:
        """Compute range [m] and flight time [s] and store them in tool_data."""
        computed_range: float = (
            self.eta / (G * self.bsfc) * self.cl_cd * math.log(self.m0 / (self.m0 - self.mt))
        )
        self.tool_data["range"] = computed_range
        self.tool_data["flight_time"] = computed_range / self.V

    def get_data(self) -> Dict[str, Any]:
        """Return tool_data including "range" [m] and "flight_time" [s]."""
        return self.tool_data
