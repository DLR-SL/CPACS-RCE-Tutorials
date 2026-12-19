import os
import datetime
import argparse
from tixi3.tixi3wrapper import Tixi3
from tigl3.tigl3wrapper import Tigl3
import tigl3.configuration

from src.structures import SPAN_LOADING_LIMIT, StructureMassCalculator


class ToolWrapper:
    def __init__(self, cpacs_input, cpacs_output):
        self.cpacs_input = cpacs_input
        self.cpacs_output = cpacs_output

        self.tixi = Tixi3()
        self.tigl = Tigl3()

        self.model_uid = None

        self.input_data = {"span": None, "wingArea": None, "payload": None, "take_off": None}
        self.result = None

    def preprocessing(self):

        # Load data with TiXI and TiGL:
        try:
            self.tixi.openDocument(self.cpacs_input)
        except Exception as e:
            raise RuntimeError(f"TiXI could not load {self.cpacs_input}! Error: {e}")

        self.model_uid = self.tixi.getTextAttribute(
            "/cpacs/vehicles/aircraft/model[1]", "uID"
        )

        try:
            self.tigl.open(self.tixi, self.model_uid)
        except Exception as e:
            raise RuntimeError(f"Could not load TiGL! Error: {e}")

        # Evaluate data
        mgr = tigl3.configuration.CCPACSConfigurationManager.get_instance()
        aircraft_config = mgr.get_configuration(self.tigl._handle.value)

        wing = aircraft_config.get_wing(1)
        wing_uid = wing.get_uid()

        self.input_data["span"] = self.tigl.wingGetSpan(wing_uid)
        # Reference area consistent with TiGL's aspect ratio: S = b^2 / AR
        self.input_data["wingArea"] = self.input_data["span"] ** 2 / wing.get_aspect_ratio()

        # The wing is sized for the maximum take-off mass; payload is fixed
        model_xpath = self.tixi.uIDGetXPath(self.model_uid)
        massBreakdown_xpath = model_xpath + "/analyses/massBreakdown"
        for key, rel_xpath in (("payload", "payload/massDescription/mass"),
                               ("take_off", "designMasses/mTOM/mass")):
            xpath = f"{massBreakdown_xpath}/{rel_xpath}"
            if not self.tixi.checkElement(xpath):
                raise RuntimeError(
                    f"{xpath} not found. Set createMassBreakdown to true in the AC Designer inputs."
                )
            self.input_data[key] = self.tixi.getDoubleElement(xpath)

    def compute(self):

        # Call the actual tool
        calculator = StructureMassCalculator(
            span=self.input_data["span"],
            wing_area=self.input_data["wingArea"],
            payload_mass=self.input_data["payload"],
            take_off_mass=self.input_data["take_off"],
        )
        self.result = calculator.run()
        print(
            "Wing mass: %.1f kg, operating empty mass: %.1f kg, fuel: %.1f kg, take-off mass: %.1f kg"
            % (self.result["wing"], self.result["operating_empty"], self.result["fuel"],
               self.result["take_off"])
        )
        print(
            "Span loading m/b^2: %.2f kg/m^2 (CS-22 limit for powered sailplanes: %g)"
            % (self.result["span_loading"], SPAN_LOADING_LIMIT)
        )

    def postprocessing(self):

        self._add_log_entry("Operating empty mass and fuel added to massBreakdown", "Structures Tool")

        # Add mass breakdown entry: operating empty mass = wing + rest of the aircraft
        model_xpath = self.tixi.uIDGetXPath(self.model_uid)
        self._addElement(
            model_xpath + "/analyses/massBreakdown/mOEM/massDescription/mass",
            "%f" % self.result["operating_empty"],
        )
        self.tixi.addTextAttribute(
            model_xpath + "/analyses/massBreakdown/mOEM/massDescription", "uID", "mOEM"
        )
        # Fuel = what the take-off mass leaves after structure and payload
        self._addElement(
            model_xpath + "/analyses/massBreakdown/fuel/massDescription/mass",
            "%f" % self.result["fuel"],
        )
        self.tixi.addTextAttribute(
            model_xpath + "/analyses/massBreakdown/fuel/massDescription", "uID", "mFuel"
        )

        self._save(self.cpacs_output)

    def run(self):
        print("========= Structures =========")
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

    parser = argparse.ArgumentParser(description="Structures tool wrapper")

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

    processor = ToolWrapper(
        cpacs_input=args.cpacs_input, cpacs_output=args.cpacs_output
    )
    processor.run()
