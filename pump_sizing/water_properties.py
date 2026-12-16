"""Liquid-water properties from IAPWS-IF97 saturated-liquid states.

For the product's initial liquid-water operating range (1-100 °C), the
saturated-liquid state is used as a near-atmospheric-pressure approximation.
"""
from .models import Fluid

def water_from_temperature(temp_c: float) -> Fluid:
    """Return liquid-water Fluid at temperature in °C.

    Properties are evaluated with IAPWS-IF97 at saturated liquid (x=0).
    The vapor pressure is the saturation pressure at the same temperature.
    """
    if not 1.0 <= float(temp_c) <= 100.0:
        raise ValueError("Water temperature must be between 1 and 100 °C.")
    try:
        from iapws import IAPWS97
    except ImportError as exc:
        raise RuntimeError(
            "Water-property calculation requires the 'iapws' package. "
            "Install it with: python -m pip install iapws"
        ) from exc
    state = IAPWS97(T=float(temp_c) + 273.15, x=0)
    rho = float(state.rho)
    mu = float(state.mu)
    vapor_pressure_pa = float(state.P) * 1_000_000.0
    if rho <= 0 or mu <= 0 or vapor_pressure_pa <= 0:
        raise RuntimeError("IAPWS returned invalid liquid-water properties.")
    return Fluid(
        density_kg_m3=rho,
        nu_m2_s=mu / rho,
        vapor_pressure_pa_abs=vapor_pressure_pa,
        name="Water",
        temperature_c=float(temp_c),
        property_source="IAPWS-IF97 saturated-liquid approximation",
    )
