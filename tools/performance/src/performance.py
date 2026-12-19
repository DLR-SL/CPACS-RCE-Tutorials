import math
from typing import Dict, Any

class Performance:
    def __init__(self, tool_data: Dict[str, Any]) -> None:
        """
        Initialize the Performance class with the necessary parameters.
        
        Args:
            tool_data (Dict[str, Any]): Dictionary containing keys:
                - "cl_cd": Lift-to-drag ratio
                - "m0": Initial mass
                - "mt": Fuel mass used (mass loss)
        """
        self.tool_data: Dict[str, Any] = tool_data.copy()
        self.cl_cd: float = self.tool_data["cl_cd"]
        self.m0: float = self.tool_data["m0"]
        self.mt: float = self.tool_data["mt"]
        self.V: float = self.tool_data["velocity"]

        # Constants
        self.eta: float = 0.8   # Propeller efficiency
        self.sfc: float = 2.5e-5  # Specific fuel consumption [1/s]

        # Initialize the range result to None.
        self.tool_data["range"] = None

    def run(self) -> None:
        """
        Calculate the range using the provided performance parameters and update
        the tool_data dictionary.
        
        The range is computed using the formula:
        
            range = (cl_cd * eta / sfc) * log(m0 / (m0 - mt))
        """
        computed_range: float = (
            self.cl_cd * self.eta / self.sfc * math.log(self.m0 / (self.m0 - self.mt)) * self.V
        )
        self.tool_data["range"] = computed_range

    def get_data(self) -> Dict[str, Any]:
        """
        Retrieve the tool_data dictionary with the computed range.
        
        Returns:
            Dict[str, Any]: Updated dictionary including the "range" key.
        """
        return self.tool_data
