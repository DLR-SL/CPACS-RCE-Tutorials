import pytest
import sys
from pathlib import Path
import os

sys.path.append(str(Path(__file__).resolve().parent.parent))
from main import AircraftDesigner


def rel_location():
    __location__ = os.path.realpath(
        os.path.join(os.getcwd(), os.path.dirname(__file__))
    )
    return __location__


def test_aircraftDesigner():
    ts_file = os.path.join(rel_location(), "../resources/toolspecifics.xml")

    OAD1 = AircraftDesigner(input_file=ts_file, output_file=None)
    OAD1.run()
    assert OAD1.get_area() == pytest.approx(18, rel=1e-3)
    assert OAD1.get_aspect_ratio() == pytest.approx(20, rel=1e-3)


if __name__ == "__main__":
    pytest.main(["-v", "--disable-warnings", "tests"])
