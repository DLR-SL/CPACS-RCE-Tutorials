import os
import datetime
import argparse
import math
from tixi3.tixi3wrapper import Tixi3

from src.performance import Performance


class ToolWrapper:
    def __init__(self, cpacs_input, cpacs_output):
        self.cpacs_input = cpacs_input
        self.cpacs_output = cpacs_output

        self.tixi = Tixi3()

        self.model_uid = None

        self.tool_data = {
            "cl_cd": None,
            "m0": None,
            "mt": None,
            "range": None,
            "velocity": None,
        }

    def _calc_isa(self, h: float):
        """
        Calculate speed of sound (a) using the
        International Standard Atmosphere (ISA) model for the troposphere.
        """
        T0: float = 288.15  # Sea level standard temperature in Kelvin
        R: float = 287.05  # Specific gas constant for air, J/(kg·K)
        L: float = 0.0065  # Temperature lapse rate in K/m
        gamma: float = 1.4

        if h < 11000:  # Only supporting the troposphere
            T = T0 - L * h
        else:
            raise ValueError(f"Heights above 11 km are not supported (given: {h} m)")

        a = math.sqrt(gamma * R * T)
        return a

    def preprocessing(self):

        # Load data with TiXI and TiGL:
        try:
            self.tixi.openDocument(self.cpacs_input)
        except Exception as e:
            raise RuntimeError(f"TiXI could not load {self.cpacs_input}! Error: {e}")

        self.model_uid = self.tixi.getTextAttribute(
            "/cpacs/vehicles/aircraft/model[1]", "uID"
        )

        # Evaluate masses:
        model_xpath = self.tixi.uIDGetXPath(self.model_uid)
        massBreakdown_xpath = model_xpath + "/analyses/massBreakdown"
        m_oem = self.tixi.getDoubleElement(
            massBreakdown_xpath + "/mOEM/massDescription/mass"
        )
        m_fuel = self.tixi.getDoubleElement(
            massBreakdown_xpath + "/fuel/massDescription/mass"
        )
        m_payload = self.tixi.getDoubleElement(
            massBreakdown_xpath + "/payload/massDescription/mass"
        )
        self.tool_data["m0"] = m_oem + m_fuel + m_payload
        self.tool_data["mt"] = m_fuel

        # Evaluate aerodynamics:
        aeroPerformanceMap_xpath = (
            model_xpath + "/analyses/aeroPerformance/aeroMap[1]/aeroPerformanceMap"
        )
        cl = self.tixi.getDoubleElement(aeroPerformanceMap_xpath + "/cl")
        cd = self.tixi.getDoubleElement(aeroPerformanceMap_xpath + "/cd")
        self.tool_data["cl_cd"] = cl / cd

        # Evaluate operation conditions:
        altitude = self.tixi.getDoubleElement(aeroPerformanceMap_xpath + "/altitude")
        machNumber = self.tixi.getDoubleElement(
            aeroPerformanceMap_xpath + "/machNumber"
        )
        a = self._calc_isa(altitude)
        self.tool_data["velocity"] = machNumber * a

    def compute(self):

        # Call the actual tool
        performance_tool = Performance(self.tool_data)
        performance_tool.run()
        self.tool_data = performance_tool.get_data()
        print(
            "Range: %.0f km, flight time: %.1f h"
            % (self.tool_data["range"] / 1000.0, self.tool_data["flight_time"] / 3600.0)
        )

    def postprocessing(self):

        self._add_log_entry("Add range", "Performance Tool")

        # Add trajectory:
        model_xpath = self.tixi.uIDGetXPath(self.model_uid)
        trajectory_xpath = model_xpath + "/analyses/trajectories/trajectory[1]"
        self._addElement(trajectory_xpath + "/name", "Range")
        self._addElement(
            trajectory_xpath + "/description", "Computation of maximum range"
        )
        self._addElement(
            trajectory_xpath + "/global/distance", "%f" % self.tool_data["range"]
        )
        self.tixi.addTextAttribute(trajectory_xpath, "uID", "maxRangeTrajectory")

        self._save(self.cpacs_output)

    def run(self):
        print("========= Performance =========")
        self.preprocessing()
        self.compute()
        self.postprocessing()

    # ------------------------------------------------------------------
    # CPACS helpers: the same in every tool, nothing tool-specific below
    # ------------------------------------------------------------------

    def _add_log_entry(self, description, creator):
        """Documents the change in the CPACS header (versionInfo/changeLog)."""
        version = self.tixi.getTextElement("/cpacs/header/version")
        version_info_xpath = (
            f"/cpacs/header/versionInfos/versionInfo[@version='{version}']"
        )
        change_log_xpath = version_info_xpath + "/changeLog"

        if not self.tixi.checkElement(change_log_xpath):
            self.tixi.createElement(version_info_xpath, "changeLog")

        timestamp = datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S")

        log_entry_xpath = change_log_xpath + "/logEntry[last()]"
        self.tixi.createElement(change_log_xpath, "logEntry")
        self.tixi.addTextElement(log_entry_xpath, "description", description)
        self.tixi.addTextElement(log_entry_xpath, "timestamp", timestamp)
        self.tixi.addTextElement(log_entry_xpath, "creator", creator)

    def _save(self, path):
        """Writes the CPACS file to path (nothing is written if path is None)."""
        if path:
            output_dir = os.path.dirname(path)
            if output_dir:
                os.makedirs(output_dir, exist_ok=True)
            self.tixi.save(path)
            self.tixi.close()

    def _addElement(self, xpath, value=None, overwrite=True):
        """Sets the text of xpath and creates missing parent elements on the way."""
        elements = xpath.strip("/").split("/")
        current_xpath = ""

        for i, elem in enumerate(elements):
            current_xpath += f"/{elem}"

            if i == len(elements) - 1 and value is not None:
                if self.tixi.checkElement(current_xpath):
                    if overwrite:
                        self.tixi.updateTextElement(current_xpath, value)
                    else:
                        print(
                            f"Warning: element {current_xpath} exists and will not be overwritten."
                        )
                else:
                    self.tixi.addTextElement(
                        "/" + "/".join(elements[:-1]), elements[-1], value
                    )

            elif not self.tixi.checkElement(current_xpath):
                clean_elem = elem.split("[")[0]
                self.tixi.createElement("/" + "/".join(elements[:i]), clean_elem)


if __name__ == "__main__":

    parser = argparse.ArgumentParser(description="Performance tool wrapper")

    parser.add_argument(
        "--cpacs_input",
        type=str,
        required=True,
        help="Path to the CPACS input file",
    )

    parser.add_argument(
        "--cpacs_output",
        type=str,
        required=True,
        help="Path to the CPACS output file",
    )

    args = parser.parse_args()

    tool = ToolWrapper(cpacs_input=args.cpacs_input, cpacs_output=args.cpacs_output)
    tool.run()
