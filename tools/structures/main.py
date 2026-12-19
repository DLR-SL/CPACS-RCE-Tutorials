import os
import datetime
import argparse
from tixi3.tixi3wrapper import Tixi3
from tigl3.tigl3wrapper import Tigl3
import tigl3.configuration

from src.structures import StructureMassCalculator


class ToolWrapper:
    def __init__(self, cpacs_input, cpacs_output):
        self.cpacs_input = cpacs_input
        self.cpacs_output = cpacs_output

        self.tixi = Tixi3()
        self.tigl = Tigl3()

        self.model_uid = None

        self.input_data = {"span": None, "aspectRatio": None}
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
        self.input_data["aspectRatio"] = wing.get_aspect_ratio()

    def compute(self):

        # Call the actual tool
        calculator = StructureMassCalculator(
            self.input_data["span"], self.input_data["aspectRatio"]
        )
        self.result = calculator.run()

    def postprocessing(self):

        # Add header info:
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
        self.tixi.addTextElement(
            log_entry_xpath, "description", "Wing mass added to massBreakdown"
        )
        self.tixi.addTextElement(log_entry_xpath, "timestamp", timestamp)
        self.tixi.addTextElement(log_entry_xpath, "creator", "Structures Tool")

        # Add mass breakdown entry:
        self._addElement("")

        model_xpath = self.tixi.uIDGetXPath(self.model_uid)
        self._addElement(
            model_xpath + "/analyses/massBreakdown/mOEM/massDescription/mass",
            "%f" % self.result,
        )
        self.tixi.addTextAttribute(
            model_xpath + "/analyses/massBreakdown/mOEM/massDescription", "uID", "mWing"
        )

        if self.cpacs_output:
            output_dir = os.path.dirname(self.cpacs_output)
            if output_dir:
                os.makedirs(output_dir, exist_ok=True)
            self.tixi.save(self.cpacs_output)
            self.tixi.close()

    def _addElement(self, xpath, value=None, overwrite=True):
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
                            f"Warnung: Element {current_xpath} exists and will not be overwritten."
                        )
                else:
                    self.tixi.addTextElement(
                        "/" + "/".join(elements[:-1]), elements[-1], value
                    )

            elif not self.tixi.checkElement(current_xpath):
                clean_elem = elem.split("[")[0]
                self.tixi.createElement("/" + "/".join(elements[:i]), clean_elem)

    def run(self):
        print("========= Structures =========")
        self.preprocessing()
        self.compute()
        self.postprocessing()


if __name__ == "__main__":

    parser = argparse.ArgumentParser(description="Structures tool wrapper")

    parser.add_argument(
        "--cpacs_input",
        type=str,
        default=os.path.join(os.getcwd(), "cpacsIO", "cpacs_in.xml"),
        help="Path to the CPACS input file",
    )

    parser.add_argument(
        "--cpacs_output",
        type=str,
        default=os.path.join(os.getcwd(), "cpacsIO", "cpacs_out.xml"),
        help="Path to the CPACS output file",
    )

    args = parser.parse_args()

    processor = ToolWrapper(
        cpacs_input=args.cpacs_input, cpacs_output=args.cpacs_output
    )
    processor.run()
