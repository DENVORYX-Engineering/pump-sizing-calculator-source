import math
import pytest
from pump_sizing import Fluid, Fitting, PipeSegment, Boundary, FlowCase, Efficiencies, calculate_case
from pump_sizing.friction import friction_factor

def test_laminar_friction_factor():
    assert friction_factor(1000, 0.001) == pytest.approx(0.064)

def test_swamee_jain_positive():
    f = friction_factor(100000, 0.0001, "swamee_jain")
    assert 0.01 < f < 0.04

def test_colebrook_close_to_swamee_jain():
    sj = friction_factor(100000, 0.0001, "swamee_jain")
    cw = friction_factor(100000, 0.0001, "colebrook_white")
    assert abs(sj - cw) < 0.002

def test_transitional_raises():
    with pytest.raises(ValueError, match="Transitional"):
        friction_factor(3000, 0.0001)

def basic_case():
    water = Fluid(998.2, 1.004e-6, 2339.0, "Water")
    suction = Boundary("open", 0.0, atmospheric_pressure_pa=101325)
    discharge = Boundary("open", 12.0, atmospheric_pressure_pa=101325)
    sseg = PipeSegment("Suction", 5.0, 0.08, 0.000045, fittings=(Fitting("Elbow", 2, 0.9),))
    dseg = PipeSegment("Discharge", 80.0, 0.08, 0.000045, fittings=(Fitting("Gate valve", 1, 0.2),))
    return water, suction, discharge, (sseg,), (dseg,)

def test_calculation_returns_positive_tdh_and_power():
    args = basic_case()
    result = calculate_case(*args, FlowCase(0.01), Efficiencies(0.75, 0.92), 1.0, npshr_m=3.0)
    assert result["tdh_m"] > 12
    assert result["hydraulic_power_w"] > 0
    assert result["electrical_input_power_w"] > result["pump_shaft_power_w"]
    assert result["npsh_margin_m"] is not None

def test_pressure_gauge_and_absolute_equivalence():
    water = Fluid(1000, 1e-6, 2300, "Water")
    b1 = Boundary("pressurized", 0, pressure_pa=200000, pressure_type="absolute")
    b2 = Boundary("pressurized", 0, pressure_pa=98700, pressure_type="gauge", atmospheric_pressure_pa=101300)
    assert b1.absolute_pressure() == pytest.approx(b2.absolute_pressure())

def test_invalid_flow_rejected():
    args = basic_case()
    with pytest.raises(ValueError, match="Flow rate"):
        calculate_case(*args, FlowCase(0), Efficiencies(0.75, 0.92), 1.0)

def test_hazen_williams_water_only():
    water, suction, discharge, ss, ds = basic_case()
    result = calculate_case(water, suction, discharge, ss, ds, FlowCase(0.01, "hazen_williams"),
                            Efficiencies(0.75, 0.92), 1.0)
    assert result["tdh_m"] > 0
    oil = Fluid(850, 5e-6, 1000, "Oil")
    with pytest.raises(ValueError, match="water"):
        calculate_case(oil, suction, discharge, ss, ds, FlowCase(0.01, "hazen_williams"),
                       Efficiencies(0.75, 0.92), 1.0)


def test_churchill_factor_is_positive_in_transition():
    from pump_sizing.friction import churchill_friction_factor
    f = churchill_friction_factor(3000, 0.0001)
    assert 0.01 < f < 0.1


def test_transitional_case_returns_estimate_and_warning():
    water = Fluid(1000, 1e-6, 2300, "Water")
    suction = Boundary("open", 0.0)
    discharge = Boundary("open", 5.0)
    diameter = 0.08
    q = 3000 * 1e-6 * math.pi * diameter / 4
    segments = (PipeSegment("Pipe", 10, diameter, 0.000045),)
    result = calculate_case(
        water, suction, discharge, segments, segments,
        FlowCase(q), Efficiencies(0.75, 0.92), 0.5
    )
    assert result["suction_segments"][0]["flow_regime"] == "transitional"
    assert result["suction_segments"][0]["friction_factor"] > 0
    assert any("transitional flow" in w.lower() for w in result["warnings"])


def test_water_properties_from_iapws():
    pytest.importorskip("iapws")
    from pump_sizing import water_from_temperature
    water = water_from_temperature(20)
    assert water.density_kg_m3 == pytest.approx(998.2, abs=0.2)
    assert water.nu_m2_s == pytest.approx(1.004e-6, rel=0.02)
    assert water.vapor_pressure_pa_abs == pytest.approx(2339, rel=0.02)
    assert water.temperature_c == 20
