import math
from dataclasses import asdict
from .models import Fluid, PipeSegment, Boundary, FlowCase, Efficiencies
from .friction import friction_factor, churchill_friction_factor

G = 9.80665

def _segment_result(segment: PipeSegment, fluid: Fluid, q: float, method: str, ff_method: str):
    segment.validate()
    area = math.pi * segment.diameter_m**2 / 4.0
    velocity = q / area
    reynolds = velocity * segment.diameter_m / fluid.nu_m2_s
    regime = "laminar" if reynolds < 2300 else ("transitional" if reynolds < 4000 else "turbulent")
    if method == "darcy":
        try:
            f = friction_factor(reynolds, segment.roughness_m / segment.diameter_m, ff_method)
        except ValueError as exc:
            if "Transitional" not in str(exc):
                raise
            # Transitional flow is inherently uncertain. Churchill provides
            # a continuous all-regime estimate; the result remains flagged.
            f = churchill_friction_factor(reynolds, segment.roughness_m / segment.diameter_m)
        hf = f * (segment.length_m / segment.diameter_m) * velocity**2 / (2 * G)
    elif method == "hazen_williams":
        if fluid.name.lower() not in ("water", "آب"):
            raise ValueError("Hazen-Williams is enabled only for water.")
        f = None
        hf = 10.67 * segment.length_m * q**1.852 / (segment.hazen_williams_c**1.852 * segment.diameter_m**4.871)
    else:
        raise ValueError(f"Unknown friction method: {method}")
    hm = 0.0
    fitting_rows = []
    for fitting in segment.fittings:
        fitting.validate()
        vref = velocity
        loss = fitting.quantity * fitting.k * vref**2 / (2 * G)
        hm += loss
        fitting_rows.append({"name": fitting.name, "quantity": fitting.quantity, "K": fitting.k,
                             "velocity_reference_m_s": vref, "loss_m": loss, "source": fitting.source})
    return {
        "name": segment.name, "flow_m3_s": q, "area_m2": area, "velocity_m_s": velocity,
        "reynolds": reynolds, "flow_regime": regime, "friction_factor": f, "friction_loss_m": hf,
        "minor_loss_m": hm, "total_loss_m": hf + hm, "fittings": fitting_rows
    }

def calculate_case(fluid: Fluid, suction_boundary: Boundary, discharge_boundary: Boundary,
                   suction_segments: tuple[PipeSegment, ...], discharge_segments: tuple[PipeSegment, ...],
                   flow: FlowCase, efficiencies: Efficiencies, pump_shaft_elevation_m: float,
                   npshr_m: float | None = None):
    fluid.validate()
    efficiencies.validate()
    if flow.flow_m3_s <= 0:
        raise ValueError("Flow rate must be positive.")
    if not suction_segments or not discharge_segments:
        raise ValueError("At least one suction and one discharge segment are required.")
    suction = [_segment_result(s, fluid, flow.flow_m3_s, flow.friction_method, flow.friction_factor_method) for s in suction_segments]
    discharge = [_segment_result(s, fluid, flow.flow_m3_s, flow.friction_method, flow.friction_factor_method) for s in discharge_segments]
    hs = sum(x["total_loss_m"] for x in suction)
    hd = sum(x["total_loss_m"] for x in discharge)

    p1 = suction_boundary.absolute_pressure()
    p2 = discharge_boundary.absolute_pressure()
    pressure_head = (p2 - p1) / (fluid.density_kg_m3 * G)
    elevation_head = discharge_boundary.elevation_m - suction_boundary.elevation_m
    velocity_head = (discharge_boundary.velocity_m_s**2 - suction_boundary.velocity_m_s**2) / (2 * G)
    tdh = pressure_head + elevation_head + velocity_head + hs + hd

    rho, q = fluid.density_kg_m3, flow.flow_m3_s
    hydraulic_power_w = rho * G * q * tdh
    if tdh <= 0:
        shaft_power_w = motor_mechanical_w = electrical_input_w = None
        warnings = ["TDH is zero or negative; pump and motor power recommendations are suppressed."]
    else:
        shaft_power_w = hydraulic_power_w / efficiencies.pump
        motor_mechanical_w = shaft_power_w / efficiencies.transmission
        electrical_input_w = motor_mechanical_w / efficiencies.motor
        warnings = []

    # Boundary plane is defined at the suction boundary; suction losses begin downstream of it.
    npsha = (p1 / (rho * G) + suction_boundary.velocity_m_s**2 / (2 * G)
             + suction_boundary.elevation_m - pump_shaft_elevation_m
             - hs - fluid.vapor_pressure_pa_abs / (rho * G))
    npsh_margin = None if npshr_m is None else npsha - npshr_m
    if npshr_m is not None and npshr_m < 0:
        raise ValueError("NPSHr cannot be negative.")
    if npshr_m is not None and npsha <= npshr_m:
        warnings.append("NPSHa is not greater than NPSHr; cavitation risk requires engineering review.")
    if any(x["flow_regime"] == "transitional" for x in suction + discharge):
        warnings.append(
            "At least one segment is in transitional flow. Churchill all-regime "
            "friction factor was used for that segment; treat the result as an estimate."
        )

    return {
        "flow_m3_s": q, "suction_segments": suction, "discharge_segments": discharge,
        "suction_total_loss_m": hs, "discharge_total_loss_m": hd,
        "pressure_head_m": pressure_head, "elevation_head_m": elevation_head,
        "velocity_head_m": velocity_head, "tdh_m": tdh,
        "hydraulic_power_w": hydraulic_power_w, "pump_shaft_power_w": shaft_power_w,
        "motor_mechanical_output_required_w": motor_mechanical_w,
        "electrical_input_power_w": electrical_input_w,
        "npsha_m": npsha, "npshr_m": npshr_m, "npsh_margin_m": npsh_margin,
        "warnings": warnings
    }
