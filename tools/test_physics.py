"""Plausibility checks for the simplified physics of the tutorial tools.

The models are deliberately simple, but their results must stay in the range
of a real two-seat motor glider (e.g. span 17-23 m, take-off mass 750-900 kg,
range 1000-2500 km) and react to the inputs in the physically expected direction.
"""
import importlib.util
import math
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
PAYLOAD, FUEL = 200.0, 70.0
ALTITUDE, VELOCITY = 500.0, 40.0


def masses(span=SPAN, area=S, payload=PAYLOAD, fuel=FUEL):
    return structures.StructureMassCalculator(span, area, payload, fuel).run()


def aero(take_off_mass, oem, velocity=VELOCITY, aspect_ratio=AR, area=S):
    a = math.sqrt(1.4 * 287.05 * (288.15 - 0.0065 * ALTITUDE))
    tool = aerodynamics.Aerodynamics({
        "operation": {"altitude": ALTITUDE, "machNumber": velocity / a},
        "geometry": {"wingArea": area, "aspectRatio": aspect_ratio},
        "masses": {"structure": oem, "payload": PAYLOAD, "fuel": take_off_mass - oem - PAYLOAD},
    })
    tool.run()
    return tool.get_data()["results"]


def flight_range(cl_cd, m0, fuel=FUEL, velocity=VELOCITY):
    tool = performance.Performance({"cl_cd": cl_cd, "m0": m0, "mt": fuel, "velocity": velocity})
    tool.run()
    return tool.get_data()["range"]


def test_reference_aircraft_is_a_plausible_motor_glider():
    m = masses()
    assert 120 < m["wing"] < 300
    assert 750 < m["take_off"] < 950
    assert m["take_off"] == pytest.approx(m["operating_empty"] + PAYLOAD + FUEL)

    r = aero(m["take_off"], m["operating_empty"])
    assert 0.3 < r["cl"] < 1.2
    assert 15 < r["cl"] / r["cd"] < 35

    assert 1_000e3 < flight_range(r["cl"] / r["cd"], m["take_off"]) < 2_500e3


def test_larger_span_makes_the_wing_heavier():
    assert masses(span=SPAN * 1.2)["wing"] > masses()["wing"]


def test_heavier_aircraft_needs_heavier_wing():
    assert masses(payload=PAYLOAD + 100)["wing"] > masses()["wing"]


def test_higher_aspect_ratio_reduces_drag():
    m = masses()
    low = aero(m["take_off"], m["operating_empty"], aspect_ratio=10)
    high = aero(m["take_off"], m["operating_empty"], aspect_ratio=30)
    assert high["cd"] < low["cd"]


def test_propeller_range_does_not_depend_on_speed_directly():
    assert flight_range(20, 850, velocity=30) == pytest.approx(flight_range(20, 850, velocity=50))


def test_more_fuel_gives_more_range():
    assert flight_range(20, 900, fuel=120) > flight_range(20, 850, fuel=70)


def test_too_slow_flight_warns_about_stall(capsys):
    m = masses()
    aero(m["take_off"], m["operating_empty"], velocity=20)
    assert "WARNING" in capsys.readouterr().out
