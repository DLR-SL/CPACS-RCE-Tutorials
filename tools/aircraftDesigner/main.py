import os
import datetime
from math import sqrt
from tixi3.tixi3wrapper import Tixi3
from tigl3.tigl3wrapper import Tigl3
import tigl3.configuration
import argparse


class AircraftDesigner:

    def __init__(self, input_file, output_file):
        self.input_file = input_file
        self.output_file = output_file

        self.tixi = None
        self.tigl = None

        self.model_uid = None
        self.geometry = {"wingSpan": None, "wingArea": None, "aspectRatio": None}
        self.masses = {"payload": None, "takeOffMass": None, "createMassBreakdown": False}
        self.operation = {
            "altitude": None,
            "velocity": None,
            "machNumber": None,
            "createAeroMap": False,
        }

        self.ts_namespace = "http://www.cpacs.de/acDesigner"
        self.ts_prefix = ""

    def process_inputs(self):
        """Loads the CPACS file and initializes TiGL."""

        tixi_main = Tixi3()
        tixi_data_source = Tixi3()

        # Load input file: empty CPACS with toolspecific data
        try:
            tixi_main.openDocument(self.input_file)
        except Exception as e:
            raise RuntimeError(f"TiXI could not load {self.input_file}! Error: {e}")

        # Load resource file: CPACS file with initial aircraft model, mimicing the result of a sizing process
        data_source = os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "resources", "P3-Wing-Model-VT-plus-Rudder.xml"
        )
        self.model_uid = "p3aircraft"
        try:
            tixi_data_source.openDocument(data_source)
        except Exception as e:
            raise RuntimeError(f"TiXI could not load {data_source}! Error: {e}")

        # Merge data
        header_data = tixi_data_source.exportElementAsString("/cpacs/header")
        vehicles_data = tixi_data_source.exportElementAsString("/cpacs/vehicles")
        tixi_data_source.close()
        tixi_main.importElementFromString("/cpacs", header_data)
        tixi_main.importElementFromString("/cpacs", vehicles_data)

        # Move toolspecific to the end
        ts_data = tixi_main.exportElementAsString("/cpacs/toolspecific")
        tixi_main.removeElement("/cpacs/toolspecific")
        tixi_main.importElementFromString("/cpacs", ts_data)

        self.tixi = tixi_main

        # Open data with TiGL
        self.tigl = Tigl3()
        try:
            self.tigl.open(self.tixi, "p3aircraft")
        except Exception as e:
            raise RuntimeError(f"Could not load TiGL! Error: {e}")

        # Check whether namespace is given
        found = self.tixi.checkElement(
            "/cpacs/toolspecific/tool[acDesigner]/acDesigner"
        )
        if not found:
            self.ts_prefix = "acd"
            self.tixi.registerNamespace(self.ts_namespace, self.ts_prefix)
            self.ts_prefix += ":"

        # Read toolspecific data
        self.geometry["wingArea"] = self._getDoubleElement(
            f"/acDesigner/geometry/wingArea"
        )
        self.geometry["aspectRatio"] = self._getDoubleElement(
            f"/acDesigner/geometry/aspectRatio"
        )
        self.geometry["wingSpan"] = self._getDoubleElement(
            f"/acDesigner/geometry/wingSpan"
        )

        self.masses["takeOffMass"] = self._getDoubleElement(f"/acDesigner/masses/takeOffMass")
        self.masses["payload"] = self._getDoubleElement(f"/acDesigner/masses/payload")
        self.masses["createMassBreakdown"] = self._getBooleanElement(
            f"/acDesigner/masses/createMassBreakdown"
        )

        self.operation["altitude"] = self._getDoubleElement(
            f"/acDesigner/operation/altitude"
        )
        self.operation["velocity"] = self._getDoubleElement(
            f"/acDesigner/operation/velocity"
        )
        self.operation["machNumber"] = self._getDoubleElement(
            f"/acDesigner/operation/machNumber"
        )
        self.operation["createAeroMap"] = self._getBooleanElement(
            f"/acDesigner/operation/createAeroMap"
        )

    def process_output(self):
        """Adds metadata to the CPACS file and saves the modified file."""
        self._add_log_entry("Aircraft initiated", "Aircraft Designer")
        self._save(self.output_file)

    def update_tigl(self):
        """Reopens the TiGL configuration after making changes."""
        self.tigl.close()
        self.tigl.open(self.tixi, "p3aircraft")

    def set_scaling(self, xpath, x=None, y=None, z=None):
        """
        Sets the scaling transformation for a given XPath.
        :param xpath: XPath to the component to scale.
        :param x: Scaling factor for the x-direction.
        :param y: Scaling factor for the y-direction.
        :param z: Scaling factor for the z-direction.
        """
        # Ensure transformation and scaling elements exist
        if not self.tixi.checkElement(xpath + "/transformation"):
            self.tixi.createElement(xpath, "transformation")
        if not self.tixi.checkElement(xpath + "/transformation/scaling"):
            self.tixi.createElement(xpath + "/transformation", "scaling")

        scaling_xpath = xpath + "/transformation/scaling"

        # Define scaling directions
        directions = {"x": x, "y": y, "z": z}
        for direction, value in directions.items():
            xpath_dir = f"{scaling_xpath}/{direction}"
            if not self.tixi.checkElement(xpath_dir):
                self.tixi.addDoubleElement(scaling_xpath, direction, 1.0, "%.6f")
            if value is not None:
                current_value = self.tixi.getDoubleElement(xpath_dir)
                self.tixi.updateDoubleElement(xpath_dir, value * current_value, "%.6f")

    def set_span(self, wing, new_span):
        """
        Adjusts the span of a wing by scaling the y-direction.
        :param wing_uid: UID of the wing to adjust.
        :param new_span: Desired new span value.
        """
        wing_uid = wing.get_uid()
        old_span = self.tigl.wingGetSpan(wing_uid)
        y_scaling = new_span / old_span
        xpath = self.tixi.uIDGetXPath(wing_uid)
        self.set_scaling(xpath, y=y_scaling)
        self.update_tigl()

    def set_aspect_ratio(self, wing, new_ar):
        """
        Adjusts the aspect ratio of a wing by scaling the x-direction.
        :param wing: Wing object from TiGL.
        :param new_ar: Desired new aspect ratio.
        """
        old_ar = wing.get_aspect_ratio()
        x_scaling = old_ar / new_ar
        self.set_scaling(
            xpath=self.tixi.uIDGetXPath(wing.get_uid()), x=x_scaling, z=x_scaling
        )
        self.update_tigl()

    def _reference_area(self, wing):
        """Reference wing area S = b^2 / AR, consistent with TiGL's aspect ratio."""
        span = self.tigl.wingGetSpan(wing.get_uid())
        return span**2 / wing.get_aspect_ratio()

    def set_area(self, wing):

        old_area = self._reference_area(wing)

        new_area = self.geometry["wingArea"]
        scaling = sqrt(new_area / old_area)

        self.set_scaling(
            xpath=self.tixi.uIDGetXPath(wing.get_uid()), x=scaling, y=scaling, z=scaling
        )

    def modify_aircraft(self):

        if self.geometry["wingSpan"] and self.geometry["aspectRatio"]:
            """Modifies the aircraft's geometry by adjusting span and aspect ratio."""
            mgr = tigl3.configuration.CCPACSConfigurationManager.get_instance()
            aircraft_config = mgr.get_configuration(self.tigl._handle.value)
            wing = aircraft_config.get_wing(1)
            self.set_span(wing, self.geometry["wingSpan"])

            mgr = tigl3.configuration.CCPACSConfigurationManager.get_instance()
            aircraft_config = mgr.get_configuration(self.tigl._handle.value)
            wing = aircraft_config.get_wing(1)
            self.set_aspect_ratio(wing, self.geometry["aspectRatio"])

        elif self.geometry["wingArea"] and self.geometry["aspectRatio"]:
            """Modifies the aircraft's geometry by adjusting span and aspect ratio."""
            mgr = tigl3.configuration.CCPACSConfigurationManager.get_instance()
            aircraft_config = mgr.get_configuration(self.tigl._handle.value)
            wing = aircraft_config.get_wing(1)
            self.set_aspect_ratio(wing, self.geometry["aspectRatio"])

            mgr = tigl3.configuration.CCPACSConfigurationManager.get_instance()
            aircraft_config = mgr.get_configuration(self.tigl._handle.value)
            wing = aircraft_config.get_wing(1)
            self.set_area(wing)

        else:
            print("Nothing to do")

    def check_aircraft(self):
        """Output wing span and aspect ratio."""

        self.update_tigl()
        mgr = tigl3.configuration.CCPACSConfigurationManager.get_instance()
        aircraft_config = mgr.get_configuration(self.tigl._handle.value)
        wing = aircraft_config.get_wing(1)
        uid = wing.get_uid()

        print("Wing span: ", self.tigl.wingGetSpan(uid))
        print("Wing area: ", self._reference_area(wing))
        print("Aspect ratio: ", wing.get_aspect_ratio())

    def get_span(self):
        self.update_tigl()
        mgr = tigl3.configuration.CCPACSConfigurationManager.get_instance()
        aircraft_config = mgr.get_configuration(self.tigl._handle.value)
        wing = aircraft_config.get_wing(1)
        uid = wing.get_uid()
        return self.tigl.wingGetSpan(uid)

    def get_area(self):
        self.update_tigl()
        mgr = tigl3.configuration.CCPACSConfigurationManager.get_instance()
        aircraft_config = mgr.get_configuration(self.tigl._handle.value)
        wing = aircraft_config.get_wing(1)
        return self._reference_area(wing)

    def get_aspect_ratio(self):
        self.update_tigl()
        mgr = tigl3.configuration.CCPACSConfigurationManager.get_instance()
        aircraft_config = mgr.get_configuration(self.tigl._handle.value)
        wing = aircraft_config.get_wing(1)
        return wing.get_aspect_ratio()

    def _isa(self, h):
        T0 = 288.15  # K
        p0 = 101325  # Pa
        g = 9.81  # m/s²
        R = 287.05  # J/(kg·K)
        L = 0.0065  # Temperature gradient  K/m
        gamma = 1.4

        if h < 11000:
            T = T0 - L * h
            p = p0 * (T / T0) ** (g / (R * L))
            rho = p / (R * T)
        else:
            raise ValueError(
                "Heights above 11km are not covered by the implemented model."
            )

        a = sqrt(gamma * R * T)

        return rho, a

    def _getTextElement(self, ts_xpath):
        xpath = "/cpacs/toolspecific/tool" + ts_xpath.replace("/", f"/{self.ts_prefix}")
        if self.tixi.checkElement(xpath):
            return self.tixi.getTextElement(xpath)
        else:
            return None

    def _getDoubleElement(self, ts_xpath):
        xpath = "/cpacs/toolspecific/tool" + ts_xpath.replace("/", f"/{self.ts_prefix}")
        if self.tixi.checkElement(xpath):
            return self.tixi.getDoubleElement(xpath)
        else:
            return None

    def _getBooleanElement(self, ts_xpath):
        xpath = "/cpacs/toolspecific/tool" + ts_xpath.replace("/", f"/{self.ts_prefix}")
        if self.tixi.checkElement(xpath):
            return self.tixi.getBooleanElement(xpath)
        else:
            return None

    def create_massBreakdown(self):

        if self.masses["createMassBreakdown"]:
            model_xpath = self.tixi.uIDGetXPath(self.model_uid)
            if self.masses["takeOffMass"]:
                # Maximum take-off mass; the Structures tool derives the fuel from it
                self._addElement(
                    model_xpath + "/analyses/massBreakdown/designMasses/mTOM/mass",
                    "%f" % self.masses["takeOffMass"],
                )
                self.tixi.addTextAttribute(
                    model_xpath + "/analyses/massBreakdown/designMasses/mTOM",
                    "uID",
                    "mTOM",
                )
            if self.masses["payload"]:
                self._addElement(
                    model_xpath
                    + "/analyses/massBreakdown/payload/massDescription/mass",
                    "%f" % self.masses["payload"],
                )
                self.tixi.addTextAttribute(
                    model_xpath + "/analyses/massBreakdown/payload/massDescription",
                    "uID",
                    "mPayload",
                )

    def create_aeroMap(self):
        if self.operation["createAeroMap"]:

            h = self.operation["altitude"]
            V = self.operation["velocity"]
            mach = self.operation["machNumber"]

            if not h:
                raise RuntimeError(f"Cannot create aeroMap without altitude!")
            if not V and not mach:
                raise RuntimeError(
                    f"Cannot create aeroMap without machNumber or velocity!"
                )

            model_xpath = self.tixi.uIDGetXPath(self.model_uid)

            self._addElement(
                model_xpath + "/analyses/aeroPerformance/aeroMap/name",
                "Aero Map",
            )
            self._addElement(
                model_xpath
                + "/analyses/aeroPerformance/aeroMap/boundaryConditions/atmosphericModel",
                "ISA",
            )
            self.tixi.addTextAttribute(
                model_xpath + "/analyses/aeroPerformance/aeroMap", "uID", "aeroMap"
            )

            self._addElement(
                model_xpath
                + "/analyses/aeroPerformance/aeroMap/aeroPerformanceMap/altitude",
                "%f" % h,
            )
            self._addElement(
                model_xpath
                + "/analyses/aeroPerformance/aeroMap/aeroPerformanceMap/angleOfAttack",
                "%i" % 0,
            )
            self._addElement(
                model_xpath
                + "/analyses/aeroPerformance/aeroMap/aeroPerformanceMap/angleOfSideslip",
                "%i" % 0,
            )

            if V:
                rho, a = self._isa(h)
                mach = V / a
            self._addElement(
                model_xpath
                + "/analyses/aeroPerformance/aeroMap/aeroPerformanceMap/machNumber",
                "%f" % mach,
            )

    def run(self):
        """Executes the complete aircraft design process."""
        print("========= Aircraft Design Tool =========")
        self.process_inputs()
        self.modify_aircraft()
        self.check_aircraft()
        self.create_massBreakdown()
        self.create_aeroMap()
        self.process_output()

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


def validate_float(value):
    try:
        return float(value)
    except ValueError:
        return None


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Aircraft Designer Tool")

    parser.add_argument(
        "--toolspecific_file",
        type=str,
        required=True,
        help="Empty cpacs file containing only the toolspecific data",
    )

    parser.add_argument(
        "--output_file",
        type=str,
        required=True,
        help="Path to the CPACS output file",
    )

    args = parser.parse_args()

    aircraft_designer = AircraftDesigner(
        input_file=args.toolspecific_file,
        output_file=args.output_file,
    )

    aircraft_designer.run()
