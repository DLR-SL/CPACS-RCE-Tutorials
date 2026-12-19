"""Plausibility checks for the simplified physics of the tutorial tools.

The models are deliberately simple, but their results must stay in the range
of a real two-seat motor glider (e.g. span 17-23 m, take-off mass 850 kg,
range 1000-2500 km) and react to the inputs in the physically expected direction.
The range must have an optimum over the aspect ratio: that is the main lesson of
workflow 05.
"""
import importlib.util
import math
import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parent


def _load(rel_path, name):
    spec = importlib.util.spec_from_file_location(name, TOOLS / rel_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


structures = _load("structures/src/structures.py", "structures_model")
aerodynamics = _load("aerodynamics/src/aerodynamics.py", "aerodynamics_model")
performance = _load("performance/src/performance.py", "performance_model")

# Reference motor glider
S, AR = 15.0, 20.0
SPAN = math.sqrt(AR * S)
PAYLOAD, MTOM = 200.0, 850.0
ALTITUDE, VELOCITY = 500.0, 40.0


def masses(span=SPAN, area=S, payload=PAYLOAD, take_off_mass=MTOM):
    return structures.StructureMassCalculator(span, area, payload, take_off_mass).run()


def aero(take_off_mass, oem, velocity=VELOCITY, aspect_ratio=AR, area=S):
    a = math.sqrt(1.4 * 287.05 * (288.15 - 0.0065 * ALTITUDE))
    tool = aerodynamics.Aerodynamics({
        "operation": {"altitude": ALTITUDE, "machNumber": velocity / a},
        "geometry": {"wingArea": area, "aspectRatio": aspect_ratio},
        "masses": {"structure": oem, "payload": PAYLOAD, "fuel": take_off_mass - oem - PAYLOAD},
    })
    tool.run()
    return tool.get_data()["results"]


def flight_range(cl_cd, m0, fuel, velocity=VELOCITY):
    tool = performance.Performance({"cl_cd": cl_cd, "m0": m0, "mt": fuel, "velocity": velocity})
    tool.run()
    return tool.get_data()["range"]


def test_reference_aircraft_is_a_plausible_motor_glider():
    m = masses()
    assert 120 < m["wing"] < 300
    assert 50 < m["fuel"] < 100
    assert m["take_off"] == MTOM
    assert m["take_off"] == pytest.approx(m["operating_empty"] + PAYLOAD + m["fuel"])

    r = aero(m["take_off"], m["operating_empty"])
    assert 0.3 < r["cl"] < 1.2
    assert 15 < r["cl"] / r["cd"] < 35

    assert 1_000e3 < flight_range(r["cl"] / r["cd"], m["take_off"], m["fuel"]) < 2_500e3


def test_larger_span_makes_the_wing_heavier():
    assert masses(span=SPAN * 1.2)["wing"] > masses()["wing"]


def test_heavier_aircraft_needs_heavier_wing():
    assert masses(take_off_mass=MTOM + 50)["wing"] > masses()["wing"]


def test_heavier_wing_leaves_less_fuel():
    assert masses(span=SPAN * 1.2)["fuel"] < masses()["fuel"]


def test_too_slender_wing_leaves_no_fuel():
    with pytest.raises(ValueError, match="No fuel left"):
        masses(span=math.sqrt(40 * S))


def range_for_aspect_ratio(aspect_ratio, area=S):
    m = masses(span=math.sqrt(aspect_ratio * area), area=area)
    r = aero(m["take_off"], m["operating_empty"], aspect_ratio=aspect_ratio, area=area)
    return flight_range(r["cl"] / r["cd"], m["take_off"], m["fuel"])


def test_range_has_an_optimum_aspect_ratio():
    aspect_ratios = list(range(6, 26, 2))
    ranges = [range_for_aspect_ratio(ar) for ar in aspect_ratios]
    best = aspect_ratios[ranges.index(max(ranges))]
    assert aspect_ratios[0] < best < aspect_ratios[-1]  # inside, not at the border
    assert 8 <= best <= 16
    assert max(ranges) > 1.1 * range_for_aspect_ratio(20)  # clearly better than the reference


def test_certification_span_loading_limit():
    # CS-22: m_TO / b^2 <= 3 kg/m^2. The reference aircraft complies, the range optimum does not.
    reference = masses(span=math.sqrt(20 * S))
    optimum = masses(span=math.sqrt(12 * S))
    assert reference["span_loading"] == pytest.approx(MTOM / (20 * S))
    assert reference["span_loading_ok"] and not optimum["span_loading_ok"]


def _load_wrapper(tool):
    """Loads tools/<tool>/main.py, which imports the core from its own src package."""
    for name in [m for m in sys.modules if m == "src" or m.startswith("src.")]:
        del sys.modules[name]
    sys.path.insert(0, str(TOOLS / tool))
    try:
        return _load(f"{tool}/main.py", f"{tool}_wrapper")
    finally:
        sys.path.pop(0)


# ICAO standard atmosphere (ICAO Doc 7488/3) at geopotential altitude, as used in CPACS:
# altitude [m] -> density [kg/m^3], speed of sound [m/s]
ISA_TABLE = [(0.0, 1.2250, 340.29), (5000.0, 0.73612, 320.53), (10000.0, 0.41271, 299.46)]


@pytest.mark.parametrize("h, rho, a", ISA_TABLE)
def test_isa_is_the_same_in_all_tools(h, rho, a):
    # CPACS defines altitude and Mach number with the ICAO standard atmosphere (ISA). Three tools
    # implement it (AC Designer and Performance in the wrapper, Aerodynamics in its core): all must agree.
    designer = _load_wrapper("aircraftDesigner").AircraftDesigner(None, None)
    performance_wrapper = _load_wrapper("performance").ToolWrapper(None, None)
    aero_core = aerodynamics.Aerodynamics({
        "operation": {"altitude": h, "machNumber": 0.1},
        "geometry": {"wingArea": S, "aspectRatio": AR},
        "masses": {"structure": 0.0, "payload": 0.0, "fuel": 0.0},
    })

    assert designer._isa(h) == pytest.approx((rho, a), rel=1e-3)
    assert aero_core.rho == pytest.approx(rho, rel=1e-3)
    assert aero_core.a == pytest.approx(a, rel=1e-3)
    assert performance_wrapper._calc_isa(h) == pytest.approx(a, rel=1e-3)


def test_higher_aspect_ratio_reduces_drag():
    m = masses()
    low = aero(m["take_off"], m["operating_empty"], aspect_ratio=10)
    high = aero(m["take_off"], m["operating_empty"], aspect_ratio=30)
    assert high["cd"] < low["cd"]


def test_propeller_range_does_not_depend_on_speed_directly():
    assert flight_range(20, 850, 70, velocity=30) == pytest.approx(flight_range(20, 850, 70, velocity=50))


def test_more_fuel_gives_more_range():
    assert flight_range(20, 850, fuel=120) > flight_range(20, 850, fuel=70)


def test_too_slow_flight_warns_about_stall(capsys):
    m = masses()
    aero(m["take_off"], m["operating_empty"], velocity=20)
    assert "WARNING" in capsys.readouterr().out
